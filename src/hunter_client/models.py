"""Data models for Hunter.io API responses."""

import re
from dataclasses import dataclass
from typing import List, Optional


@dataclass(frozen=True)
class Source:
    """Represents a source where an email was found.

    This immutable dataclass contains information about where and when
    an email address was discovered by Hunter.io's crawling system.

    Attributes:
        domain: Domain where the email was found
        uri: Specific URI/URL where the email was found
        extracted_on: Date when the email was first extracted
        last_seen_on: Date when the email was last seen at this source
        still_on_page: Whether the email is still present on the page
    """

    domain: str
    uri: str
    extracted_on: str
    last_seen_on: str
    still_on_page: bool


@dataclass(frozen=True)
class EmailAddress:
    """Represents an email address found during domain search.

    This immutable dataclass contains detailed information about an email
    address discovered through Hunter.io's domain search functionality.
    It includes confidence scoring and source attribution.

    Attributes:
        value: The actual email address
        type: Type of email (personal, generic, etc.)
        confidence: Confidence score from 0-100 for email validity
        sources: List of sources where this email was found
        first_name: First name associated with the email (optional)
        last_name: Last name associated with the email (optional)
        position: Job position/title associated with the email (optional)
    """

    value: str  # noqa: WPS110
    type: str
    confidence: int
    sources: List[Source]
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    position: Optional[str] = None

    def __post_init__(self) -> None:
        """Validate email address fields after initialization."""
        if not self.value or not isinstance(self.value, str):
            raise ValueError("Email value must be a non-empty string")

        # Basic email validation
        email_pattern = r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$"
        if not re.match(email_pattern, self.value):
            raise ValueError(f"Invalid email format: {self.value}")

        if not isinstance(self.confidence, int) or not (0 <= self.confidence <= 100):
            raise ValueError("Confidence must be an integer between 0 and 100")

        if not isinstance(self.sources, list):
            raise ValueError("Sources must be a list")


@dataclass(frozen=True)
class DomainSearchResult:
    """Result from domain search API endpoint.

    This immutable dataclass contains the complete response from Hunter.io's
    domain search API, including domain metadata and discovered email addresses.

    Attributes:
        domain: The searched domain name
        disposable: Whether the domain is a disposable email service
        webmail: Whether the domain is a webmail service (Gmail, Yahoo, etc.)
        accept_all: Whether the domain accepts emails to any address
        pattern: Email pattern used by the domain (e.g., {first}.{last}@domain.com)
        organization: Organization name associated with the domain (optional)
        emails: List of discovered email addresses
    """

    domain: str
    disposable: bool
    webmail: bool
    accept_all: bool
    pattern: Optional[str]
    organization: Optional[str]
    emails: List[EmailAddress]


@dataclass(frozen=True)
class EmailFinderResult:
    """Result from email finder API endpoint.

    This immutable dataclass contains the response from Hunter.io's email
    finder API when an email address is successfully found for a person.

    Attributes:
        email: The found email address
        score: Confidence score from 0-100 for email accuracy
        first_name: First name of the person
        last_name: Last name of the person
        position: Job position/title of the person (optional)
        twitter: Twitter handle associated with the person (optional)
        linkedin_url: LinkedIn profile URL for the person (optional)
    """

    email: str
    score: int
    first_name: str
    last_name: str
    position: Optional[str] = None
    twitter: Optional[str] = None
    linkedin_url: Optional[str] = None

    def __post_init__(self) -> None:
        """Validate email finder result fields after initialization."""
        if not self.email or not isinstance(self.email, str):
            raise ValueError("Email must be a non-empty string")

        # Basic email validation
        email_pattern = r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$"
        if not re.match(email_pattern, self.email):
            raise ValueError(f"Invalid email format: {self.email}")

        if not isinstance(self.score, int) or not (0 <= self.score <= 100):
            raise ValueError("Score must be an integer between 0 and 100")

        if not self.first_name or not isinstance(self.first_name, str):
            raise ValueError("First name must be a non-empty string")

        if not self.last_name or not isinstance(self.last_name, str):
            raise ValueError("Last name must be a non-empty string")


@dataclass(frozen=True)
class EmailVerificationResult:
    """Result from email verification API endpoint.

    This immutable dataclass contains the comprehensive verification results
    from Hunter.io's email verification API, including deliverability status
    and detailed technical checks.

    Attributes:
        email: The verified email address
        result: Verification status (deliverable, undeliverable, risky, unknown)
        score: Deliverability score from 0-100
        regexp: Whether the email passes regex format validation
        gibberish: Whether the email appears to be gibberish
        disposable: Whether the email is from a disposable email service
        webmail: Whether the email is from a webmail provider
        mx_records: Whether MX records exist for the domain
        smtp_server: Whether SMTP server is reachable
        smtp_check: Whether SMTP server accepts the email
        accept_all: Whether the domain accepts all email addresses
        block: Whether the email should be blocked/avoided
    """

    email: str
    result: str  # "deliverable", "undeliverable", "risky", "unknown"
    score: int
    regexp: bool
    gibberish: bool
    disposable: bool
    webmail: bool
    mx_records: bool
    smtp_server: bool
    smtp_check: bool
    accept_all: bool
    block: bool

    def __post_init__(self) -> None:
        """Validate email verification result fields after initialization."""
        if not self.email or not isinstance(self.email, str):
            raise ValueError("Email must be a non-empty string")

        # Basic email validation
        email_pattern = r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$"
        if not re.match(email_pattern, self.email):
            raise ValueError(f"Invalid email format: {self.email}")

        valid_results = {"deliverable", "undeliverable", "risky", "unknown"}
        if self.result not in valid_results:
            raise ValueError(
                f"Result must be one of {valid_results}, got: {self.result}"
            )

        if not isinstance(self.score, int) or not (0 <= self.score <= 100):
            raise ValueError("Score must be an integer between 0 and 100")
