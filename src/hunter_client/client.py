"""Main Hunter.io client implementation."""

from typing import Any, Optional

from .domain_search import DomainSearchService
from .email_finder import EmailFinderService
from .email_verifier import EmailVerifierService
from .models import DomainSearchResult, EmailFinderResult, EmailVerificationResult
from .transport import HttpTransport


class HunterClient:
    """Main client for Hunter.io API services.

    Provides a unified interface to Hunter.io's email discovery and verification
    services including domain search, email finder, and email verification.

    This client handles authentication, request management, and error handling
    for all Hunter.io API endpoints. It uses a layered architecture with
    separate service classes for each API endpoint.

    Attributes:
        _transport: HTTP transport layer for API communication
        _domain_search_service: Service for domain search operations
        _email_finder_service: Service for email finder operations
        _email_verifier_service: Service for email verification operations

    Example:
        Basic usage with context manager:

        >>> with HunterClient(api_key="your_api_key") as client:
        ...     result = client.domain_search("example.com")
        ...     email_result = client.email_finder("example.com", "John", "Doe")
        ...     verification = client.email_verifier("john.doe@example.com")

        Manual resource management:

        >>> client = HunterClient(api_key="your_api_key", timeout=60)
        >>> try:
        ...     result = client.domain_search("example.com", limit=10)
        ... finally:
        ...     client.close()
    """

    def __init__(self, api_key: str, timeout: int = 30) -> None:
        """Initialize Hunter.io client.

        Args:
            api_key: Hunter.io API key for authentication
            timeout: Request timeout in seconds (default: 30)

        Raises:
            ValueError: If api_key is empty or timeout is invalid
        """
        if not api_key or not isinstance(api_key, str):
            raise ValueError("API key must be a non-empty string")

        if not isinstance(timeout, int) or timeout <= 0:
            raise ValueError("Timeout must be a positive integer")

        # Initialize HTTP transport layer
        self._transport = HttpTransport(api_key=api_key, timeout=timeout)

        # Initialize service layers with dependency injection
        self._domain_search_service = DomainSearchService(self._transport)
        self._email_finder_service = EmailFinderService(self._transport)
        self._email_verifier_service = EmailVerifierService(self._transport)

    def domain_search(
        self,
        domain: str,
        limit: Optional[int] = None,
    ) -> DomainSearchResult:
        """Search for email addresses associated with a domain.

        Args:
            domain: Domain name to search for email addresses
            limit: Maximum number of email addresses to return (1-100)

        Returns:
            DomainSearchResult containing found email addresses and metadata

        Raises:
            HunterValidationError: If domain format is invalid or limit is out of range
            HunterAPIError: For API error responses
            HunterAuthenticationError: For authentication failures
            HunterRateLimitError: For rate limit exceeded
            HunterNetworkError: For network-related errors
        """
        return self._domain_search_service.search(domain, limit)

    def email_finder(
        self,
        domain: str,
        first_name: str,
        last_name: str,
    ) -> Optional[EmailFinderResult]:
        """Find email address for a person at a specific domain.

        Args:
            domain: Domain name to search for the email address
            first_name: First name of the person
            last_name: Last name of the person

        Returns:
            EmailFinderResult if email is found, None if no email is found

        Raises:
            HunterValidationError: If domain format is invalid or names are invalid
            HunterAPIError: For API error responses
            HunterAuthenticationError: For authentication failures
            HunterRateLimitError: For rate limit exceeded
            HunterNetworkError: For network-related errors
        """
        return self._email_finder_service.find_email(domain, first_name, last_name)

    def email_verifier(self, email: str) -> EmailVerificationResult:
        """Verify if an email address is valid and deliverable.

        Args:
            email: Email address to verify

        Returns:
            EmailVerificationResult containing verification status and details

        Raises:
            HunterValidationError: If email format is invalid
            HunterAPIError: For API error responses
            HunterAuthenticationError: For authentication failures
            HunterRateLimitError: For rate limit exceeded
            HunterNetworkError: For network-related errors
        """
        return self._email_verifier_service.verify_email(email)

    def close(self) -> None:
        """Close the client and clean up resources.

        This method closes the underlying HTTP transport session.
        After calling this method, the client should not be used.
        """
        self._transport.close()

    def __enter__(self) -> "HunterClient":
        """Context manager entry."""
        return self

    def __exit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        """Context manager exit with cleanup."""
        self.close()
