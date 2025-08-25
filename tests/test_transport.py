"""Unit tests for HTTP transport layer."""

import json
from unittest.mock import patch
from typing import Dict, Any

import pytest
import responses
import requests

from hunter_client.transport import HttpTransport
from hunter_client.exceptions import (
    HunterAPIError,
    HunterAuthenticationError,
    HunterRateLimitError,
    HunterNetworkError,
    HunterValidationError,
)


class TestHttpTransportInit:
    """Test HttpTransport initialization."""

    def test_init_with_valid_params(self) -> None:
        """Test successful initialization with valid parameters."""
        transport = HttpTransport(
            api_key="test_key",
            base_url="https://api.hunter.io/v2/",
            timeout=30,
            max_retries=3,
        )
        
        assert transport._api_key == "test_key"
        assert transport._base_url == "https://api.hunter.io/v2/"
        assert transport._timeout == 30
        assert transport._session is not None

    def test_init_with_default_params(self) -> None:
        """Test initialization with default parameters."""
        transport = HttpTransport(api_key="test_key")
        
        assert transport._api_key == "test_key"
        assert transport._base_url == "https://api.hunter.io/v2/"
        assert transport._timeout == 30

    def test_init_strips_trailing_slash_from_base_url(self) -> None:
        """Test that trailing slash is properly handled in base URL."""
        transport = HttpTransport(
            api_key="test_key",
            base_url="https://api.hunter.io/v2",
        )
        
        assert transport._base_url == "https://api.hunter.io/v2/"

    def test_init_with_empty_api_key_raises_error(self) -> None:
        """Test that empty API key raises ValueError."""
        with pytest.raises(ValueError, match="API key must be a non-empty string"):
            HttpTransport(api_key="")

    def test_init_with_none_api_key_raises_error(self) -> None:
        """Test that None API key raises ValueError."""
        with pytest.raises(ValueError, match="API key must be a non-empty string"):
            HttpTransport(api_key=None)  # type: ignore

    def test_init_with_empty_base_url_raises_error(self) -> None:
        """Test that empty base URL raises ValueError."""
        with pytest.raises(ValueError, match="Base URL must be a non-empty string"):
            HttpTransport(api_key="test_key", base_url="")

    def test_init_with_invalid_timeout_raises_error(self) -> None:
        """Test that invalid timeout raises ValueError."""
        with pytest.raises(ValueError, match="Timeout must be a positive integer"):
            HttpTransport(api_key="test_key", timeout=0)

    def test_init_with_negative_max_retries_raises_error(self) -> None:
        """Test that negative max_retries raises ValueError."""
        with pytest.raises(ValueError, match="Max retries must be a non-negative integer"):
            HttpTransport(api_key="test_key", max_retries=-1)


class TestHttpTransportGet:
    """Test HttpTransport GET requests."""

    def setup_method(self) -> None:
        """Set up test fixtures."""
        self.transport = HttpTransport(api_key="test_api_key")
        self.test_endpoint = "domain-search"
        self.test_url = "https://api.hunter.io/v2/domain-search"

    @responses.activate
    def test_successful_get_request(self) -> None:
        """Test successful GET request with JSON response."""
        expected_data = {"data": {"domain": "example.com", "emails": []}}
        
        responses.add(
            responses.GET,
            self.test_url,
            json=expected_data,
            status=200,
        )
        
        result = self.transport.get(self.test_endpoint, {"domain": "example.com"})
        
        assert result == expected_data
        assert len(responses.calls) == 1
        
        # Verify API key was included in request
        request_params = responses.calls[0].request.url.split('?')[1]
        assert "api_key=test_api_key" in request_params
        assert "domain=example.com" in request_params

    @responses.activate
    def test_get_request_with_no_params(self) -> None:
        """Test GET request without additional parameters."""
        expected_data = {"data": {"result": "success"}}
        
        responses.add(
            responses.GET,
            self.test_url,
            json=expected_data,
            status=200,
        )
        
        result = self.transport.get(self.test_endpoint)
        
        assert result == expected_data
        
        # Verify only API key was included
        request_params = responses.calls[0].request.url.split('?')[1]
        assert "api_key=test_api_key" in request_params

    def test_get_request_with_empty_endpoint_raises_error(self) -> None:
        """Test that empty endpoint raises ValueError."""
        with pytest.raises(ValueError, match="Endpoint must be a non-empty string"):
            self.transport.get("")

    def test_get_request_with_none_endpoint_raises_error(self) -> None:
        """Test that None endpoint raises ValueError."""
        with pytest.raises(ValueError, match="Endpoint must be a non-empty string"):
            self.transport.get(None)  # type: ignore

    @responses.activate
    def test_get_request_handles_leading_slash_in_endpoint(self) -> None:
        """Test that leading slash in endpoint is handled correctly."""
        expected_data = {"data": {"result": "success"}}
        
        responses.add(
            responses.GET,
            self.test_url,
            json=expected_data,
            status=200,
        )
        
        result = self.transport.get("/domain-search")
        
        assert result == expected_data


