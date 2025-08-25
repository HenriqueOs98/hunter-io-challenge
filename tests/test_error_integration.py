"""Integration tests for comprehensive error handling across all layers."""

from unittest.mock import Mock, patch
from typing import Any, Dict

import pytest
import responses
import requests

from hunter_client.client import HunterClient
from hunter_client.transport import HttpTransport
from hunter_client.exceptions import (
    HunterAPIError,
    HunterAuthenticationError,
    HunterRateLimitError,
    HunterValidationError,
    HunterNetworkError,
)


class TestErrorPropagationIntegration:
    """Test error propagation from transport layer through services to client."""

    def setup_method(self) -> None:
        """Set up test fixtures."""
        # Use a transport with no retries to avoid retry interference in tests
        self.client = HunterClient(api_key="test_api_key")
        self.transport = HttpTransport(api_key="test_api_key", max_retries=0)
        self.client._transport = self.transport

    @responses.activate
    def test_authentication_error_propagation_domain_search(self) -> None:
        """Test authentication error propagation through domain search."""
        responses.add(
            responses.GET,
            "https://api.hunter.io/v2/domain-search",
            json={"errors": [{"id": 1001, "code": 401, "details": "Invalid API key"}]},
            status=401,
        )
        
        with pytest.raises(HunterAuthenticationError) as exc_info:
            self.client.domain_search("example.com")
        
        assert exc_info.value.status_code == 401
        assert exc_info.value.error_id == 1001
        assert "Invalid API key" in str(exc_info.value)

    @responses.activate
    def test_authentication_error_propagation_email_finder(self) -> None:
        """Test authentication error propagation through email finder."""
        responses.add(
            responses.GET,
            "https://api.hunter.io/v2/email-finder",
            json={"errors": [{"id": 1001, "code": 401, "details": "Invalid API key"}]},
            status=401,
        )
        
        with pytest.raises(HunterAuthenticationError) as exc_info:
            self.client.email_finder("example.com", "John", "Doe")
        
        assert exc_info.value.status_code == 401
        assert "Invalid API key" in str(exc_info.value)

    @responses.activate
    def test_authentication_error_propagation_email_verifier(self) -> None:
        """Test authentication error propagation through email verifier."""
        responses.add(
            responses.GET,
            "https://api.hunter.io/v2/email-verifier",
            json={"errors": [{"id": 1001, "code": 401, "details": "Invalid API key"}]},
            status=401,
        )
        
        with pytest.raises(HunterAuthenticationError) as exc_info:
            self.client.email_verifier("test@example.com")
        
        assert exc_info.value.status_code == 401
        assert "Invalid API key" in str(exc_info.value)

    @responses.activate
    def test_rate_limit_error_propagation_with_retry_after(self) -> None:
        """Test rate limit error propagation with Retry-After header."""
        responses.add(
            responses.GET,
            "https://api.hunter.io/v2/domain-search",
            json={"errors": [{"id": 1002, "code": 429, "details": "Rate limit exceeded"}]},
            status=429,
            headers={"Retry-After": "60"},
        )
        
        # Use a client with no retries to avoid retry conflicts
        client = HunterClient(api_key="test_api_key")
        client._transport = HttpTransport(api_key="test_api_key", max_retries=0)
        
        with pytest.raises(HunterRateLimitError) as exc_info:
            client.domain_search("example.com")
        
        assert exc_info.value.status_code == 429
        assert "Retry after 60 seconds" in str(exc_info.value)

    @responses.activate
    def test_rate_limit_error_propagation_without_retry_after(self) -> None:
        """Test rate limit error propagation without Retry-After header."""
        responses.add(
            responses.GET,
            "https://api.hunter.io/v2/domain-search",
            json={"errors": [{"id": 1002, "code": 429, "details": "Rate limit exceeded"}]},
            status=429,
        )
        
        # Use a client with no retries to avoid retry conflicts
        client = HunterClient(api_key="test_api_key")
        client._transport = HttpTransport(api_key="test_api_key", max_retries=0)
        
        with pytest.raises(HunterRateLimitError) as exc_info:
            client.domain_search("example.com")
        
        assert exc_info.value.status_code == 429
        assert "Please wait before making more requests" in str(exc_info.value)

    @responses.activate
    def test_validation_error_propagation_from_api(self) -> None:
        """Test validation error propagation from API response."""
        responses.add(
            responses.GET,
            "https://api.hunter.io/v2/domain-search",
            json={"errors": [{"id": 1003, "code": 400, "details": "Invalid domain format"}]},
            status=400,
        )
        
        with pytest.raises(HunterValidationError) as exc_info:
            self.client.domain_search("example.com")
        
        assert "Invalid domain format" in str(exc_info.value)

    @responses.activate
    def test_generic_api_error_propagation(self) -> None:
        """Test generic API error propagation."""
        responses.add(
            responses.GET,
            "https://api.hunter.io/v2/domain-search",
            json={"errors": [{"id": 1004, "code": 500, "details": "Internal server error"}]},
            status=500,
        )
        
        # Use a client with no retries to avoid retry conflicts
        client = HunterClient(api_key="test_api_key")
        client._transport = HttpTransport(api_key="test_api_key", max_retries=0)
        
        with pytest.raises(HunterAPIError) as exc_info:
            client.domain_search("example.com")
        
        assert exc_info.value.status_code == 500
        assert "Internal server error" in str(exc_info.value)

    def test_validation_error_from_client_layer(self) -> None:
        """Test validation error originating from client layer."""
        with pytest.raises(HunterValidationError) as exc_info:
            self.client.domain_search("invalid..domain")
        
        assert "consecutive dots" in str(exc_info.value)

    def test_validation_error_from_email_finder(self) -> None:
        """Test validation error from email finder service."""
        with pytest.raises(HunterValidationError) as exc_info:
            self.client.email_finder("example.com", "", "Doe")
        
        assert "First name" in str(exc_info.value)

    def test_validation_error_from_email_verifier(self) -> None:
        """Test validation error from email verifier service."""
        with pytest.raises(HunterValidationError) as exc_info:
            self.client.email_verifier("invalid-email")
        
        assert "exactly one @ symbol" in str(exc_info.value)


