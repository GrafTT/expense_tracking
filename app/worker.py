import logging
import signal
import threading
from datetime import datetime, timezone

from app.db.session import SessionLocal
from app.services import reminder_service

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("worker")

POLL_INTERVAL_SECONDS = 30
stop_event = threading.Event()


def main() -> None:
    """Run the reminder loop until SIGTERM/SIGINT."""
    signal.signal(signal.SIGTERM, lambda *_: stop_event.set())
    signal.signal(signal.SIGINT, lambda *_: stop_event.set())

    with SessionLocal() as db:
        logger.info("Scheduled %s active payments", reminder_service.sync_all(db))

    while not stop_event.is_set():
        try:
            with SessionLocal() as db:
                fired = reminder_service.process_due(db, datetime.now(timezone.utc))
            if fired:
                logger.info("Sent %s reminders", fired)
        except Exception:
            logger.exception("Reminder cycle failed")
        stop_event.wait(POLL_INTERVAL_SECONDS)


if __name__ == "__main__":
    main()