class TestHttpTransportErrorHandling:
    """Test HttpTransport error handling."""

    def setup_method(self) -> None:
        """Set up test fixtures."""
        # Use max_retries=0 to disable retries for error handling tests
        self.transport = HttpTransport(api_key="test_api_key", max_retries=0)
        self.test_endpoint = "domain-search"
        self.test_url = "https://api.hunter.io/v2/domain-search"

    @responses.activate
    def test_authentication_error_401(self) -> None:
        """Test handling of 401 authentication error."""
        error_response = {
            "errors": [
                {
                    "id": 1001,
                    "code": 401,
                    "details": "Invalid API key provided"
                }
            ]
        }
        
        responses.add(
            responses.GET,
            self.test_url,
            json=error_response,
            status=401,
        )
        
        with pytest.raises(HunterAuthenticationError) as exc_info:
            self.transport.get(self.test_endpoint)
        
        assert exc_info.value.status_code == 401
        assert exc_info.value.error_id == 1001
        assert "Invalid API key provided" in str(exc_info.value)

    @responses.activate
    def test_rate_limit_error_429(self) -> None:
        """Test handling of 429 rate limit error."""
        error_response = {
            "errors": [
                {
                    "id": 1002,
                    "code": 429,
                    "details": "Rate limit exceeded"
                }
            ]
        }
        
        responses.add(
            responses.GET,
            self.test_url,
            json=error_response,
            status=429,
        )
        
        with pytest.raises(HunterRateLimitError) as exc_info:
            self.transport.get(self.test_endpoint)
        
        assert exc_info.value.status_code == 429
        assert exc_info.value.error_id == 1002
        assert "Rate limit exceeded" in str(exc_info.value)

    @responses.activate
    def test_validation_error_400(self) -> None:
        """Test handling of 400 validation error."""
        error_response = {
            "errors": [
                {
                    "id": 1003,
                    "code": 400,
                    "details": "Invalid domain format provided"
                }
            ]
        }
        
        responses.add(
            responses.GET,
            self.test_url,
            json=error_response,
            status=400,
        )
        
        with pytest.raises(HunterValidationError) as exc_info:
            self.transport.get(self.test_endpoint)
        
        assert "Invalid domain format provided" in str(exc_info.value)

    @responses.activate
    def test_generic_api_error_500(self) -> None:
        """Test handling of generic 500 server error."""
        error_response = {
            "errors": [
                {
                    "id": 1004,
                    "code": 500,
                    "details": "Internal server error"
                }
            ]
        }
        
        responses.add(
            responses.GET,
            self.test_url,
            json=error_response,
            status=500,
        )
        
        with pytest.raises(HunterAPIError) as exc_info:
            self.transport.get(self.test_endpoint)
        
        assert exc_info.value.status_code == 500
        assert exc_info.value.error_id == 1004
        assert "Internal server error" in str(exc_info.value)

    @responses.activate
    def test_error_with_message_field(self) -> None:
        """Test handling of error response with message field."""
        error_response = {"message": "Something went wrong"}
        
        responses.add(
            responses.GET,
            self.test_url,
            json=error_response,
            status=500,
        )
        
        with pytest.raises(HunterAPIError) as exc_info:
            self.transport.get(self.test_endpoint)
        
        assert "Something went wrong" in str(exc_info.value)

    @responses.activate
    def test_error_with_invalid_json_response(self) -> None:
        """Test handling of error response with invalid JSON."""
        responses.add(
            responses.GET,
            self.test_url,
            body="Invalid JSON response",
            status=500,
        )
        
        with pytest.raises(HunterAPIError) as exc_info:
            self.transport.get(self.test_endpoint)
        
        assert exc_info.value.status_code == 500

    @responses.activate
    def test_successful_response_with_invalid_json_raises_network_error(self) -> None:
        """Test that successful response with invalid JSON raises network error."""
        responses.add(
            responses.GET,
            self.test_url,
            body="Invalid JSON",
            status=200,
        )
        
        with pytest.raises(HunterNetworkError) as exc_info:
            self.transport.get(self.test_endpoint)
        
        assert "Invalid JSON response" in str(exc_info.value)


