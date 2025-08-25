"""Tests for domain search service."""

import pytest
import responses
from unittest.mock import Mock

from hunter_client.domain_search import DomainSearchService
from hunter_client.exceptions import HunterValidationError, HunterAPIError
from hunter_client.models import DomainSearchResult, EmailAddress, Source
from hunter_client.transport import HttpTransport


class TestDomainSearchService:
    """Test cases for DomainSearchService."""

    @pytest.fixture
    def transport(self, api_key: str) -> HttpTransport:
        """Create HTTP transport instance for testing."""
        return HttpTransport(api_key=api_key)

    @pytest.fixture
    def service(self, transport: HttpTransport) -> DomainSearchService:
        """Create domain search service instance for testing."""
        return DomainSearchService(transport)

    @pytest.fixture
    def mock_transport(self) -> Mock:
        """Create mock transport for isolated testing."""
        return Mock(spec=HttpTransport)

    @pytest.fixture
    def service_with_mock(self, mock_transport: Mock) -> DomainSearchService:
        """Create domain search service with mock transport."""
        return DomainSearchService(mock_transport)

    def test_init(self, transport: HttpTransport) -> None:
        """Test service initialization."""
        service = DomainSearchService(transport)
        assert service._transport is transport

    # Domain validation tests
    def test_validate_domain_valid_domains(self, service_with_mock: DomainSearchService) -> None:
        """Test domain validation with valid domain names."""
        valid_domains = [
            'example.com',
            'subdomain.example.com',
            'test-domain.co.uk',
            'a.b.c.d.example.org',
            'x.com',
            '123.com',
            'test123.example-site.com',
        ]
        
        for domain in valid_domains:
            # Should not raise any exception
            service_with_mock._validate_domain(domain)

    def test_validate_domain_invalid_domains(self, service_with_mock: DomainSearchService) -> None:
        """Test domain validation with invalid domain names."""
        invalid_domains = [
            '',
            '   ',
            '.example.com',
            'example.com.',
            'example..com',
            'example.com..test',
            '-example.com',
            'example-.com',
            'example.com-',
            'a' * 254,  # Too long
            'example',  # No TLD
            'example.',
            '.example',
            'ex ample.com',  # Space
            'example.c',  # TLD too short
        ]
        
        for domain in invalid_domains:
            with pytest.raises(HunterValidationError):
                service_with_mock._validate_domain(domain)

    def test_validate_domain_non_string(self, service_with_mock: DomainSearchService) -> None:
        """Test domain validation with non-string inputs."""
        invalid_inputs = [None, 123, [], {}, True]
        
        for invalid_input in invalid_inputs:
            with pytest.raises(HunterValidationError):
                service_with_mock._validate_domain(invalid_input)

    # Limit validation tests
    def test_validate_limit_valid_limits(self, service_with_mock: DomainSearchService) -> None:
        """Test limit validation with valid values."""
        valid_limits = [1, 10, 50, 100]
        
        for limit in valid_limits:
            # Should not raise any exception
            service_with_mock._validate_limit(limit)

    def test_validate_limit_invalid_limits(self, service_with_mock: DomainSearchService) -> None:
        """Test limit validation with invalid values."""
        invalid_limits = [0, -1, 101, 1000]
        
        for limit in invalid_limits:
            with pytest.raises(HunterValidationError):
                service_with_mock._validate_limit(limit)

    def test_validate_limit_non_integer(self, service_with_mock: DomainSearchService) -> None:
        """Test limit validation with non-integer inputs."""
        invalid_inputs = ['10', 10.5, None, [], {}]
        
        for invalid_input in invalid_inputs:
            with pytest.raises(HunterValidationError):
                service_with_mock._validate_limit(invalid_input)

    # Response parsing tests
    def test_parse_response_valid_data(self, service_with_mock: DomainSearchService) -> None:
        """Test response parsing with valid API response data."""
        response_data = {
            'data': {
                'domain': 'example.com',
                'disposable': False,
                'webmail': False,
                'accept_all': True,
                'pattern': '{first}.{last}',
                'organization': 'Example Corp',
                'emails': [
                    {
                        'value': 'john.doe@example.com',
                        'type': 'personal',
                        'confidence': 95,
                        'first_name': 'John',
                        'last_name': 'Doe',
                        'position': 'CEO',
                        'sources': [
                            {
                                'domain': 'linkedin.com',
                                'uri': 'https://linkedin.com/in/johndoe',
                                'extracted_on': '2023-01-01',
                                'last_seen_on': '2023-01-15',
                                'still_on_page': True,
                            }
                        ]
                    }
                ]
            }
        }
        
        result = service_with_mock._parse_response(response_data)
        
        assert isinstance(result, DomainSearchResult)
        assert result.domain == 'example.com'
        assert result.disposable is False
        assert result.webmail is False
        assert result.accept_all is True
        assert result.pattern == '{first}.{last}'
        assert result.organization == 'Example Corp'
        assert len(result.emails) == 1
        
        email = result.emails[0]
        assert email.value == 'john.doe@example.com'
        assert email.type == 'personal'
        assert email.confidence == 95
        assert email.first_name == 'John'
        assert email.last_name == 'Doe'
        assert email.position == 'CEO'
        assert len(email.sources) == 1
        
        source = email.sources[0]
        assert source.domain == 'linkedin.com'
        assert source.uri == 'https://linkedin.com/in/johndoe'
        assert source.extracted_on == '2023-01-01'
        assert source.last_seen_on == '2023-01-15'
        assert source.still_on_page is True

    def test_parse_response_minimal_data(self, service_with_mock: DomainSearchService) -> None:
        """Test response parsing with minimal API response data."""
        response_data = {
            'data': {
                'domain': 'example.com',
                'disposable': False,
                'webmail': False,
                'accept_all': False,
                'emails': []
            }
        }
        
        result = service_with_mock._parse_response(response_data)
        
        assert isinstance(result, DomainSearchResult)
        assert result.domain == 'example.com'
        assert result.disposable is False
        assert result.webmail is False
        assert result.accept_all is False
        assert result.pattern is None
        assert result.organization is None
        assert len(result.emails) == 0

    def test_parse_response_invalid_format(self, service_with_mock: DomainSearchService) -> None:
        """Test response parsing with invalid response format."""
        invalid_responses = [
            None,
            'invalid',
            123,
            [],
            {'invalid': 'format'},
            {'data': 'not_dict'},
            {'data': None},
        ]
        
        for invalid_response in invalid_responses:
            with pytest.raises(HunterValidationError):
                service_with_mock._parse_response(invalid_response)

    def test_parse_emails_invalid_data(self, service_with_mock: DomainSearchService) -> None:
        """Test email parsing with invalid email data."""
        # Should handle invalid email data gracefully
        invalid_emails_data = [
            None,
            'invalid',
            [None, 'invalid', {}, {'value': ''}],  # Mixed invalid data
        ]
        
        for invalid_data in invalid_emails_data:
            emails = service_with_mock._parse_emails(invalid_data)
            assert isinstance(emails, list)
            assert len(emails) == 0

    def test_parse_sources_invalid_data(self, service_with_mock: DomainSearchService) -> None:
        """Test source parsing with invalid source data."""
        # Should handle invalid source data gracefully
        invalid_sources_data = [
            None,
            'invalid',
            [None, 'invalid', {}, {'domain': ''}],  # Mixed invalid data
        ]
        
        for invalid_data in invalid_sources_data:
            sources = service_with_mock._parse_sources(invalid_data)
            assert isinstance(sources, list)
            assert len(sources) == 0

    # Integration tests with mock transport
    def test_search_success(self, service_with_mock: DomainSearchService, mock_transport: Mock) -> None:
        """Test successful domain search."""
        # Setup mock response
        mock_response = {
            'data': {
                'domain': 'example.com',
                'disposable': False,
                'webmail': False,
                'accept_all': True,
                'pattern': '{first}.{last}',
                'organization': 'Example Corp',
                'emails': []
            }
        }
        mock_transport.get.return_value = mock_response
        
        # Perform search
        result = service_with_mock.search('example.com')
        
        # Verify transport was called correctly
        mock_transport.get.assert_called_once_with('domain-search', {'domain': 'example.com'})
        
        # Verify result
        assert isinstance(result, DomainSearchResult)
        assert result.domain == 'example.com'

    def test_search_with_limit(self, service_with_mock: DomainSearchService, mock_transport: Mock) -> None:
        """Test domain search with limit parameter."""
        # Setup mock response
        mock_response = {
            'data': {
                'domain': 'example.com',
                'disposable': False,
                'webmail': False,
                'accept_all': False,
                'emails': []
            }
        }
        mock_transport.get.return_value = mock_response
        
        # Perform search with limit
        result = service_with_mock.search('example.com', limit=10)
        
        # Verify transport was called with limit
        mock_transport.get.assert_called_once_with(
            'domain-search', 
            {'domain': 'example.com', 'limit': 10}
        )
        
        # Verify result
        assert isinstance(result, DomainSearchResult)

    def test_search_invalid_domain(self, service_with_mock: DomainSearchService) -> None:
        """Test domain search with invalid domain."""
        with pytest.raises(HunterValidationError):
            service_with_mock.search('invalid..domain')

    def test_search_invalid_limit(self, service_with_mock: DomainSearchService) -> None:
        """Test domain search with invalid limit."""
        with pytest.raises(HunterValidationError):
            service_with_mock.search('example.com', limit=0)

    def test_search_transport_error_propagation(
        self, 
        service_with_mock: DomainSearchService, 
        mock_transport: Mock
    ) -> None:
        """Test that transport errors are properly propagated."""
        # Setup mock to raise an exception
        mock_transport.get.side_effect = HunterAPIError("API Error", 400)
        
        # Verify exception is propagated
        with pytest.raises(HunterAPIError):
            service_with_mock.search('example.com')


