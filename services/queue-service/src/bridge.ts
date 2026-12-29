import { UnrecoverableError } from "bullmq";

import { config } from "./config.js";
import type { MessageJob } from "./contracts.js";

interface ProcessorResponse {
  message_id: string;
  status: string;
  attempt_number: number;
  idempotent_replay: boolean;
  provider_stage: string;
}

function isProcessorResponse(value: unknown, messageId: string): value is ProcessorResponse {
  if (typeof value !== "object" || value === null) return false;
  const body = value as Partial<ProcessorResponse>;
  return (
    body.message_id === messageId &&
    typeof body.status === "string" &&
    typeof body.attempt_number === "number" &&
    typeof body.idempotent_replay === "boolean" &&
    typeof body.provider_stage === "string"
  );
}

export async function processMessageJob(
  payload: MessageJob,
  attemptNumber: number,
  fetcher: typeof fetch = fetch,
): Promise<ProcessorResponse> {
  let response: Response;
  try {
    response = await fetcher(`${config.processorUrl}/internal/v1/messages/process`, {
      method: "POST",
      headers: {
        Authorization: `Bearer ${config.internalServiceToken}`,
        "Content-Type": "application/json",
        "X-Correlation-ID": payload.correlation_id,
      },
      body: JSON.stringify({ ...payload, attempt_number: attemptNumber }),
      signal: AbortSignal.timeout(config.processorTimeoutMs),
    });
  } catch (error) {
    throw new Error(`Processing Service request failed (${error instanceof Error ? error.name : "unknown error"}).`);
  }

  if (!response.ok) {
    if (response.status === 408 || response.status === 429 || response.status >= 500) {
      throw new Error(`Processing Service returned retryable HTTP ${response.status}.`);
    }
    throw new UnrecoverableError(`Processing Service rejected the job with HTTP ${response.status}.`);
  }

  let body: unknown;
  try {
    body = await response.json();
  } catch {
    throw new UnrecoverableError("Processing Service returned invalid JSON.");
  }
  if (!isProcessorResponse(body, payload.message_id)) {
    throw new UnrecoverableError("Processing Service returned an invalid response contract.");
  }
  return body;
}

export async function markMessageRetryExhausted(
  payload: MessageJob,
  attemptNumber: number,
  errorCode: string,
  fetcher: typeof fetch = fetch,
): Promise<void> {
  const response = await fetcher(`${config.processorUrl}/internal/v1/messages/retry-exhausted`, {
    method: "POST",
    headers: {
      Authorization: `Bearer ${config.internalServiceToken}`,
      "Content-Type": "application/json",
      "X-Correlation-ID": payload.correlation_id,
    },
    body: JSON.stringify({ ...payload, attempt_number: Math.max(1, attemptNumber), error_code: errorCode }),
    signal: AbortSignal.timeout(config.processorTimeoutMs),
  });
  if (!response.ok) {
    throw new Error(`Processing Service retry finalization returned HTTP ${response.status}.`);
  }
}
