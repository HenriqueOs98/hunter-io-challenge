"""Tests for Hunter.io client exception classes."""

import pytest

from hunter_client.exceptions import (
    HunterError,
    HunterAPIError,
    HunterAuthenticationError,
    HunterRateLimitError,
    HunterValidationError,
    HunterNetworkError,
    map_http_error_to_exception,
    _create_network_error,
)


class TestHunterError:
    """Test the base HunterError exception."""

    def test_init_with_message(self) -> None:
        """Test HunterError initialization with message."""
        message = "Test error message"
        error = HunterError(message)
        
        assert error.message == message
        assert str(error) == message

    def test_inheritance(self) -> None:
        """Test that HunterError inherits from Exception."""
        error = HunterError("test")
        assert isinstance(error, Exception)


class TestHunterAPIError:
    """Test the HunterAPIError exception."""

    def test_init_with_required_params(self) -> None:
        """Test HunterAPIError initialization with required parameters."""
        message = "API error occurred"
        status_code = 500
        error = HunterAPIError(message, status_code)
        
        assert error.message == message
        assert error.status_code == status_code
        assert error.error_id is None

    def test_init_with_error_id(self) -> None:
        """Test HunterAPIError initialization with error ID."""
        message = "API error occurred"
        status_code = 400
        error_id = 12345
        error = HunterAPIError(message, status_code, error_id)
        
        assert error.message == message
        assert error.status_code == status_code
        assert error.error_id == error_id

    def test_str_without_error_id(self) -> None:
        """Test string representation without error ID."""
        message = "API error occurred"
        status_code = 500
        error = HunterAPIError(message, status_code)
        
        expected = f"HTTP {status_code}: {message}"
        assert str(error) == expected

    def test_str_with_error_id(self) -> None:
        """Test string representation with error ID."""
        message = "API error occurred"
        status_code = 400
        error_id = 12345
        error = HunterAPIError(message, status_code, error_id)
        
        expected = f"HTTP {status_code}: {message} (Error ID: {error_id})"
        assert str(error) == expected

    def test_inheritance(self) -> None:
        """Test that HunterAPIError inherits from HunterError."""
        error = HunterAPIError("test", 500)
        assert isinstance(error, HunterError)
        assert isinstance(error, Exception)


class TestHunterAuthenticationError:
    """Test the HunterAuthenticationError exception."""

    def test_init_with_default_message(self) -> None:
        """Test initialization with default message."""
        error = HunterAuthenticationError()
        
        assert error.status_code == 401
        assert error.error_id is None
        assert "Authentication failed" in error.message

    def test_init_with_custom_message(self) -> None:
        """Test initialization with custom message."""
        custom_message = "Invalid API key provided"
        error = HunterAuthenticationError(custom_message)
        
        assert error.message == custom_message
        assert error.status_code == 401

    def test_init_with_error_id(self) -> None:
        """Test initialization with error ID."""
        error_id = 54321
        error = HunterAuthenticationError(error_id=error_id)
        
        assert error.error_id == error_id
        assert error.status_code == 401

    def test_inheritance(self) -> None:
        """Test that HunterAuthenticationError inherits from HunterAPIError."""
        error = HunterAuthenticationError()
        assert isinstance(error, HunterAPIError)
        assert isinstance(error, HunterError)
        assert isinstance(error, Exception)


class TestHunterRateLimitError:
    """Test the HunterRateLimitError exception."""

    def test_init_with_default_message(self) -> None:
        """Test initialization with default message."""
        error = HunterRateLimitError()
        
        assert error.status_code == 429
        assert error.error_id is None
        assert "Rate limit exceeded" in error.message

    def test_init_with_custom_message(self) -> None:
        """Test initialization with custom message."""
        custom_message = "Too many requests in the last hour"
        error = HunterRateLimitError(custom_message)
        
        assert error.message == custom_message
        assert error.status_code == 429

    def test_init_with_error_id(self) -> None:
        """Test initialization with error ID."""
        error_id = 98765
        error = HunterRateLimitError(error_id=error_id)
        
        assert error.error_id == error_id
        assert error.status_code == 429

    def test_inheritance(self) -> None:
        """Test that HunterRateLimitError inherits from HunterAPIError."""
        error = HunterRateLimitError()
        assert isinstance(error, HunterAPIError)
        assert isinstance(error, HunterError)
        assert isinstance(error, Exception)