# Integration tests with real HTTP transport (mocked responses)
class TestDomainSearchIntegration:
    """Integration tests for domain search with HTTP transport."""

    @pytest.fixture
    def service(self, api_key: str) -> DomainSearchService:
        """Create domain search service with real transport."""
        transport = HttpTransport(api_key=api_key)
        return DomainSearchService(transport)

    @responses.activate
    def test_search_integration_success(self, service: DomainSearchService) -> None:
        """Test successful domain search integration."""
        # Mock API response
        responses.add(
            responses.GET,
            'https://api.hunter.io/v2/domain-search',
            json={
                'data': {
                    'domain': 'example.com',
                    'disposable': False,
                    'webmail': False,
                    'accept_all': True,
                    'pattern': '{first}.{last}',
                    'organization': 'Example Corp',
                    'emails': [
                        {
                            'value': 'test@example.com',
                            'type': 'personal',
                            'confidence': 90,
                            'sources': []
                        }
                    ]
                }
            },
            status=200
        )
        
        # Perform search
        result = service.search('example.com')
        
        # Verify result
        assert isinstance(result, DomainSearchResult)
        assert result.domain == 'example.com'
        assert result.organization == 'Example Corp'
        assert len(result.emails) == 1
        assert result.emails[0].value == 'test@example.com'

    @responses.activate
    def test_search_integration_with_limit(self, service: DomainSearchService) -> None:
        """Test domain search integration with limit parameter."""
        # Mock API response
        responses.add(
            responses.GET,
            'https://api.hunter.io/v2/domain-search',
            json={
                'data': {
                    'domain': 'example.com',
                    'disposable': False,
                    'webmail': False,
                    'accept_all': False,
                    'emails': []
                }
            },
            status=200
        )
        
        # Perform search with limit
        result = service.search('example.com', limit=5)
        
        # Verify request was made with correct parameters
        assert len(responses.calls) == 1
        request = responses.calls[0].request
        assert 'domain=example.com' in request.url
        assert 'limit=5' in request.url
        
        # Verify result
        assert isinstance(result, DomainSearchResult)

    @responses.activate
    def test_search_integration_api_error(self, service: DomainSearchService) -> None:
        """Test domain search integration with API error."""
        # Mock API error response
        responses.add(
            responses.GET,
            'https://api.hunter.io/v2/domain-search',
            json={
                'errors': [
                    {
                        'id': 400,
                        'details': 'API quota exceeded'
                    }
                ]
            },
            status=400
        )
        
        # Verify API error is raised (could be HunterAPIError or HunterValidationError)
        with pytest.raises((HunterAPIError, HunterValidationError)) as exc_info:
            service.search('example.com')
        
        assert 'API quota exceeded' in str(exc_info.value)