"""Email finder service for Hunter.io API."""

import re
from typing import Any, Dict, Optional

from hunter_client.exceptions import HunterValidationError
from hunter_client.models import EmailFinderResult
from hunter_client.transport import HttpTransport

# Maximum domain name length according to RFC standards
MAX_DOMAIN_LENGTH = 253
# Maximum reasonable name length
MAX_NAME_LENGTH = 100


class EmailFinderService:
    """Service for email finder operations.

    This service handles the Hunter.io email finder API endpoint which
    finds the most likely email address for a person at a specific domain.
    It provides validation for both domain and name parameters.

    The service validates domain format according to RFC standards and
    name format to ensure they contain only valid characters. It handles
    cases where no email is found by returning None.

    Attributes:
        _transport: HTTP transport instance for API communication
        _domain_pattern: Compiled regex pattern for domain validation
        _name_pattern: Compiled regex pattern for name validation
    """

    # Domain validation regex pattern
    # Matches valid domain names including subdomains
    _domain_pattern = re.compile(
        r"^(?:[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?\.)*"
        r"[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?$"
    )

    # Name validation regex pattern
    # Allows Unicode letters, spaces, hyphens, apostrophes, and dots
    _name_pattern = re.compile(r"^[a-zA-ZÀ-ÿ\u0100-\u017F\u0180-\u024F\s\-'.]+$")

    def __init__(self, transport: HttpTransport) -> None:
        """Initialize email finder service.

        Args:
            transport: HTTP transport instance for API communication
        """
        self._transport = transport

    def find_email(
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
            HunterNetworkError: For network-related errors
        """
        self._validate_domain(domain)
        self._validate_name(first_name, "First name")
        self._validate_name(last_name, "Last name")

        request_params: Dict[str, Any] = {
            "domain": domain,
            "first_name": first_name.strip(),
            "last_name": last_name.strip(),
        }

        response_data = self._transport.get("email-finder", request_params)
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

        format_issues = []
        if domain.startswith(".") or domain.endswith("."):
            format_issues.append("cannot start or end with dot")
        if ".." in domain:
            format_issues.append("cannot contain consecutive dots")
        if " " in domain:
            format_issues.append("cannot contain spaces")

        if format_issues:
            issues_text = ", ".join(format_issues)
            raise HunterValidationError(f"Domain {issues_text}: {domain}")

    def _check_domain_structure(self, domain: str) -> None:
        """Check domain structure and format compliance."""
        self._validate_domain_labels(domain)

        structure_issues = []
        if not self._domain_pattern.match(domain):
            structure_issues.append("invalid format")
        if "." not in domain:
            structure_issues.append("must contain at least one dot")
        else:
            tld = domain.split(".")[-1]
            if len(tld) < 2:
                structure_issues.append("top-level domain too short")

        if structure_issues:
            issues_text = ", ".join(structure_issues)
            raise HunterValidationError(f"Domain {issues_text}: {domain}")

    def _validate_domain_labels(self, domain: str) -> None:
        """Validate individual domain labels."""
        if "-" not in domain:
            return
        labels = domain.split(".")
        for label in labels:
            if label.startswith("-") or label.endswith("-"):
                error_msg = f"Domain labels cannot start or end with hyphen: {domain}"
                raise HunterValidationError(error_msg)

    def _validate_name(self, name: str, field_name: str) -> None:
        """Validate name parameter.

        Args:
            name: Name value to validate
            field_name: Name of the field for error messages

        Raises:
            HunterValidationError: If name format is invalid
        """
        if not name or not isinstance(name, str):
            raise HunterValidationError(f"{field_name} must be a non-empty string")

        cleaned_name = name.strip()
        validation_issues = []

        if not cleaned_name:
            validation_issues.append("cannot be empty or whitespace only")
        elif len(cleaned_name) > MAX_NAME_LENGTH:
            validation_issues.append(f"too long (max {MAX_NAME_LENGTH} characters)")
        elif not self._name_pattern.match(cleaned_name):
            validation_issues.append("contains invalid characters")

        if validation_issues:
            raise HunterValidationError(f"{field_name} {validation_issues[0]}: {name}")

    def _parse_response(
        self, response_data: Dict[str, Any]
    ) -> Optional[EmailFinderResult]:
        """Parse API response into EmailFinderResult object.

        Args:
            response_data: Raw API response data

        Returns:
            Parsed EmailFinderResult object or None if no email found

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

        # Check if email was found
        email = response_content.get("email")
        if not email:
            return None

        # Parse the email finder result
        try:
            return EmailFinderResult(
                email=email,
                score=response_content.get("score", 0),
                first_name=response_content.get("first_name", ""),
                last_name=response_content.get("last_name", ""),
                position=response_content.get("position"),
                twitter=response_content.get("twitter"),
                linkedin_url=response_content.get("linkedin_url"),
            )
        except (ValueError, TypeError) as exc:
            raise HunterValidationError(
                f"Invalid email finder result data: {exc}"
            ) from exc