class TestHunterValidationError:
    """Test the HunterValidationError exception."""

    def test_init_with_message(self) -> None:
        """Test initialization with validation message."""
        message = "Invalid email format"
        error = HunterValidationError(message)
        
        assert "Validation error:" in error.message
        assert message in error.message

    def test_inheritance(self) -> None:
        """Test that HunterValidationError inherits from HunterError."""
        error = HunterValidationError("test")
        assert isinstance(error, HunterError)
        assert isinstance(error, Exception)
        # Should not inherit from HunterAPIError
        assert not isinstance(error, HunterAPIError)


class TestHunterNetworkError:
    """Test the HunterNetworkError exception."""

    def test_init_with_message(self) -> None:
        """Test initialization with network error message."""
        message = "Connection refused"
        error = HunterNetworkError(message)
        
        assert "Network error:" in error.message
        assert message in error.message
        assert "Please check your connection" in error.message

    def test_inheritance(self) -> None:
        """Test that HunterNetworkError inherits from HunterError."""
        error = HunterNetworkError("test")
        assert isinstance(error, HunterError)
        assert isinstance(error, Exception)
        # Should not inherit from HunterAPIError
        assert not isinstance(error, HunterAPIError)


class TestErrorMappingUtilities:
    """Test error mapping utility functions."""

    def test_map_http_error_401(self) -> None:
        """Test mapping HTTP 401 to HunterAuthenticationError."""
        message = "Unauthorized"
        error_id = 123
        
        result = map_http_error_to_exception(401, message, error_id)
        
        assert isinstance(result, HunterAuthenticationError)
        assert result.message == message
        assert result.status_code == 401
        assert result.error_id == error_id

    def test_map_http_error_429(self) -> None:
        """Test mapping HTTP 429 to HunterRateLimitError."""
        message = "Too Many Requests"
        error_id = 456
        
        result = map_http_error_to_exception(429, message, error_id)
        
        assert isinstance(result, HunterRateLimitError)
        assert result.message == message
        assert result.status_code == 429
        assert result.error_id == error_id

    def test_map_http_error_400_validation(self) -> None:
        """Test mapping HTTP 400 with validation keywords to HunterValidationError."""
        validation_messages = [
            "Invalid email format",
            "Required field missing",
            "Validation failed",
            "Invalid domain format",
        ]
        
        for message in validation_messages:
            result = map_http_error_to_exception(400, message)
            assert isinstance(result, HunterValidationError)
            assert message in result.message

    def test_map_http_error_400_non_validation(self) -> None:
        """Test mapping HTTP 400 without validation keywords to HunterAPIError."""
        message = "Bad request for unknown reason"
        error_id = 789
        
        result = map_http_error_to_exception(400, message, error_id)
        
        assert isinstance(result, HunterAPIError)
        assert not isinstance(result, HunterValidationError)
        assert result.message == message
        assert result.status_code == 400
        assert result.error_id == error_id

    def test_map_http_error_other_status(self) -> None:
        """Test mapping other HTTP status codes to HunterAPIError."""
        status_codes = [500, 502, 503, 404]
        
        for status_code in status_codes:
            message = f"Error {status_code}"
            result = map_http_error_to_exception(status_code, message)
            
            assert isinstance(result, HunterAPIError)
            assert result.status_code == status_code
            assert result.message == message

    def test_create_network_error_timeout(self) -> None:
        """Test creating network error from timeout exception."""
        timeout_exception = Exception("Request timeout occurred")
        
        result = _create_network_error(timeout_exception)
        
        assert isinstance(result, HunterNetworkError)
        assert "Request timed out" in result.message

    def test_create_network_error_connection(self) -> None:
        """Test creating network error from connection exception."""
        connection_exception = Exception("Connection refused by server")
        
        result = _create_network_error(connection_exception)
        
        assert isinstance(result, HunterNetworkError)
        assert "Failed to establish connection" in result.message

    def test_create_network_error_dns(self) -> None:
        """Test creating network error from DNS exception."""
        dns_exception = Exception("DNS name resolution failed")
        
        result = _create_network_error(dns_exception)
        
        assert isinstance(result, HunterNetworkError)
        assert "DNS resolution failed" in result.message

    def test_create_network_error_generic(self) -> None:
        """Test creating network error from generic exception."""
        generic_exception = Exception("Some network error")
        
        result = _create_network_error(generic_exception)
        
        assert isinstance(result, HunterNetworkError)
        assert "Network request failed" in result.message
        assert "Some network error" in result.message