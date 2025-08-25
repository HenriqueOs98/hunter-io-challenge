"""HTTP transport layer for Hunter.io API communication."""

from typing import Any, Dict, Optional
from urllib.parse import urljoin

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from .exceptions import (
    HunterNetworkError,
    _create_network_error,
    map_http_error_to_exception,
)

# HTTP status codes
HTTP_OK = 200
HTTP_TOO_MANY_REQUESTS = 429

# Email validation constants
MAX_LOCAL_PART_LENGTH = 64
MAX_DOMAIN_PART_LENGTH = 253


class HttpTransport:
    """HTTP transport layer for Hunter.io API communication.

    This class handles all HTTP communication with the Hunter.io API including
    authentication, request/response handling, error mapping, and retry logic.
    It provides a clean abstraction over the requests library with Hunter.io
    specific error handling.

    The transport layer automatically adds API key authentication to all requests
    and maps HTTP status codes to appropriate Hunter exception types. It also
    implements retry logic for transient failures and provides detailed error
    messages for debugging.

    Attributes:
        _api_key: Hunter.io API key for authentication
        _base_url: Base URL for Hunter.io API endpoints
        _timeout: Request timeout in seconds
        _session: Configured requests session with retry strategy
    """

    def __init__(
        self,
        api_key: str,
        base_url: str = "https://api.hunter.io/v2/",
        timeout: int = 30,
        max_retries: int = 3,
    ) -> None:
        """Initialize HTTP transport with authentication and configuration.

        Args:
            api_key: Hunter.io API key for authentication
            base_url: Base URL for Hunter.io API
            timeout: Request timeout in seconds
            max_retries: Maximum number of retry attempts for failed requests
        """
        if not api_key or not isinstance(api_key, str):
            raise ValueError("API key must be a non-empty string")

        if not base_url or not isinstance(base_url, str):
            raise ValueError("Base URL must be a non-empty string")

        if not isinstance(timeout, int) or timeout <= 0:
            raise ValueError("Timeout must be a positive integer")

        if not isinstance(max_retries, int) or max_retries < 0:
            raise ValueError("Max retries must be a non-negative integer")

        self._api_key = api_key
        self._base_url = f"{base_url.rstrip('/')}/"
        self._timeout = timeout
        self._session = self._create_session(max_retries)

    def _create_session(self, max_retries: int) -> requests.Session:
        """Create and configure requests session with retry strategy.

        Args:
            max_retries: Maximum number of retry attempts

        Returns:
            Configured requests session
        """
        session = requests.Session()

        # Configure retry strategy
        if max_retries > 0:
            # Only retry on specific status codes if max_retries > 0
            retry_strategy = Retry(
                total=max_retries,
                status_forcelist=[429, 500, 502, 503, 504],
                allowed_methods=["HEAD", "GET", "OPTIONS"],
                backoff_factor=1,
            )
        else:
            # Completely disable retries when max_retries is 0
            retry_strategy = Retry(
                total=0,
                status_forcelist=[],
                allowed_methods=[],
                backoff_factor=0,
            )

        adapter = HTTPAdapter(max_retries=retry_strategy)
        session.mount("http://", adapter)
        session.mount("https://", adapter)

        # Set default headers
        session.headers.update(
            {
                "User-Agent": "hunter-client-python/0.1.0",
                "Accept": "application/json",
                "Content-Type": "application/json",
            }
        )

        return session

    def get(
        self, endpoint: str, request_params: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Make GET request to Hunter.io API endpoint.

        Args:
            endpoint: API endpoint path (without base URL)
            request_params: Optional query parameters

        Returns:
            Parsed JSON response data

        Raises:
            HunterNetworkError: For network-related errors
            HunterAPIError: For API error responses
            HunterAuthenticationError: For authentication failures
            HunterRateLimitError: For rate limit exceeded
        """
        if not endpoint or not isinstance(endpoint, str):
            raise ValueError("Endpoint must be a non-empty string")

        # Prepare request parameters
        request_parameters = request_params.copy() if request_params else {}
        request_parameters["api_key"] = self._api_key

        # Build full URL
        url = urljoin(self._base_url, endpoint.lstrip("/"))

        try:
            response = self._session.get(
                url,
                params=request_parameters,
                timeout=self._timeout,
            )

            return self._handle_response(response)

        except requests.exceptions.Timeout as exc:
            raise _create_network_error(exc) from exc
        except requests.exceptions.ConnectionError as exc:
            raise _create_network_error(exc) from exc
        except requests.exceptions.RequestException as exc:
            raise _create_network_error(exc) from exc

    def _handle_response(self, response: requests.Response) -> Dict[str, Any]:
        """Handle HTTP response and extract data or raise appropriate exceptions.

        Args:
            response: HTTP response object

        Returns:
            Parsed JSON response data

        Raises:
            HunterAPIError: For API error responses
            HunterAuthenticationError: For authentication failures
            HunterRateLimitError: For rate limit exceeded
        """
        # Handle successful responses
        if response.status_code == HTTP_OK:
            return self._parse_success_response(response)

        # Handle error responses
        error_message, error_id = self._extract_error_details(response)
        error_message = self._enhance_rate_limit_message(response, error_message)

        # Map to appropriate exception
        exception = map_http_error_to_exception(
            response.status_code,
            error_message,
            error_id,
        )

        raise exception

    def _parse_success_response(self, response: requests.Response) -> Dict[str, Any]:
        """Parse successful response JSON."""
        try:
            json_data = response.json()
            if not isinstance(json_data, dict):
                raise HunterNetworkError("Expected JSON object response")
            return json_data
        except ValueError as exc:
            raise HunterNetworkError(f"Invalid JSON response: {exc}") from exc

    def _extract_error_details(self, response: requests.Response) -> tuple[str, Optional[int]]:
        """Extract error message and ID from response."""
        error_message = "Unknown error"
        error_id = None

        try:
            error_data = response.json()
            if isinstance(error_data, dict):
                error_message, error_id = self._parse_error_data(error_data, error_message)
        except ValueError:
            # If response is not valid JSON, use status text
            error_message = response.reason or f"HTTP {response.status_code}"

        return error_message, error_id

    def _parse_error_data(self, error_data: Dict[str, Any], default_message: str) -> tuple[str, Optional[int]]:
        """Parse error data from API response."""
        error_message = default_message
        error_id = None

        if "errors" in error_data and error_data["errors"]:
            first_error = error_data["errors"][0]
            if isinstance(first_error, dict):
                error_message = first_error.get("details", error_message)
                error_id = first_error.get("id", None)
        elif "message" in error_data:
            error_message = error_data["message"]

        return error_message, error_id

    def _enhance_rate_limit_message(self, response: requests.Response, error_message: str) -> str:
        """Enhance error message for rate limit responses."""
        if response.status_code == HTTP_TOO_MANY_REQUESTS:
            retry_after = response.headers.get("Retry-After")
            if retry_after:
                return f"{error_message}. Retry after {retry_after} seconds."
            else:
                return f"{error_message}. Please wait before making more requests."
        return error_message

    def close(self) -> None:
        """Close the HTTP session and clean up resources."""
        if hasattr(self, "_session"):
            self._session.close()

    def __enter__(self) -> "HttpTransport":
        """Context manager entry."""
        return self

    def __exit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        """Context manager exit with cleanup."""
        self.close()
