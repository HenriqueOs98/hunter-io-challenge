"""Hunter.io Python client library.

A type-safe Python client for the Hunter.io API service providing
email discovery and verification functionality.
"""

from .client import HunterClient
from .domain_search import DomainSearchService
from .email_finder import EmailFinderService
from .email_verifier import EmailVerifierService
from .exceptions import (
    HunterAPIError,
    HunterAuthenticationError,
    HunterError,
    HunterNetworkError,
    HunterRateLimitError,
    HunterValidationError,
)
from .models import (
    DomainSearchResult,
    EmailAddress,
    EmailFinderResult,
    EmailVerificationResult,
    Source,
)
from .transport import HttpTransport
