"""Email verification service for Hunter.io API."""

import re
from typing import Any, Dict

from hunter_client.exceptions import HunterValidationError
from hunter_client.models import EmailVerificationResult
from hunter_client.transport import (
    HttpTransport,
    MAX_DOMAIN_PART_LENGTH,
    MAX_LOCAL_PART_LENGTH,
)

# Maximum email length according to RFC 5321
MAX_EMAIL_LENGTH = 320

# Common validation characters
HYPHEN_CHAR = "-"


class EmailVerifierService:
    """Service for email verification operations.

    This service handles the Hunter.io email verification API endpoint which
    verifies if an email address is valid and deliverable. It provides
    comprehensive email format validation before making API calls.

    The service validates email format according to RFC 5322 specification
    with practical constraints. It checks both local part (before @) and
    domain part (after @) for compliance with email standards.

    Attributes:
        _transport: HTTP transport instance for API communication
        _email_pattern: Compiled regex pattern for email validation
    """

    # Comprehensive email validation regex pattern
    # Based on RFC 5322 specification with practical constraints
    _email_pattern = re.compile(r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$")

    def __init__(self, transport: HttpTransport) -> None:
        """Initialize email verifier service.

        Args:
            transport: HTTP transport instance for API communication
        """
        self._transport = transport

    def verify_email(self, email: str) -> EmailVerificationResult:
        """Verify if an email address is valid and deliverable.

        Args:
            email: Email address to verify

        Returns:
            EmailVerificationResult containing verification status and details

        Raises:
            HunterValidationError: If email format is invalid
            HunterAPIError: For API error responses
            HunterNetworkError: For network-related errors
        """
        self._validate_email(email)

        request_params: Dict[str, Any] = {
            "email": email.strip(),
        }

        response_data = self._transport.get("email-verifier", request_params)
        return self._parse_response(response_data)

    def _validate_email(self, email: str) -> None:
        """Validate email format comprehensively.

        Args:
            email: Email address to validate

        Raises:
            HunterValidationError: If email format is invalid
        """
        self._check_email_type_and_content(email)
        cleaned_email = email.strip()
        self._check_email_basic_format(cleaned_email)
        self._check_email_structure(cleaned_email)

    def _check_email_type_and_content(self, email: str) -> None:
        """Check email type and basic content validation."""
        if not email or not isinstance(email, str):
            raise HunterValidationError("Email must be a non-empty string")
        if not email.strip():
            raise HunterValidationError("Email cannot be empty or whitespace only")

    def _check_email_basic_format(self, email: str) -> None:
        """Check basic email format requirements."""
        if len(email) > MAX_EMAIL_LENGTH:
            raise HunterValidationError("Email address too long (max 320 characters)")

        format_issues = []
        if email.startswith(".") or email.endswith("."):
            format_issues.append("cannot start or end with dot")
        if ".." in email:
            format_issues.append("cannot contain consecutive dots")
        if email.count("@") != 1:
            format_issues.append("must contain exactly one @ symbol")

        if format_issues:
            issues_text = ", ".join(format_issues)
            raise HunterValidationError(f"Email {issues_text}: {email}")

    def _check_email_structure(self, email: str) -> None:
        """Check email structure and format compliance."""
        if "@" not in email:
            raise HunterValidationError(f"Email must contain @ symbol: {email}")

        local_part, domain_part = email.rsplit("@", 1)

        self._validate_local_part(local_part, email)
        self._validate_domain_part(domain_part, email)

        # Overall pattern validation
        if not self._email_pattern.match(email):
            raise HunterValidationError(f"Invalid email format: {email}")

    def _validate_local_part(self, local_part: str, full_email: str) -> None:
        """Validate the local part (before @) of the email address."""
        if not local_part:
            raise HunterValidationError(
                f"Email local part cannot be empty: {full_email}"
            )

        if len(local_part) > MAX_LOCAL_PART_LENGTH:
            raise HunterValidationError(
                f"Email local part too long (max 64 characters): {full_email}"
            )

        if local_part.startswith(".") or local_part.endswith("."):
            raise HunterValidationError(
                f"Email local part cannot start or end with dot: {full_email}"
            )

        if ".." in local_part:
            raise HunterValidationError(
                f"Email local part cannot contain consecutive dots: {full_email}"
            )

        # Check for invalid characters in local part
        invalid_chars = set(local_part) - set(
            "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789._%+-"
        )
        if invalid_chars:
            raise HunterValidationError(
                f"Email local part contains invalid characters: {full_email}"
            )

    def _validate_domain_part(self, domain_part: str, full_email: str) -> None:
        """Validate the domain part (after @) of the email address."""
        if not domain_part:
            raise HunterValidationError(
                f"Email domain part cannot be empty: {full_email}"
            )

        if len(domain_part) > MAX_DOMAIN_PART_LENGTH:
            raise HunterValidationError(
                f"Email domain part too long (max 253 characters): {full_email}"
            )

        if domain_part.startswith(".") or domain_part.endswith("."):
            raise HunterValidationError(
                f"Email domain part cannot start or end with dot: {full_email}"
            )

        if ".." in domain_part:
            raise HunterValidationError(
                f"Email domain part cannot contain consecutive dots: {full_email}"
            )

        if "." not in domain_part:
            raise HunterValidationError(
                f"Email domain part must contain at least one dot: {full_email}"
            )

        # Check for domains starting or ending with hyphen
        if domain_part.startswith(HYPHEN_CHAR) or domain_part.endswith(HYPHEN_CHAR):
            raise HunterValidationError(
                f"Email domain part cannot start or end with hyphen: {full_email}"
            )

        # Validate individual domain labels
        labels = domain_part.split(".")
        for label in labels:
            if label.startswith(HYPHEN_CHAR) or label.endswith(HYPHEN_CHAR):
                raise HunterValidationError(
                    f"Email domain labels cannot start or end with hyphen: {full_email}"
                )

        # Validate TLD
        tld = domain_part.split(".")[-1]
        if len(tld) < 2:
            raise HunterValidationError(f"Email domain TLD too short: {full_email}")

        # Check for invalid characters in domain part
        invalid_chars = set(domain_part) - set(
            "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789.-"
        )
        if invalid_chars:
            raise HunterValidationError(
                f"Email domain part contains invalid characters: {full_email}"
            )

    def _parse_response(self, response_data: Dict[str, Any]) -> EmailVerificationResult:
        """Parse API response into EmailVerificationResult object.

        Args:
            response_data: Raw API response data

        Returns:
            Parsed EmailVerificationResult object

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

        # Parse the email verification result
        try:
            return EmailVerificationResult(
                email=response_content.get("email", ""),
                result=response_content.get("result", "unknown"),
                score=response_content.get("score", 0),
                regexp=response_content.get("regexp", False),
                gibberish=response_content.get("gibberish", False),
                disposable=response_content.get("disposable", False),
                webmail=response_content.get("webmail", False),
                mx_records=response_content.get("mx_records", False),
                smtp_server=response_content.get("smtp_server", False),
                smtp_check=response_content.get("smtp_check", False),
                accept_all=response_content.get("accept_all", False),
                block=response_content.get("block", False),
            )
        except (ValueError, TypeError) as exc:
            raise HunterValidationError(
                f"Invalid email verification result data: {exc}"
            ) from exc