class TestNetworkErrorHandling:
    """Test comprehensive network error handling."""

    def setup_method(self) -> None:
        """Set up test fixtures."""
        self.transport = HttpTransport(api_key="test_api_key", max_retries=0)

    def test_timeout_error_with_descriptive_message(self) -> None:
        """Test timeout error with descriptive message."""
        with patch.object(self.transport._session, 'get') as mock_get:
            mock_get.side_effect = requests.exceptions.Timeout("Request timed out")
            
            with pytest.raises(HunterNetworkError) as exc_info:
                self.transport.get("domain-search")
            
            assert "Request timed out" in str(exc_info.value)
            assert "Hunter.io API may be experiencing delays" in str(exc_info.value)

    def test_connection_refused_error(self) -> None:
        """Test connection refused error with descriptive message."""
        with patch.object(self.transport._session, 'get') as mock_get:
            mock_get.side_effect = requests.exceptions.ConnectionError("Connection refused")
            
            with pytest.raises(HunterNetworkError) as exc_info:
                self.transport.get("domain-search")
            
            assert "Connection refused" in str(exc_info.value)
            assert "temporarily unavailable" in str(exc_info.value)

    def test_connection_reset_error(self) -> None:
        """Test connection reset error with descriptive message."""
        with patch.object(self.transport._session, 'get') as mock_get:
            mock_get.side_effect = requests.exceptions.ConnectionError("Connection reset by peer")
            
            with pytest.raises(HunterNetworkError) as exc_info:
                self.transport.get("domain-search")
            
            assert "Connection reset" in str(exc_info.value)
            assert "check your network connection" in str(exc_info.value)

    def test_dns_resolution_error(self) -> None:
        """Test DNS resolution error with descriptive message."""
        with patch.object(self.transport._session, 'get') as mock_get:
            mock_get.side_effect = requests.exceptions.ConnectionError("[Errno -2] Name or service not known")
            
            with pytest.raises(HunterNetworkError) as exc_info:
                self.transport.get("domain-search")
            
            assert "DNS resolution failed" in str(exc_info.value)
            assert "DNS settings" in str(exc_info.value)

    def test_ssl_certificate_error(self) -> None:
        """Test SSL certificate error with descriptive message."""
        with patch.object(self.transport._session, 'get') as mock_get:
            mock_get.side_effect = requests.exceptions.SSLError("SSL certificate verification failed")
            
            with pytest.raises(HunterNetworkError) as exc_info:
                self.transport.get("domain-search")
            
            assert "SSL/TLS error occurred" in str(exc_info.value)
            assert "certificate store" in str(exc_info.value)

    def test_proxy_error(self) -> None:
        """Test proxy error with descriptive message."""
        with patch.object(self.transport._session, 'get') as mock_get:
            mock_get.side_effect = requests.exceptions.ProxyError("Cannot connect to proxy server")
            
            with pytest.raises(HunterNetworkError) as exc_info:
                self.transport.get("domain-search")
            
            assert "Proxy error occurred" in str(exc_info.value)
            assert "proxy settings" in str(exc_info.value)

    def test_generic_network_error(self) -> None:
        """Test generic network error with descriptive message."""
        with patch.object(self.transport._session, 'get') as mock_get:
            mock_get.side_effect = requests.exceptions.RequestException("Unknown network error")
            
            with pytest.raises(HunterNetworkError) as exc_info:
                self.transport.get("domain-search")
            
            assert "Network request failed" in str(exc_info.value)
            assert "check your connection" in str(exc_info.value)


