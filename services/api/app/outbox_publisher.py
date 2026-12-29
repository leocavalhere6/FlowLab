"""Entry point do processo de publicação da outbox."""

import logging
import signal
import threading

import httpx

from app.config import settings
from app.database.session import SessionLocal
from app.events.publisher import enqueue_event, publish_pending_once
from app.shared.logging import configure_logging

logger = logging.getLogger("flowlab.outbox_publisher")
stop_event = threading.Event()


def _stop(_signum: int, _frame: object) -> None:
    stop_event.set()


def main() -> None:
    configure_logging()
    signal.signal(signal.SIGTERM, _stop)
    signal.signal(signal.SIGINT, _stop)
    with httpx.Client(timeout=httpx.Timeout(10.0, connect=2.0)) as client:
        while not stop_event.is_set():
            try:
                count = publish_pending_once(
                    SessionLocal,
                    lambda envelope: enqueue_event(client, envelope),
                    batch_size=settings.outbox_batch_size,
                )
                if count:
                    logger.info(
                        "outbox_batch_published",
                        extra={"service": "outbox-publisher", "published_count": count},
                    )
            except Exception:
                logger.exception("outbox_poll_failed", extra={"service": "outbox-publisher"})
            stop_event.wait(settings.outbox_poll_interval_seconds)


if __name__ == "__main__":
    main()
