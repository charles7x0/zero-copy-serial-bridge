import logging
import sys


def configure_logging(verbose: bool = False) -> logging.Logger:
    """
    Configure logging with optional verbosity.
    
    Args:
        verbose: If True, set DEBUG level; otherwise INFO level.
    
    Returns:
        Configured logger instance.
    """
    level = logging.DEBUG if verbose else logging.INFO
    
    logger = logging.getLogger("zero_copy_serial_bridge")
    logger.setLevel(level)
    
    # Remove existing handlers to avoid duplicates
    logger.handlers.clear()
    
    # Console handler
    handler = logging.StreamHandler(sys.stdout)
    handler.setLevel(level)
    
    # Formatter
    formatter = logging.Formatter(
        fmt="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    handler.setFormatter(formatter)
    
    logger.addHandler(handler)
    
    return logger


def get_logger(name: str = "zero_copy_serial_bridge") -> logging.Logger:
    """Get or create a logger instance."""
    return logging.getLogger(name)