"""Integration tests for Hunter.io client end-to-end functionality."""

import pytest
import responses
from hunter_client import HunterClient
from hunter_client.exceptions import (
    HunterAPIError,
    HunterAuthenticationError,
    HunterNetworkError,
    HunterRateLimitError,
    HunterValidationError,
)
from hunter_client.models import (
    DomainSearchResult,
    EmailAddress,
    EmailFinderResult,
    EmailVerificationResult,
    Source,
)


class TestHunterClientIntegration:
    """Integration tests for the complete Hunter.io client workflow."""

    def test_complete_workflow_success(self):
        """Test complete workflow with all three API endpoints."""
        with responses.RequestsMock() as rsps:
            # Mock domain search response
            rsps.add(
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
                                        "last_seen_on": "2023-01-15",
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

            # Mock email finder response
            rsps.add(
                responses.GET,
                "https://api.hunter.io/v2/email-finder",
                json={
                    "data": {
                        "email": "jane.smith@example.com",
                        "score": 88,
                        "first_name": "Jane",
                        "last_name": "Smith",
                        "position": "CTO",
                        "twitter": "janesmith",
                        "linkedin_url": "https://linkedin.com/in/janesmith",
                    }
                },
                status=200,
            )

            # Mock email verification response
            rsps.add(
                responses.GET,
                "https://api.hunter.io/v2/email-verifier",
                json={
                    "data": {
                        "email": "test@example.com",
                        "result": "deliverable",
                        "score": 92,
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
            with HunterClient(api_key="test_key") as client:
                # Test domain search
                domain_result = client.domain_search("example.com", limit=10)
                assert isinstance(domain_result, DomainSearchResult)
                assert domain_result.domain == "example.com"
                assert domain_result.organization == "Example Corp"
                assert len(domain_result.emails) == 1
                
                email = domain_result.emails[0]
                assert isinstance(email, EmailAddress)
                assert email.value == "john.doe@example.com"
                assert email.confidence == 95
                assert len(email.sources) == 1
                
                source = email.sources[0]
                assert isinstance(source, Source)
                assert source.domain == "example.com"

                # Test email finder
                finder_result = client.email_finder("example.com", "Jane", "Smith")
                assert isinstance(finder_result, EmailFinderResult)
                assert finder_result.email == "jane.smith@example.com"
                assert finder_result.score == 88
                assert finder_result.position == "CTO"

                # Test email verification
                verification_result = client.email_verifier("test@example.com")
                assert isinstance(verification_result, EmailVerificationResult)
                assert verification_result.email == "test@example.com"
                assert verification_result.result == "deliverable"
                assert verification_result.score == 92
                assert verification_result.regexp is True

    def test_error_handling_integration(self):
        """Test error handling across all endpoints."""
        with responses.RequestsMock() as rsps:
            # Mock authentication error
            rsps.add(
                responses.GET,
                "https://api.hunter.io/v2/domain-search",
                json={
                    "errors": [
                        {
                            "id": 401,
                            "details": "Invalid API key",
                        }
                    ]
                },
                status=401,
            )

            # Mock API error
            rsps.add(
                responses.GET,
                "https://api.hunter.io/v2/email-verifier",
                json={
                    "errors": [
                        {
                            "id": 400,
                            "details": "Invalid email format",
                        }
                    ]
                },
                status=400,
            )

            client = HunterClient(api_key="invalid_key")

            # Test authentication error
            with pytest.raises(HunterAuthenticationError) as exc_info:
                client.domain_search("example.com")
            assert "Invalid API key" in str(exc_info.value)

            # Test API error
            with pytest.raises(HunterValidationError) as exc_info:
                client.email_verifier("test@example.com")
            assert "Invalid email format" in str(exc_info.value)

            client.close()

    def test_validation_errors_integration(self):
        """Test client-side validation errors."""
        client = HunterClient(api_key="test_key")

        # Test domain validation errors
        with pytest.raises(HunterValidationError):
            client.domain_search("")  # Empty domain

        with pytest.raises(HunterValidationError):
            client.domain_search("invalid..domain")  # Invalid domain format

        with pytest.raises(HunterValidationError):
            client.domain_search("example.com", limit=0)  # Invalid limit

        # Test email finder validation errors
        with pytest.raises(HunterValidationError):
            client.email_finder("", "John", "Doe")  # Empty domain

        with pytest.raises(HunterValidationError):
            client.email_finder("example.com", "", "Doe")  # Empty first name

        with pytest.raises(HunterValidationError):
            client.email_finder("example.com", "John", "")  # Empty last name

        # Test email verifier validation errors
        with pytest.raises(HunterValidationError):
            client.email_verifier("")  # Empty email

        with pytest.raises(HunterValidationError):
            client.email_verifier("invalid-email")  # Invalid email format

        with pytest.raises(HunterValidationError):
            client.email_verifier("test@")  # Incomplete email

        client.close()

    def test_network_error_handling(self):
        """Test network error handling."""
        with responses.RequestsMock() as rsps:
            # Mock connection error
            rsps.add(
                responses.GET,
                "https://api.hunter.io/v2/domain-search",
                body=responses.ConnectionError("Connection failed"),
            )

            client = HunterClient(api_key="test_key")

            with pytest.raises(HunterNetworkError) as exc_info:
                client.domain_search("example.com")
            
            assert "Network error" in str(exc_info.value)
            assert "connection" in str(exc_info.value).lower()

            client.close()

    def test_context_manager_functionality(self):
        """Test context manager functionality."""
        with responses.RequestsMock() as rsps:
            rsps.add(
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

            # Test context manager usage
            with HunterClient(api_key="test_key") as client:
                result = client.domain_search("example.com")
                assert isinstance(result, DomainSearchResult)
                assert result.domain == "example.com"

            # Client should be closed automatically after context manager exit

    def test_email_finder_no_result(self):
        """Test email finder when no email is found."""
        with responses.RequestsMock() as rsps:
            rsps.add(
                responses.GET,
                "https://api.hunter.io/v2/email-finder",
                json={
                    "data": {
                        "email": None,
                        "score": 0,
                        "first_name": "",
                        "last_name": "",
                    }
                },
                status=200,
            )

            with HunterClient(api_key="test_key") as client:
                result = client.email_finder("example.com", "Unknown", "Person")
                assert result is None

    def test_client_initialization_errors(self):
        """Test client initialization with invalid parameters."""
        # Test empty API key
        with pytest.raises(ValueError) as exc_info:
            HunterClient(api_key="")
        assert "API key must be a non-empty string" in str(exc_info.value)

        # Test invalid timeout
        with pytest.raises(ValueError) as exc_info:
            HunterClient(api_key="test_key", timeout=0)
        assert "Timeout must be a positive integer" in str(exc_info.value)

        # Test non-string API key
        with pytest.raises(ValueError) as exc_info:
            HunterClient(api_key=None)  # type: ignore
        assert "API key must be a non-empty string" in str(exc_info.value)

    def test_response_parsing_edge_cases(self):
        """Test response parsing with edge cases and malformed data."""
        with responses.RequestsMock() as rsps:
            # Mock response with minimal data
            rsps.add(
                responses.GET,
                "https://api.hunter.io/v2/domain-search",
                json={
                    "data": {
                        "domain": "minimal.com",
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

            # Mock email verification with all boolean flags
            rsps.add(
                responses.GET,
                "https://api.hunter.io/v2/email-verifier",
                json={
                    "data": {
                        "email": "test@minimal.com",
                        "result": "unknown",
                        "score": 50,
                        "regexp": False,
                        "gibberish": True,
                        "disposable": True,
                        "webmail": True,
                        "mx_records": False,
                        "smtp_server": False,
                        "smtp_check": False,
                        "accept_all": True,
                        "block": True,
                    }
                },
                status=200,
            )

            with HunterClient(api_key="test_key") as client:
                # Test minimal domain search result
                domain_result = client.domain_search("minimal.com")
                assert domain_result.domain == "minimal.com"
                assert domain_result.pattern is None
                assert domain_result.organization is None
                assert len(domain_result.emails) == 0

                # Test email verification with all flags
                verification_result = client.email_verifier("test@minimal.com")
                assert verification_result.result == "unknown"
                assert verification_result.gibberish is True
                assert verification_result.disposable is True
                assert verification_result.block is True