"""
Custom exception classes for VKarma API
"""
from typing import Any, Dict, Optional


class VKarmaException(Exception):
    """Base exception class for VKarma"""
    
    def __init__(
        self,
        message: str,
        status_code: int = 500,
        error_code: str = "internal_error",
        details: Optional[Dict[str, Any]] = None,
    ):
        self.message = message
        self.status_code = status_code
        self.error_code = error_code
        self.details = details or {}
        super().__init__(self.message)


class AuthenticationError(VKarmaException):
    """Authentication related errors"""
    
    def __init__(self, message: str = "Authentication failed", details: Optional[Dict[str, Any]] = None):
        super().__init__(
            message=message,
            status_code=401,
            error_code="authentication_error",
            details=details,
        )


class AuthorizationError(VKarmaException):
    """Authorization related errors"""
    
    def __init__(self, message: str = "Access denied", details: Optional[Dict[str, Any]] = None):
        super().__init__(
            message=message,
            status_code=403,
            error_code="authorization_error",
            details=details,
        )


class ValidationError(VKarmaException):
    """Data validation errors"""
    
    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None):
        super().__init__(
            message=message,
            status_code=422,
            error_code="validation_error",
            details=details,
        )


class NotFoundError(VKarmaException):
    """Resource not found errors"""
    
    def __init__(self, resource: str = "Resource", details: Optional[Dict[str, Any]] = None):
        super().__init__(
            message=f"{resource} not found",
            status_code=404,
            error_code="not_found",
            details=details,
        )


class ConflictError(VKarmaException):
    """Resource conflict errors"""
    
    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None):
        super().__init__(
            message=message,
            status_code=409,
            error_code="conflict_error",
            details=details,
        )


class RateLimitError(VKarmaException):
    """Rate limiting errors"""
    
    def __init__(self, message: str = "Rate limit exceeded", details: Optional[Dict[str, Any]] = None):
        super().__init__(
            message=message,
            status_code=429,
            error_code="rate_limit_exceeded",
            details=details,
        )


class UsageLimitError(VKarmaException):
    """Usage limit errors"""
    
    def __init__(self, message: str = "Usage limit exceeded", details: Optional[Dict[str, Any]] = None):
        super().__init__(
            message=message,
            status_code=402,
            error_code="usage_limit_exceeded",
            details=details,
        )


class ExternalServiceError(VKarmaException):
    """External service errors (AI, storage, etc.)"""
    
    def __init__(self, service: str, message: str, details: Optional[Dict[str, Any]] = None):
        super().__init__(
            message=f"{service} service error: {message}",
            status_code=503,
            error_code="external_service_error",
            details=details,
        )


class ProcessingError(VKarmaException):
    """File processing and AI generation errors"""
    
    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None):
        super().__init__(
            message=message,
            status_code=422,
            error_code="processing_error",
            details=details,
        )