import logging

from oracle.config import get_settings


def setup_logging():
    settings = get_settings()
    level = getattr(logging, settings.app.LOG_LEVEL.upper(), logging.INFO)

    logging.basicConfig(
        level=level,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    return logging.getLogger("oracle")


logger = setup_logging()
