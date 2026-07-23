"""
Timing Decorator Utility for Pipeline Execution Tracking.
"""

import time
import functools
from typing import Callable, Any
from .logger import setup_logger

logger = setup_logger("RPI.Timing")

def time_stage(stage_name: str) -> Callable:
    """Decorator to measure and log execution time of a pipeline stage."""
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            logger.info(f"START Stage: {stage_name}")
            start_time = time.perf_counter()
            try:
                result = func(*args, **kwargs)
                elapsed_ms = (time.perf_counter() - start_time) * 1000
                logger.info(f"END Stage: {stage_name} | Execution Time: {elapsed_ms:.2f} ms")
                return result
            except Exception as e:
                elapsed_ms = (time.perf_counter() - start_time) * 1000
                logger.error(f"FAIL Stage: {stage_name} after {elapsed_ms:.2f} ms | Error: {str(e)}")
                raise
        return wrapper
    return decorator
