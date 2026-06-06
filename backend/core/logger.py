import sys
import os
from loguru import logger
from backend.core.config import settings

def setup_logger():
    
    logger.remove()

    logger.add(
        sys.stdout,
        format = "<green>{time:YYYY-MM-DD HH:mm:ss}</green> | "
                 "<level>{level: <8}</level> | "
                 "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> | "
                 "<level>{message}</level>",
        level = settings.log_level,
        colorize = True,
    )

    logger.add(
        "logs/docsense.log",
        format = "{time:YYYY-MM-DD HH:mm:ss} | {level} | {name}:{function}:{line} | {message}",
        level = "DEBUG",
        rotation = "10 MB",
        retention = "7 days",
        compression = "zip",
        serialize = True,
    )

    return logger

os.makedirs("logs", exist_ok = True)

setup_logger()