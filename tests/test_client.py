"""Tests for the main HunterClient class."""

import pytest
import responses
from unittest.mock import Mock, patch

from hunter_client import HunterClient
from hunter_client.exceptions import (
    HunterValidationError,
    HunterAPIError,
    HunterAuthenticationError,
    HunterRateLimitError,
    HunterNetworkError,
)
from hunter_client.models import (
    DomainSearchResult,
    EmailFinderResult,
    EmailVerificationResult,
    EmailAddress,
    Source,
)


class TestHunterClientInitialization:
    """Test HunterClient initialization and configuration."""

    def test_init_with_valid_api_key(self):
        """Test client initialization with valid API key."""
        client = HunterClient(api_key="test_api_key")
        assert client is not None

    def test_init_with_custom_timeout(self):
        """Test client initialization with custom timeout."""
        client = HunterClient(api_key="test_api_key", timeout=60)
        assert client is not None

    def test_init_with_empty_api_key_raises_error(self):
        """Test that empty API key raises ValueError."""
        with pytest.raises(ValueError, match="API key must be a non-empty string"):
            HunterClient(api_key="")

    def test_init_with_none_api_key_raises_error(self):
        """Test that None API key raises ValueError."""
        with pytest.raises(ValueError, match="API key must be a non-empty string"):
            HunterClient(api_key=None)

    def test_init_with_invalid_timeout_raises_error(self):
        """Test that invalid timeout raises ValueError."""
        with pytest.raises(ValueError, match="Timeout must be a positive integer"):
            HunterClient(api_key="test_api_key", timeout=0)

    def test_init_with_negative_timeout_raises_error(self):
        """Test that negative timeout raises ValueError."""
        with pytest.raises(ValueError, match="Timeout must be a positive integer"):
            HunterClient(api_key="test_api_key", timeout=-1)

    def test_init_with_non_integer_timeout_raises_error(self):
        """Test that non-integer timeout raises ValueError."""
        with pytest.raises(ValueError, match="Timeout must be a positive integer"):
            HunterClient(api_key="test_api_key", timeout="30")


class TestHunterClientDomainSearch:
    """Test HunterClient domain search functionality."""

    @responses.activate
    def test_domain_search_success(self):
        """Test successful domain search."""
        # Mock API response
        responses.add(
            responses.GET,
            "https://api.hunter.io/v2/domain-search",
            json={
                "data": {
                    "domain": "example.com",
                    "disposable": False,
                    "webmail": False,
                    "accept_all": False,
                    "pattern": "{first}.{last}",
                    "organization": "Example Corp",
                    "emails": [
                        {
                            "value": "john.doe@example.com",
                            "type": "personal",
                            "confidence": 95,
                            "sources": [
                                {
                                    "domain": "example.com",
                                    "uri": "https://example.com/about",
                                    "extracted_on": "2023-01-01",
                                    "last_seen_on": "2023-01-01",
                                    "still_on_page": True,
                                }
                            ],
                            "first_name": "John",
                            "last_name": "Doe",
                            "position": "CEO",
                        }
                    ],
                }
            },
            status=200,
        )

        client = HunterClient(api_key="test_api_key")
        result = client.domain_search("example.com")

        assert isinstance(result, DomainSearchResult)
        assert result.domain == "example.com"
        assert result.organization == "Example Corp"
        assert len(result.emails) == 1
        assert result.emails[0].value == "john.doe@example.com"

    @responses.activate
    def test_domain_search_with_limit(self):
        """Test domain search with limit parameter."""
        responses.add(
            responses.GET,
            "https://api.hunter.io/v2/domain-search",
            json={
                "data": {
                    "domain": "example.com",
                    "disposable": False,
                    "webmail": False,
                    "accept_all": False,
                    "pattern": None,
                    "organization": None,
                    "emails": [],
                }
            },
            status=200,
        )

        client = HunterClient(api_key="test_api_key")
        result = client.domain_search("example.com", limit=10)

        assert isinstance(result, DomainSearchResult)
        assert result.domain == "example.com"

    def test_domain_search_invalid_domain_raises_error(self):
        """Test that invalid domain raises validation error."""
        client = HunterClient(api_key="test_api_key")
        
        with pytest.raises(HunterValidationError):
            client.domain_search("invalid-domain")

    @responses.activate
    def test_domain_search_api_error(self):
        """Test domain search API error handling."""
        responses.add(
            responses.GET,
            "https://api.hunter.io/v2/domain-search",
            json={
                "errors": [
                    {
                        "id": 400,
                        "code": "bad_request",
                        "details": "Invalid domain format",
                    }
                ]
            },
            status=400,
        )

        client = HunterClient(api_key="test_api_key")
        
        # The error mapping treats 400 errors as validation errors
        with pytest.raises(HunterValidationError):
            client.domain_search("example.com")


