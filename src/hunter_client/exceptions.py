"""Exception classes for Hunter.io client."""  # noqa: WPS202

from typing import Optional

# HTTP status codes as constants to avoid magic numbers
_HTTP_UNAUTHORIZED = 401
_HTTP_TOO_MANY_REQUESTS = 429
_HTTP_BAD_REQUEST = 400

# Validation keywords for error classification
_VALIDATION_KEYWORDS = ("invalid", "required", "format", "validation")


class HunterError(Exception):
    """Base exception for all Hunter.io client errors."""

    def __init__(self, message: str) -> None:
        """Initialize the base Hunter error.

        Args:
            message: Human-readable error message
        """
        super().__init__(message)
        self.message = message

    def __str__(self) -> str:
        """Return string representation of the error."""
        return self.message


class HunterAPIError(HunterError):
    """API returned an error response."""

    def __init__(
        self,
        message: str,
        status_code: int,
        error_id: Optional[int] = None,
    ) -> None:
        """Initialize API error with status code and optional error ID.

        Args:
            message: Human-readable error message
            status_code: HTTP status code from the API response
            error_id: Optional Hunter.io API error ID
        """
        super().__init__(message)
        self.status_code = status_code
        self.error_id = error_id

    def __str__(self) -> str:
        """Return formatted string representation of the API error."""
        error_parts = [f"HTTP {self.status_code}: {self.message}"]
        if self.error_id is not None:
            error_parts.append(f"(Error ID: {self.error_id})")
        return " ".join(error_parts)


class HunterAuthenticationError(HunterAPIError):
    """Authentication failed."""

    def __init__(
        self,
        message: str = "Authentication failed. Please check your API key.",
        error_id: Optional[int] = None,
    ) -> None:
        """Initialize authentication error.

        Args:
            message: Human-readable error message
            error_id: Optional Hunter.io API error ID
        """
        super().__init__(message, _HTTP_UNAUTHORIZED, error_id)


class HunterRateLimitError(HunterAPIError):
    """Rate limit exceeded."""

    def __init__(
        self,
        message: str = "Rate limit exceeded. Please wait before making more requests.",
        error_id: Optional[int] = None,
    ) -> None:
        """Initialize rate limit error.

        Args:
            message: Human-readable error message
            error_id: Optional Hunter.io API error ID
        """
        super().__init__(message, _HTTP_TOO_MANY_REQUESTS, error_id)


class HunterValidationError(HunterError):
    """Input validation failed."""

    def __init__(self, message: str) -> None:
        """Initialize validation error.

        Args:
            message: Human-readable validation error message
        """
        super().__init__(f"Validation error: {message}")


class HunterNetworkError(HunterError):
    """Network or connection error."""

    def __init__(self, message: str) -> None:
        """Initialize network error.

        Args:
            message: Human-readable network error message
        """
        error_with_suggestion = (
            f"Network error: {message}. Please check your connection and try again."
        )
        super().__init__(error_with_suggestion)


def map_http_error_to_exception(
    status_code: int,
    message: str,
    error_id: Optional[int] = None,
) -> HunterError:
    """Map HTTP status code to appropriate Hunter exception.

    Args:
        status_code: HTTP status code from API response
        message: Error message from API response
        error_id: Optional Hunter.io API error ID

    Returns:
        Appropriate Hunter exception instance
    """
    if status_code == _HTTP_UNAUTHORIZED:
        return HunterAuthenticationError(message, error_id)

    if status_code == _HTTP_TOO_MANY_REQUESTS:
        return HunterRateLimitError(message, error_id)

    if status_code == _HTTP_BAD_REQUEST:
        return _handle_bad_request_error(message, status_code, error_id)

    return HunterAPIError(message, status_code, error_id)


def _handle_bad_request_error(
    message: str,
    status_code: int,
    error_id: Optional[int]
) -> HunterError:
    """Handle bad request errors and determine if they are validation errors."""
    message_lower = message.lower()
    is_validation_error = any(
        keyword in message_lower for keyword in _VALIDATION_KEYWORDS
    )
    if is_validation_error:
        return HunterValidationError(message)
    return HunterAPIError(message, status_code, error_id)


def _create_network_error(original_exception: Exception) -> HunterNetworkError:
    """Create a network error from an underlying network exception.

    Args:
        original_exception: The original network-related exception

    Returns:
        HunterNetworkError with appropriate message
    """
    error_message = str(original_exception).lower()
    exception_type = type(original_exception).__name__.lower()

    # Check for timeout errors
    if "timeout" in error_message or "timeout" in exception_type:
        return HunterNetworkError(
            "Request timed out. The Hunter.io API may be experiencing delays."
        )

    # Check for DNS errors
    if _is_dns_error(error_message):
        return HunterNetworkError(
            "DNS resolution failed. Please check your internet connection and DNS settings."
        )

    # Check for SSL errors
    if "ssl" in error_message or "certificate" in error_message:
        return HunterNetworkError(
            "SSL/TLS error occurred. Please check your system's certificate store."
        )

    # Check for proxy errors
    if "proxy" in error_message or "proxy" in exception_type:
        return HunterNetworkError(
            "Proxy error occurred. Please check your proxy settings."
        )

    # Check for connection errors
    if "connection" in error_message or "connection" in exception_type:
        return _create_connection_error(error_message)

    # Default network error
    return HunterNetworkError(
        f"Network request failed: {original_exception}. Please check your connection and try again."
    )


def _is_dns_error(error_message: str) -> bool:
    """Check if error message indicates a DNS resolution error."""
    dns_keywords = ["dns", "name resolution", "getaddrinfo", "name or service not known"]
    return any(keyword in error_message for keyword in dns_keywords)


def _create_connection_error(error_message: str) -> HunterNetworkError:
    """Create specific connection error based on error message."""
    if "refused" in error_message:
        return HunterNetworkError(
            "Connection refused. The Hunter.io API may be temporarily unavailable."
        )
    if "reset" in error_message:
        return HunterNetworkError(
            "Connection reset. Please check your network connection and try again."
        )
    return HunterNetworkError(
        "Failed to establish connection to Hunter.io API. Please check your internet connection."
    )