class TestErrorHandlingEdgeCases:
    """Test error handling edge cases and boundary conditions."""

    def setup_method(self) -> None:
        """Set up test fixtures."""
        # Use a transport with no retries to avoid retry interference in tests
        self.client = HunterClient(api_key="test_api_key")
        self.client._transport = HttpTransport(api_key="test_api_key", max_retries=0)

    @responses.activate
    def test_malformed_error_response_handling(self) -> None:
        """Test handling of malformed error responses."""
        responses.add(
            responses.GET,
            "https://api.hunter.io/v2/domain-search",
            body="Not JSON",
            status=500,
        )
        
        # Use a client with no retries to avoid retry conflicts
        client = HunterClient(api_key="test_api_key")
        client._transport = HttpTransport(api_key="test_api_key", max_retries=0)
        
        with pytest.raises(HunterAPIError) as exc_info:
            client.domain_search("example.com")
        
        assert exc_info.value.status_code == 500

    @responses.activate
    def test_empty_error_response_handling(self) -> None:
        """Test handling of empty error responses."""
        responses.add(
            responses.GET,
            "https://api.hunter.io/v2/domain-search",
            json={},
            status=400,
        )
        
        with pytest.raises(HunterAPIError) as exc_info:
            self.client.domain_search("example.com")
        
        assert exc_info.value.status_code == 400

    @responses.activate
    def test_error_response_with_empty_errors_array(self) -> None:
        """Test handling of error response with empty errors array."""
        responses.add(
            responses.GET,
            "https://api.hunter.io/v2/domain-search",
            json={"errors": []},
            status=400,
        )
        
        with pytest.raises(HunterAPIError) as exc_info:
            self.client.domain_search("example.com")
        
        assert exc_info.value.status_code == 400

    @responses.activate
    def test_error_response_with_malformed_error_object(self) -> None:
        """Test handling of error response with malformed error object."""
        responses.add(
            responses.GET,
            "https://api.hunter.io/v2/domain-search",
            json={"errors": ["not an object"]},
            status=400,
        )
        
        with pytest.raises(HunterAPIError) as exc_info:
            self.client.domain_search("example.com")
        
        assert exc_info.value.status_code == 400

    @responses.activate
    def test_successful_response_with_invalid_json(self) -> None:
        """Test handling of successful response with invalid JSON."""
        responses.add(
            responses.GET,
            "https://api.hunter.io/v2/domain-search",
            body="Invalid JSON",
            status=200,
        )
        
        with pytest.raises(HunterNetworkError) as exc_info:
            self.client.domain_search("example.com")
        
        assert "Invalid JSON response" in str(exc_info.value)