class TestHunterClientEmailFinder:
    """Test HunterClient email finder functionality."""

    @responses.activate
    def test_email_finder_success(self):
        """Test successful email finder."""
        responses.add(
            responses.GET,
            "https://api.hunter.io/v2/email-finder",
            json={
                "data": {
                    "email": "john.doe@example.com",
                    "score": 95,
                    "first_name": "John",
                    "last_name": "Doe",
                    "position": "CEO",
                    "twitter": "@johndoe",
                    "linkedin_url": "https://linkedin.com/in/johndoe",
                }
            },
            status=200,
        )

        client = HunterClient(api_key="test_api_key")
        result = client.email_finder("example.com", "John", "Doe")

        assert isinstance(result, EmailFinderResult)
        assert result.email == "john.doe@example.com"
        assert result.score == 95
        assert result.first_name == "John"
        assert result.last_name == "Doe"

    @responses.activate
    def test_email_finder_not_found(self):
        """Test email finder when no email is found."""
        responses.add(
            responses.GET,
            "https://api.hunter.io/v2/email-finder",
            json={
                "data": {
                    "email": None,
                    "score": 0,
                    "first_name": "John",
                    "last_name": "Doe",
                }
            },
            status=200,
        )

        client = HunterClient(api_key="test_api_key")
        result = client.email_finder("example.com", "John", "Doe")

        assert result is None

    def test_email_finder_invalid_domain_raises_error(self):
        """Test that invalid domain raises validation error."""
        client = HunterClient(api_key="test_api_key")
        
        with pytest.raises(HunterValidationError):
            client.email_finder("invalid-domain", "John", "Doe")

    def test_email_finder_invalid_name_raises_error(self):
        """Test that invalid name raises validation error."""
        client = HunterClient(api_key="test_api_key")
        
        with pytest.raises(HunterValidationError):
            client.email_finder("example.com", "", "Doe")

    def test_email_finder_rate_limit_error(self):
        """Test email finder rate limit error handling."""
        client = HunterClient(api_key="test_api_key")
        
        # Mock the email finder service to raise HunterRateLimitError
        with patch.object(client._email_finder_service, 'find_email') as mock_find_email:
            mock_find_email.side_effect = HunterRateLimitError("Rate limit exceeded", 429)
            
            with pytest.raises(HunterRateLimitError):
                client.email_finder("example.com", "John", "Doe")


class TestHunterClientEmailVerifier:
    """Test HunterClient email verifier functionality."""

    @responses.activate
    def test_email_verifier_success(self):
        """Test successful email verification."""
        responses.add(
            responses.GET,
            "https://api.hunter.io/v2/email-verifier",
            json={
                "data": {
                    "email": "john.doe@example.com",
                    "result": "deliverable",
                    "score": 95,
                    "regexp": True,
                    "gibberish": False,
                    "disposable": False,
                    "webmail": False,
                    "mx_records": True,
                    "smtp_server": True,
                    "smtp_check": True,
                    "accept_all": False,
                    "block": False,
                }
            },
            status=200,
        )

        client = HunterClient(api_key="test_api_key")
        result = client.email_verifier("john.doe@example.com")

        assert isinstance(result, EmailVerificationResult)
        assert result.email == "john.doe@example.com"
        assert result.result == "deliverable"
        assert result.score == 95

    def test_email_verifier_invalid_email_raises_error(self):
        """Test that invalid email raises validation error."""
        client = HunterClient(api_key="test_api_key")
        
        with pytest.raises(HunterValidationError):
            client.email_verifier("invalid-email")

    @responses.activate
    def test_email_verifier_authentication_error(self):
        """Test email verifier authentication error handling."""
        responses.add(
            responses.GET,
            "https://api.hunter.io/v2/email-verifier",
            json={
                "errors": [
                    {
                        "id": 401,
                        "code": "unauthorized",
                        "details": "Invalid API key",
                    }
                ]
            },
            status=401,
        )

        client = HunterClient(api_key="test_api_key")
        
        with pytest.raises(HunterAuthenticationError):
            client.email_verifier("john.doe@example.com")


