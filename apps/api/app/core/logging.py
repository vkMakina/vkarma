"""
Structured logging configuration for VKarma
"""
import logging
import logging.config
import sys
from typing import Any, Dict

import structlog
from pythonjsonlogger import jsonlogger

from app.core.config import get_settings

settings = get_settings()


def configure_structlog() -> None:
    """Configure structured logging with structlog"""
    
    # Configure stdlib logging
    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=getattr(logging, settings.LOG_LEVEL.upper()),
    )
    
    # Configure structlog
    processors = [
        # Add timestamp
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.stdlib.PositionalArgumentsFormatter(),
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
        structlog.processors.UnicodeDecoder(),
    ]
    
    if settings.ENVIRONMENT == "development":
        # Pretty console output for development
        processors.append(structlog.dev.ConsoleRenderer())
    else:
        # JSON output for production
        processors.append(structlog.processors.JSONRenderer())
    
    structlog.configure(
        processors=processors,
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        wrapper_class=structlog.stdlib.BoundLogger,
        cache_logger_on_first_use=True,
    )


def get_logger(name: str) -> structlog.BoundLogger:
    """Get a structured logger instance"""
    return structlog.get_logger(name)


# Configure correlation ID processor
def add_correlation_id(logger, method_name, event_dict):
    """Add correlation ID to log events"""
    import contextvars
    
    correlation_id = contextvars.ContextVar('correlation_id', default=None)
    if correlation_id.get():
        event_dict['correlation_id'] = correlation_id.get()
    return event_dict


# Security-aware logging processor
def sanitize_sensitive_data(logger, method_name, event_dict):
    """Remove sensitive data from logs"""
    sensitive_keys = ['password', 'token', 'secret', 'key', 'authorization']
    
    def _sanitize_dict(data: Dict[str, Any]) -> Dict[str, Any]:
        sanitized = {}
        for key, value in data.items():
            if any(sensitive in key.lower() for sensitive in sensitive_keys):
                sanitized[key] = "***REDACTED***"
            elif isinstance(value, dict):
                sanitized[key] = _sanitize_dict(value)
            else:
                sanitized[key] = value
        return sanitized
    
    return _sanitize_dict(event_dict)


# Application-specific log formatters
class VKarmaJSONFormatter(jsonlogger.JsonFormatter):
    """Custom JSON formatter for VKarma logs"""
    
    def add_fields(self, log_record, record, message_dict):
        super().add_fields(log_record, record, message_dict)
        
        # Add service information
        log_record['service'] = 'vkarma-api'
        log_record['environment'] = settings.ENVIRONMENT
        
        # Add request context if available
        import contextvars
        try:
            request_id = contextvars.ContextVar('request_id', default=None).get()
            if request_id:
                log_record['request_id'] = request_id
                
            user_id = contextvars.ContextVar('user_id', default=None).get()
            if user_id:
                log_record['user_id'] = user_id
                
            organization_id = contextvars.ContextVar('organization_id', default=None).get()
            if organization_id:
                log_record['organization_id'] = organization_id
        except LookupError:
            pass


# Logging configuration dictionary
LOGGING_CONFIG = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "json": {
            "()": VKarmaJSONFormatter,
            "format": "%(asctime)s %(name)s %(levelname)s %(message)s"
        },
        "standard": {
            "format": "%(asctime)s [%(levelname)s] %(name)s: %(message)s"
        },
    },
    "handlers": {
        "default": {
            "level": "INFO",
            "formatter": "json" if settings.ENVIRONMENT == "production" else "standard",
            "class": "logging.StreamHandler",
            "stream": "ext://sys.stdout",
        },
        "error": {
            "level": "ERROR",
            "formatter": "json" if settings.ENVIRONMENT == "production" else "standard",
            "class": "logging.StreamHandler",
            "stream": "ext://sys.stderr",
        },
    },
    "loggers": {
        "": {
            "handlers": ["default"],
            "level": settings.LOG_LEVEL.upper(),
            "propagate": False,
        },
        "uvicorn": {
            "handlers": ["default"],
            "level": "INFO",
            "propagate": False,
        },
        "uvicorn.error": {
            "handlers": ["error"],
            "level": "ERROR",
            "propagate": False,
        },
        "sqlalchemy.engine": {
            "handlers": ["default"],
            "level": "WARNING",
            "propagate": False,
        },
        "httpx": {
            "handlers": ["default"],
            "level": "WARNING",
            "propagate": False,
        },
    },
}


def setup_logging() -> None:
    """Initialize logging configuration"""
    # Apply logging configuration
    logging.config.dictConfig(LOGGING_CONFIG)
    
    # Configure structlog
    configure_structlog()
    
    # Log startup message
    logger = get_logger("vkarma.logging")
    logger.info(
        "Logging configured",
        environment=settings.ENVIRONMENT,
        log_level=settings.LOG_LEVEL,
    )