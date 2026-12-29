import { Queue, UnrecoverableError, Worker } from "bullmq";
import type { Job, Queue as QueueType, Worker as WorkerType } from "bullmq";
import type { Redis } from "ioredis";

import { markMessageRetryExhausted, processMessageJob } from "./bridge.js";
import { config } from "./config.js";
import type { CampaignDispatchEvent, MessageJob } from "./contracts.js";

export const MAX_ATTEMPTS = 5;
const RETAIN_COMPLETED_SECONDS = 24 * 60 * 60;
const RETAIN_FAILED_SECONDS = 7 * 24 * 60 * 60;

export function createMessageQueue(connection: Redis): Queue<MessageJob> {
  return new Queue<MessageJob>(config.queueName, {
    connection,
    defaultJobOptions: {
      attempts: MAX_ATTEMPTS,
      backoff: { type: "exponential", delay: 1000 },
      removeOnComplete: { age: RETAIN_COMPLETED_SECONDS, count: 10_000 },
      removeOnFail: { age: RETAIN_FAILED_SECONDS, count: 20_000 },
    },
  });
}

export async function enqueueCampaignDispatch(
  queue: QueueType<MessageJob>,
  event: CampaignDispatchEvent,
): Promise<string[]> {
  const jobIds: string[] = [];
  for (const messageId of event.payload.message_ids) {
    const jobId = `message-${messageId}`;
    const job: MessageJob = {
      job_id: jobId,
      workspace_id: event.workspace_id,
      campaign_id: event.aggregate_id,
      message_id: messageId,
      correlation_id: event.correlation_id,
    };
    const added = await queue.add("process-message", job, { jobId });
    jobIds.push(added.id ?? jobId);
  }
  return jobIds;
}

async function processJob(job: Job<MessageJob>): Promise<unknown> {
  return processMessageJob(job.data, job.attemptsMade + 1);
}

export function createMessageWorker(connection: Redis): Worker<MessageJob> {
  const worker = new Worker<MessageJob>(config.queueName, processJob, {
    connection,
    concurrency: config.workerConcurrency,
  });
  worker.on("failed", (job, error) => {
    console.error(JSON.stringify({
      event: "queue_job_failed",
      job_id: job?.id,
      message_id: job?.data.message_id,
      campaign_id: job?.data.campaign_id,
      attempts_made: job?.attemptsMade,
      permanent: error instanceof UnrecoverableError,
      error_type: error.name,
    }));
    if (job && (error instanceof UnrecoverableError || job.attemptsMade >= MAX_ATTEMPTS)) {
      const errorCode = error instanceof UnrecoverableError
        ? "QUEUE_PERMANENT_FAILURE"
        : "QUEUE_RETRIES_EXHAUSTED";
      void markMessageRetryExhausted(job.data, job.attemptsMade, errorCode).catch((finalizeError: unknown) => {
        console.error(JSON.stringify({
          event: "queue_failure_finalization_failed",
          job_id: job.id,
          message_id: job.data.message_id,
          error_type: finalizeError instanceof Error ? finalizeError.name : "unknown",
        }));
      });
    }
  });
  worker.on("completed", (job) => {
    console.info(JSON.stringify({
      event: "queue_job_completed",
      job_id: job.id,
      message_id: job.data.message_id,
      campaign_id: job.data.campaign_id,
    }));
  });
  return worker;
}

export type MessageWorker = WorkerType<MessageJob>;
