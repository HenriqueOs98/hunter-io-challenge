# Hunter.io Python Client

A type-safe Python client library for the Hunter.io API service providing email discovery and verification functionality.

## Features

- **Domain Search**: Find email addresses associated with a domain
- **Email Finder**: Locate specific email addresses for individuals
- **Email Verification**: Verify email address validity and deliverability
- **Type Safety**: Complete type annotations with mypy support
- **Code Quality**: Compliant with wemake-python-styleguide

## Installation

```bash
pip install hunter-client
```

## Quick Start

```python
from hunter_client import HunterClient

# Initialize the client
client = HunterClient(api_key="your-api-key")

# Search for emails in a domain
result = client.domain_search("example.com")
print(f"Found {len(result.emails)} emails")

# Find a specific email
email = client.email_finder("example.com", "John", "Doe")
if email:
    print(f"Found: {email.email}")

# Verify an email
verification = client.email_verifier("john@example.com")
print(f"Status: {verification.result}")
```

## Requirements

- Python 3.8+
- requests >= 2.25.0

## Development

```bash
# Install development dependencies
pip install -e ".[dev]"

# Run tests
pytest

# Type checking
mypy src/hunter_client

# Linting
flake8 src/hunter_client
```

## License

MIT License - see LICENSE file for details.