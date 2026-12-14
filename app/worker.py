import asyncio
import logging
import signal
from datetime import UTC, datetime

from app.db.session import AsyncSessionLocal
from app.services import reminder_service

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("worker")

POLL_INTERVAL_SECONDS = 30


async def main() -> None:
    """Run the reminder loop until SIGTERM/SIGINT."""
    stop_event = asyncio.Event()

    loop = asyncio.get_running_loop()
    for sig in (signal.SIGTERM, signal.SIGINT):
        loop.add_signal_handler(sig, stop_event.set)

    async with AsyncSessionLocal() as db:
        scheduled = await reminder_service.sync_all(db)
        logger.info("Scheduled %s active payments", scheduled)

    while not stop_event.is_set():
        try:
            async with AsyncSessionLocal() as db:
                fired = await reminder_service.process_due(db, datetime.now(UTC))
            if fired:
                logger.info("Sent %s reminders", fired)
        except Exception:
            logger.exception("Reminder cycle failed")

        try:
            await asyncio.wait_for(stop_event.wait(), timeout=POLL_INTERVAL_SECONDS)
        except asyncio.TimeoutError:
            pass


if __name__ == "__main__":
    asyncio.run(main())
