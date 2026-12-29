import IORedis from "ioredis";
import { Queue, UnrecoverableError } from "bullmq";
import { afterAll, beforeAll, beforeEach, describe, expect, it } from "vitest";

import { markMessageRetryExhausted, processMessageJob } from "./bridge.js";
import { parseCampaignDispatchEvent, type CampaignDispatchEvent, type MessageJob } from "./contracts.js";
import { enqueueCampaignDispatch } from "./queue.js";

const uuid = (digit: string) => `${digit.repeat(8)}-${digit.repeat(4)}-4${digit.repeat(3)}-8${digit.repeat(3)}-${digit.repeat(12)}`;
const event: CampaignDispatchEvent = {
  event_id: uuid("1"),
  event_type: "campaign.dispatch_requested.v1",
  workspace_id: uuid("2"),
  aggregate_id: uuid("3"),
  correlation_id: uuid("4"),
  occurred_at: "2026-12-29T00:00:00Z",
  payload: { campaign_id: uuid("3"), workspace_id: uuid("2"), message_ids: [uuid("5")] },
};

describe("queue event contract and idempotency", () => {
  const connection = new IORedis(process.env.REDIS_URL ?? "redis://127.0.0.1:6379", {
    maxRetriesPerRequest: null,
    lazyConnect: true,
  });
  const queue = new Queue<MessageJob>(`test-${process.pid}`, { connection: connection.duplicate() });

  beforeAll(async () => {
    await connection.connect();
    await connection.ping();
  });
  beforeEach(async () => {
    await queue.obliterate({ force: true });
  });
  afterAll(async () => {
    await queue.close();
    await connection.quit();
  });

  it("accepts only matching, versioned event and tenant identifiers", () => {
    expect(parseCampaignDispatchEvent(event)).toEqual(event);
    expect(parseCampaignDispatchEvent({ ...event, payload: { ...event.payload, workspace_id: uuid("9") } })).toBeNull();
    expect(parseCampaignDispatchEvent({ ...event, event_type: "campaign.dispatch_requested.v0" })).toBeNull();
  });

  it("deduplicates repeated delivery using stable message job IDs", async () => {
    const first = await enqueueCampaignDispatch(queue, event);
    const second = await enqueueCampaignDispatch(queue, event);
    expect(first).toEqual(second);
    expect(first).toEqual([`message-${uuid("5")}`]);
    expect(await queue.getJobCountByTypes("waiting")).toBe(1);
  });
});

describe("processing bridge error classification", () => {
  const payload: MessageJob = {
    job_id: `message-${uuid("5")}`,
    workspace_id: uuid("2"),
    campaign_id: uuid("3"),
    message_id: uuid("5"),
    correlation_id: uuid("4"),
  };

  it("passes a successful, matching processor response", async () => {
    const result = await processMessageJob(payload, 1, async (_input, init) => {
      expect(JSON.parse(String(init?.body))).toMatchObject({ message_id: payload.message_id, attempt_number: 1 });
      expect(new Headers(init?.headers).get("X-Correlation-ID")).toBe(payload.correlation_id);
      return Response.json({
        message_id: payload.message_id,
        status: "PROCESSING",
        attempt_number: 1,
        idempotent_replay: false,
        provider_stage: "PENDING_PHASE_6",
      });
    });
    expect(result.status).toBe("PROCESSING");
  });

  it("retries server errors and stops retrying client errors", async () => {
    await expect(processMessageJob(payload, 1, async () => new Response(null, { status: 503 }))).rejects.toThrow("retryable HTTP 503");
    await expect(processMessageJob(payload, 1, async () => new Response(null, { status: 401 }))).rejects.toBeInstanceOf(UnrecoverableError);
  });

  it("finalizes an exhausted retry in the Processing Service", async () => {
    await markMessageRetryExhausted(payload, 5, "QUEUE_RETRIES_EXHAUSTED", async (input, init) => {
      expect(String(input)).toContain("/internal/v1/messages/retry-exhausted");
      expect(JSON.parse(String(init?.body))).toMatchObject({
        message_id: payload.message_id,
        attempt_number: 5,
        error_code: "QUEUE_RETRIES_EXHAUSTED",
      });
      expect(new Headers(init?.headers).get("X-Correlation-ID")).toBe(payload.correlation_id);
      return new Response(null, { status: 200 });
    });
  });

  it.each([408, 429, 500, 503])("classifies HTTP %s as retryable", async (status) => {
    await expect(
      processMessageJob(payload, 1, async () => new Response(null, { status })),
    ).rejects.toThrow(`retryable HTTP ${status}`);
  });
});