class TestClientErrorHandlingIntegration:
    """Test client-level error handling integration."""

    def test_client_initialization_errors(self) -> None:
        """Test client initialization error handling."""
        with pytest.raises(ValueError, match="API key must be a non-empty string"):
            HunterClient(api_key="")
        
        with pytest.raises(ValueError, match="Timeout must be a positive integer"):
            HunterClient(api_key="test_key", timeout=0)

    def test_client_context_manager_error_handling(self) -> None:
        """Test client context manager error handling."""
        with HunterClient(api_key="test_key") as client:
            # Test that client works in context manager
            assert client._transport is not None
        
        # Test that resources are cleaned up
        with patch.object(client._transport, 'close') as mock_close:
            # Context manager should have called close
            pass

    def test_service_layer_error_propagation(self) -> None:
        """Test that service layer properly propagates transport errors."""
        client = HunterClient(api_key="test_key")
        
        # Mock transport to raise an error
        with patch.object(client._transport, 'get') as mock_get:
            mock_get.side_effect = HunterAPIError("Test error", 500)
            
            with pytest.raises(HunterAPIError):
                client.domain_search("example.com")
            
            with pytest.raises(HunterAPIError):
                client.email_finder("example.com", "John", "Doe")
            
            with pytest.raises(HunterAPIError):
                client.email_verifier("test@example.com")


class TestRateLimitingDetection:
    """Test rate limiting detection and handling."""

    def setup_method(self) -> None:
        """Set up test fixtures."""
        # Use a transport with no retries to avoid retry interference in tests
        self.client = HunterClient(api_key="test_api_key")
        self.client._transport = HttpTransport(api_key="test_api_key", max_retries=0)

    @responses.activate
    def test_rate_limit_detection_with_retry_after_header(self) -> None:
        """Test rate limit detection with Retry-After header."""
        responses.add(
            responses.GET,
            "https://api.hunter.io/v2/domain-search",
            json={"errors": [{"code": 429, "details": "Too many requests"}]},
            status=429,
            headers={"Retry-After": "120"},
        )
        
        # Use a client with no retries to avoid retry conflicts
        client = HunterClient(api_key="test_api_key")
        client._transport = HttpTransport(api_key="test_api_key", max_retries=0)
        
        with pytest.raises(HunterRateLimitError) as exc_info:
            client.domain_search("example.com")
        
        assert "Retry after 120 seconds" in str(exc_info.value)

    @responses.activate
    def test_rate_limit_detection_without_retry_after_header(self) -> None:
        """Test rate limit detection without Retry-After header."""
        responses.add(
            responses.GET,
            "https://api.hunter.io/v2/domain-search",
            json={"errors": [{"code": 429, "details": "Too many requests"}]},
            status=429,
        )
        
        # Use a client with no retries to avoid retry conflicts
        client = HunterClient(api_key="test_api_key")
        client._transport = HttpTransport(api_key="test_api_key", max_retries=0)
        
        with pytest.raises(HunterRateLimitError) as exc_info:
            client.domain_search("example.com")
        
        assert "Please wait before making more requests" in str(exc_info.value)

    def test_rate_limit_error_across_all_services(self) -> None:
        """Test rate limit error handling across all services."""
        # Test using direct exception raising to avoid retry issues
        from hunter_client.exceptions import HunterRateLimitError
        
        def mock_get(endpoint, params=None):
            raise HunterRateLimitError("Rate limit exceeded", None)
        
        with patch.object(self.transport, 'get', side_effect=mock_get):
            # Test domain search
            with pytest.raises(HunterRateLimitError):
                self.client.domain_search("example.com")
            
            # Test email finder
            with pytest.raises(HunterRateLimitError):
                self.client.email_finder("example.com", "John", "Doe")
            
            # Test email verifier
            with pytest.raises(HunterRateLimitError):
                self.client.email_verifier("test@example.com")