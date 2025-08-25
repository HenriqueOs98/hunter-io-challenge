"""Domain search service for Hunter.io API."""

import re
from typing import Any, Dict, List, Optional

from hunter_client.exceptions import HunterValidationError
from hunter_client.models import DomainSearchResult, EmailAddress, Source
from hunter_client.transport import HttpTransport

# Maximum domain name length according to RFC standards
MAX_DOMAIN_LENGTH = 253


class DomainSearchService:
    """Service for domain search operations.

    This service handles the Hunter.io domain search API endpoint which
    finds email addresses associated with a specific domain. It provides
    comprehensive domain validation and response parsing.

    The service validates domain format according to RFC standards and
    handles various error conditions including invalid domains, API errors,
    and network issues.

    Attributes:
        _transport: HTTP transport instance for API communication
        _domain_pattern: Compiled regex pattern for domain validation
    """

    # Domain validation regex pattern
    # Matches valid domain names including subdomains
    _domain_pattern = re.compile(
        r"^(?:[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?\.)*"
        r"[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?$"
    )

    def __init__(self, transport: HttpTransport) -> None:
        """Initialize domain search service.

        Args:
            transport: HTTP transport instance for API communication
        """
        self._transport = transport

    def search(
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
            HunterNetworkError: For network-related errors
        """
        self._validate_domain(domain)
        if limit is not None:
            self._validate_limit(limit)

        request_params: Dict[str, Any] = {"domain": domain}
        if limit is not None:
            request_params["limit"] = limit

        response_data = self._transport.get("domain-search", request_params)
        return self._parse_response(response_data)

    def _validate_domain(self, domain: str) -> None:
        """Validate domain format.

        Args:
            domain: Domain name to validate

        Raises:
            HunterValidationError: If domain format is invalid
        """
        self._check_domain_type_and_content(domain)
        cleaned_domain = domain.strip()
        self._check_domain_basic_format(cleaned_domain)
        self._check_domain_structure(cleaned_domain)

    def _check_domain_type_and_content(self, domain: str) -> None:
        """Check domain type and basic content validation."""
        if not domain or not isinstance(domain, str):
            raise HunterValidationError("Domain must be a non-empty string")
        if not domain.strip():
            raise HunterValidationError("Domain cannot be empty or whitespace only")

    def _check_domain_basic_format(self, domain: str) -> None:
        """Check basic domain format requirements."""
        if len(domain) > MAX_DOMAIN_LENGTH:
            raise HunterValidationError("Domain name too long (max 253 characters)")
        if domain.startswith(".") or domain.endswith("."):
            raise HunterValidationError(
                f"Domain cannot start or end with dot: {domain}"
            )
        if ".." in domain:
            raise HunterValidationError(
                f"Domain cannot contain consecutive dots: {domain}"
            )
        if " " in domain:
            raise HunterValidationError(f"Domain cannot contain spaces: {domain}")

    def _check_domain_structure(self, domain: str) -> None:
        """Check domain structure and format compliance."""
        self._validate_domain_labels(domain)
        if not self._domain_pattern.match(domain):
            raise HunterValidationError(f"Invalid domain format: {domain}")
        if "." not in domain:
            raise HunterValidationError(
                f"Domain must contain at least one dot: {domain}"
            )
        tld = domain.split(".")[-1]
        if len(tld) < 2:
            raise HunterValidationError(f"Top-level domain too short: {domain}")

    def _validate_domain_labels(self, domain: str) -> None:
        """Validate individual domain labels."""
        if "-" not in domain:
            return
        labels = domain.split(".")
        for label in labels:
            if label.startswith("-") or label.endswith("-"):
                error_msg = f"Domain labels cannot start or end with hyphen: {domain}"
                raise HunterValidationError(error_msg)

    def _validate_limit(self, limit: int) -> None:
        """Validate limit parameter.

        Args:
            limit: Limit value to validate

        Raises:
            HunterValidationError: If limit is out of valid range
        """
        if not isinstance(limit, int):
            raise HunterValidationError("Limit must be an integer")

        if limit < 1 or limit > 100:
            raise HunterValidationError("Limit must be between 1 and 100")

    def _parse_response(self, response_data: Dict[str, Any]) -> DomainSearchResult:
        """Parse API response into DomainSearchResult object.

        Args:
            response_data: Raw API response data

        Returns:
            Parsed DomainSearchResult object

        Raises:
            HunterValidationError: If response format is invalid
        """
        if not isinstance(response_data, dict):
            raise HunterValidationError("Invalid response format: expected dictionary")
        if "data" not in response_data:
            raise HunterValidationError("Invalid response format: missing data section")

        response_content = response_data["data"]
        if not isinstance(response_content, dict):
            raise HunterValidationError(
                "Invalid response format: data section must be a dictionary"
            )

        emails = self._parse_emails(response_content.get("emails", []))
        return DomainSearchResult(
            domain=response_content.get("domain", ""),
            disposable=response_content.get("disposable", False),
            webmail=response_content.get("webmail", False),
            accept_all=response_content.get("accept_all", False),
            pattern=response_content.get("pattern"),
            organization=response_content.get("organization"),
            emails=emails,
        )

    def _parse_emails(self, emails_data: List[Dict[str, Any]]) -> List[EmailAddress]:
        """Parse email addresses from API response.

        Args:
            emails_data: List of email data dictionaries from API response

        Returns:
            List of parsed EmailAddress objects
        """
        if not isinstance(emails_data, list):
            return []  # type: ignore[unreachable]

        emails: List[EmailAddress] = []
        for email_data in emails_data:
            if isinstance(email_data, dict):
                email = self._create_email_from_data(email_data)
                if email is not None:
                    emails.append(email)
        return emails

    def _create_email_from_data(
        self, email_data: Dict[str, Any]
    ) -> Optional[EmailAddress]:
        """Create EmailAddress object from data dictionary."""
        try:
            sources = self._parse_sources(email_data.get("sources", []))
            return EmailAddress(
                value=email_data.get("value", ""),
                type=email_data.get("type", ""),
                confidence=email_data.get("confidence", 0),
                sources=sources,
                first_name=email_data.get("first_name"),
                last_name=email_data.get("last_name"),
                position=email_data.get("position"),
            )
        except (ValueError, TypeError):
            return None

    def _parse_sources(self, sources_data: List[Dict[str, Any]]) -> List[Source]:
        """Parse sources from API response.

        Args:
            sources_data: List of source data dictionaries from API response

        Returns:
            List of parsed Source objects
        """
        if not isinstance(sources_data, list):
            return []  # type: ignore[unreachable]

        sources: List[Source] = []
        for source_data in sources_data:
            if isinstance(source_data, dict) and source_data:
                source = self._create_source_from_data(source_data)
                if source is not None:
                    sources.append(source)
        return sources

    def _create_source_from_data(self, source_data: Dict[str, Any]) -> Optional[Source]:
        """Create Source object from data dictionary."""
        domain = source_data.get("domain", "")
        uri = source_data.get("uri", "")
        if not domain and not uri:
            return None

        try:
            return Source(
                domain=domain,
                uri=uri,
                extracted_on=source_data.get("extracted_on", ""),
                last_seen_on=source_data.get("last_seen_on", ""),
                still_on_page=source_data.get("still_on_page", False),
            )
        except (ValueError, TypeError):
            return None