class TestHunterClientContextManager:
    """Test HunterClient context manager functionality."""

    def test_context_manager_usage(self):
        """Test client as context manager."""
        with HunterClient(api_key="test_api_key") as client:
            assert client is not None

    def test_context_manager_cleanup(self):
        """Test that context manager properly cleans up resources."""
        with patch.object(HunterClient, 'close') as mock_close:
            with HunterClient(api_key="test_api_key") as client:
                pass
            mock_close.assert_called_once()

    def test_close_method(self):
        """Test explicit close method."""
        client = HunterClient(api_key="test_api_key")
        
        with patch.object(client._transport, 'close') as mock_transport_close:
            client.close()
            mock_transport_close.assert_called_once()


class TestHunterClientIntegration:
    """Integration-style tests for HunterClient."""

    @responses.activate
    def test_full_workflow_integration(self):
        """Test complete workflow using all client methods."""
        # Mock domain search response
        responses.add(
            responses.GET,
            "https://api.hunter.io/v2/domain-search",
            json={
                "data": {
                    "domain": "example.com",
                    "disposable": False,
                    "webmail": False,
                    "accept_all": False,
                    "pattern": "{first}.{last}",
                    "organization": "Example Corp",
                    "emails": [
                        {
                            "value": "john.doe@example.com",
                            "type": "personal",
                            "confidence": 95,
                            "sources": [
                                {
                                    "domain": "example.com",
                                    "uri": "https://example.com/about",
                                    "extracted_on": "2023-01-01",
                                    "last_seen_on": "2023-01-01",
                                    "still_on_page": True,
                                }
                            ],
                            "first_name": "John",
                            "last_name": "Doe",
                        }
                    ],
                }
            },
            status=200,
        )

        # Mock email finder response
        responses.add(
            responses.GET,
            "https://api.hunter.io/v2/email-finder",
            json={
                "data": {
                    "email": "jane.smith@example.com",
                    "score": 90,
                    "first_name": "Jane",
                    "last_name": "Smith",
                    "position": "CTO",
                }
            },
            status=200,
        )

        # Mock email verifier response
        responses.add(
            responses.GET,
            "https://api.hunter.io/v2/email-verifier",
            json={
                "data": {
                    "email": "john.doe@example.com",
                    "result": "deliverable",
                    "score": 95,
                    "regexp": True,
                    "gibberish": False,
                    "disposable": False,
                    "webmail": False,
                    "mx_records": True,
                    "smtp_server": True,
                    "smtp_check": True,
                    "accept_all": False,
                    "block": False,
                }
            },
            status=200,
        )

        # Test complete workflow
        with HunterClient(api_key="test_api_key") as client:
            # 1. Search for emails in domain
            domain_result = client.domain_search("example.com")
            assert isinstance(domain_result, DomainSearchResult)
            assert len(domain_result.emails) == 1

            # 2. Find specific email
            finder_result = client.email_finder("example.com", "Jane", "Smith")
            assert isinstance(finder_result, EmailFinderResult)
            assert finder_result.email == "jane.smith@example.com"

            # 3. Verify email
            verification_result = client.email_verifier("john.doe@example.com")
            assert isinstance(verification_result, EmailVerificationResult)
            assert verification_result.result == "deliverable"

    def test_error_propagation_integration(self):
        """Test that errors are properly propagated through the client."""
        client = HunterClient(api_key="test_api_key")

        # Test validation errors are propagated
        with pytest.raises(HunterValidationError):
            client.domain_search("")

        with pytest.raises(HunterValidationError):
            client.email_finder("example.com", "", "Doe")

        with pytest.raises(HunterValidationError):
            client.email_verifier("invalid-email")

    @responses.activate
    def test_network_error_handling_integration(self):
        """Test network error handling across all methods."""
        # Simulate network timeout
        responses.add(
            responses.GET,
            "https://api.hunter.io/v2/domain-search",
            body=responses.ConnectionError("Network error"),
        )

        client = HunterClient(api_key="test_api_key")
        
        with pytest.raises(HunterNetworkError):
            client.domain_search("example.com")