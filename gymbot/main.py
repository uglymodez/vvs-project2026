import asyncio
import logging

from gymbot.maxim.bot import run
from gymbot.maxim.config import Config


def main():
    # Avoid request URLs and tokens in logs.
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    logging.getLogger("aiohttp").setLevel(logging.WARNING)
    try:
        config = Config.load()
    except ValueError as exc:
        raise SystemExit(str(exc)) from None
    try:
        asyncio.run(run(config))
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
