import { Redis } from "ioredis";

import { config } from "./config.js";
import { createHttpServer } from "./server.js";
import { createMessageQueue, createMessageWorker } from "./queue.js";

const redis = new Redis(config.redisUrl, { maxRetriesPerRequest: null });
const queue = createMessageQueue(redis.duplicate({ maxRetriesPerRequest: null }));
const worker = createMessageWorker(redis.duplicate({ maxRetriesPerRequest: null }));
const server = createHttpServer(queue, redis, worker);

server.listen(config.port, "0.0.0.0", () => {
  console.info(JSON.stringify({ event: "queue_service_started", port: config.port, queue: config.queueName }));
});

let stopping = false;
async function shutdown(signal: string): Promise<void> {
  if (stopping) return;
  stopping = true;
  console.info(JSON.stringify({ event: "queue_service_stopping", signal }));
  server.close();
  await Promise.all([worker.close(), queue.close()]);
  await redis.quit();
  process.exit(0);
}

process.on("SIGTERM", () => void shutdown("SIGTERM"));
process.on("SIGINT", () => void shutdown("SIGINT"));
