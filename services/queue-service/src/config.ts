const DEVELOPMENT_TOKEN = "dev_only_internal_service_token_change_me";

export const config = {
  port: Number(process.env.QUEUE_PORT ?? 8010),
  queueName: process.env.QUEUE_NAME ?? "flowlab-message-processing",
  redisUrl: process.env.REDIS_URL ?? "redis://127.0.0.1:6379",
  processorUrl: process.env.PROCESSOR_URL ?? "http://127.0.0.1:8011",
  processorTimeoutMs: Number(process.env.PROCESSOR_TIMEOUT_MS ?? 8000),
  workerConcurrency: Number(process.env.WORKER_CONCURRENCY ?? 5),
  internalServiceToken: process.env.INTERNAL_SERVICE_TOKEN ?? DEVELOPMENT_TOKEN,
};

if (!Number.isInteger(config.port) || config.port < 1 || config.port > 65535) {
  throw new Error("QUEUE_PORT must be a valid TCP port.");
}
if (!Number.isInteger(config.workerConcurrency) || config.workerConcurrency < 1) {
  throw new Error("WORKER_CONCURRENCY must be a positive integer.");
}
if (!config.internalServiceToken.trim()) {
  throw new Error("INTERNAL_SERVICE_TOKEN must not be empty.");
}
if (process.env.APP_ENV === "production" && config.internalServiceToken === DEVELOPMENT_TOKEN) {
  throw new Error("INTERNAL_SERVICE_TOKEN must be configured in production.");
}