class TestHttpTransportNetworkErrors:
    """Test HttpTransport network error handling."""

    def setup_method(self) -> None:
        """Set up test fixtures."""
        self.transport = HttpTransport(api_key="test_api_key")
        self.test_endpoint = "domain-search"

    def test_timeout_error(self) -> None:
        """Test handling of request timeout."""
        with patch.object(self.transport._session, 'get') as mock_get:
            mock_get.side_effect = requests.exceptions.Timeout("Request timed out")
            
            with pytest.raises(HunterNetworkError) as exc_info:
                self.transport.get(self.test_endpoint)
            
            assert "Request timed out" in str(exc_info.value)

    def test_connection_error(self) -> None:
        """Test handling of connection error."""
        with patch.object(self.transport._session, 'get') as mock_get:
            mock_get.side_effect = requests.exceptions.ConnectionError("Connection failed")
            
            with pytest.raises(HunterNetworkError) as exc_info:
                self.transport.get(self.test_endpoint)
            
            assert "Failed to establish connection" in str(exc_info.value)

    def test_generic_request_exception(self) -> None:
        """Test handling of generic request exception."""
        with patch.object(self.transport._session, 'get') as mock_get:
            mock_get.side_effect = requests.exceptions.RequestException("Generic error")
            
            with pytest.raises(HunterNetworkError) as exc_info:
                self.transport.get(self.test_endpoint)
            
            assert "Network request failed" in str(exc_info.value)


class TestHttpTransportContextManager:
    """Test HttpTransport context manager functionality."""

    def test_context_manager_usage(self) -> None:
        """Test using HttpTransport as context manager."""
        with HttpTransport(api_key="test_key") as transport:
            assert transport._api_key == "test_key"
            assert transport._session is not None

    def test_context_manager_cleanup(self) -> None:
        """Test that context manager properly cleans up resources."""
        transport = HttpTransport(api_key="test_key")
        
        with patch.object(transport, 'close') as mock_close:
            with transport:
                pass
            
            mock_close.assert_called_once()

    def test_close_method(self) -> None:
        """Test explicit close method."""
        transport = HttpTransport(api_key="test_key")
        session = transport._session
        
        with patch.object(session, 'close') as mock_close:
            transport.close()
            mock_close.assert_called_once()


class TestHttpTransportSessionConfiguration:
    """Test HttpTransport session configuration."""

    def test_session_headers(self) -> None:
        """Test that session has correct default headers."""
        transport = HttpTransport(api_key="test_key")
        
        headers = transport._session.headers
        assert headers['User-Agent'] == 'hunter-client-python/0.1.0'
        assert headers['Accept'] == 'application/json'
        assert headers['Content-Type'] == 'application/json'

    def test_session_retry_configuration(self) -> None:
        """Test that session has retry configuration."""
        transport = HttpTransport(api_key="test_key", max_retries=5)
        
        # Verify that adapters are configured
        http_adapter = transport._session.get_adapter('http://')
        https_adapter = transport._session.get_adapter('https://')
        
        assert http_adapter is not None
        assert https_adapter is not None