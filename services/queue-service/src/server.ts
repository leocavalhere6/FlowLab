import { createServer } from "node:http";
import { timingSafeEqual } from "node:crypto";
import type { IncomingMessage, ServerResponse } from "node:http";

import type { Queue, Worker } from "bullmq";
import type { Redis } from "ioredis";

import { config } from "./config.js";
import { parseCampaignDispatchEvent, type MessageJob } from "./contracts.js";
import { enqueueCampaignDispatch } from "./queue.js";

const MAX_BODY_BYTES = 64 * 1024;

function sendJson(response: ServerResponse, status: number, body: unknown): void {
  response.writeHead(status, { "Content-Type": "application/json; charset=utf-8" });
  response.end(JSON.stringify(body));
}

function isAuthorized(request: IncomingMessage): boolean {
  const supplied = request.headers.authorization;
  if (!supplied) return false;
  const expected = `Bearer ${config.internalServiceToken}`;
  const suppliedBytes = Buffer.from(supplied);
  const expectedBytes = Buffer.from(expected);
  return suppliedBytes.length === expectedBytes.length && timingSafeEqual(suppliedBytes, expectedBytes);
}

async function readJson(request: IncomingMessage): Promise<unknown> {
  const chunks: Buffer[] = [];
  let total = 0;
  for await (const chunk of request) {
    const buffer = Buffer.isBuffer(chunk) ? chunk : Buffer.from(chunk);
    total += buffer.length;
    if (total > MAX_BODY_BYTES) throw new Error("body_too_large");
    chunks.push(buffer);
  }
  return JSON.parse(Buffer.concat(chunks).toString("utf8")) as unknown;
}

export function createHttpServer(queue: Queue<MessageJob>, redis: Redis, worker: Worker<MessageJob>) {
  return createServer(async (request, response) => {
    const path = new URL(request.url ?? "/", "http://queue-service").pathname;
    if (request.method === "GET" && path === "/health/live") {
      sendJson(response, 200, { status: "ok", service: "queue-service" });
      return;
    }

    if (request.method === "GET" && path === "/health/ready") {
      try {
        await redis.ping();
        if (!worker.isRunning()) {
          sendJson(response, 503, { status: "unavailable", redis: "ok", worker: "stopped" });
          return;
        }
        sendJson(response, 200, { status: "ready", redis: "ok", worker: "running" });
      } catch {
        sendJson(response, 503, { status: "unavailable", redis: "error" });
      }
      return;
    }

    if (!isAuthorized(request)) {
      sendJson(response, 401, { detail: "Service authentication required." });
      return;
    }

    if (request.method === "POST" && path === "/internal/v1/events/campaign-dispatch-requested") {
      let body: unknown;
      try {
        body = await readJson(request);
      } catch (error) {
        const tooLarge = error instanceof Error && error.message === "body_too_large";
        sendJson(response, tooLarge ? 413 : 400, { detail: tooLarge ? "Event payload is too large." : "Invalid JSON event." });
        return;
      }
      const event = parseCampaignDispatchEvent(body);
      if (!event) {
        sendJson(response, 422, { detail: "Invalid campaign dispatch event contract." });
        return;
      }
      try {
        const jobIds = await enqueueCampaignDispatch(queue, event);
        sendJson(response, 202, { event_id: event.event_id, enqueued: jobIds.length, job_ids: jobIds });
      } catch (error) {
        console.error(JSON.stringify({
          event: "queue_enqueue_failed",
          event_id: event.event_id,
          error_type: error instanceof Error ? error.name : "unknown",
        }));
        sendJson(response, 503, { detail: "Queue temporarily unavailable." });
      }
      return;
    }

    if (request.method === "GET" && path === "/internal/v1/metrics") {
      try {
        const counts = await queue.getJobCounts("waiting", "active", "completed", "failed", "delayed");
        sendJson(response, 200, { queue: config.queueName, jobs: counts });
      } catch {
        sendJson(response, 503, { detail: "Queue metrics temporarily unavailable." });
      }
      return;
    }

    sendJson(response, 404, { detail: "Route not found." });
  });
}
