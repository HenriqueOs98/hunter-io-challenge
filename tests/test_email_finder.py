"""Tests for email finder service."""

import pytest
import responses
from unittest.mock import Mock

from hunter_client.email_finder import EmailFinderService
from hunter_client.exceptions import HunterValidationError, HunterAPIError
from hunter_client.models import EmailFinderResult
from hunter_client.transport import HttpTransport


class TestEmailFinderService:
    """Test cases for EmailFinderService."""

    @pytest.fixture
    def transport(self, api_key: str) -> HttpTransport:
        """Create HTTP transport instance for testing."""
        return HttpTransport(api_key=api_key)

    @pytest.fixture
    def service(self, transport: HttpTransport) -> EmailFinderService:
        """Create email finder service instance for testing."""
        return EmailFinderService(transport)

    @pytest.fixture
    def mock_transport(self) -> Mock:
        """Create mock transport for isolated testing."""
        return Mock(spec=HttpTransport)

    @pytest.fixture
    def service_with_mock(self, mock_transport: Mock) -> EmailFinderService:
        """Create email finder service with mock transport."""
        return EmailFinderService(mock_transport)

    def test_init(self, transport: HttpTransport) -> None:
        """Test service initialization."""
        service = EmailFinderService(transport)
        assert service._transport is transport

    # Domain validation tests
    def test_validate_domain_valid_domains(self, service_with_mock: EmailFinderService) -> None:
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

    def test_validate_domain_invalid_domains(self, service_with_mock: EmailFinderService) -> None:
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

    def test_validate_domain_non_string(self, service_with_mock: EmailFinderService) -> None:
        """Test domain validation with non-string inputs."""
        invalid_inputs = [None, 123, [], {}, True]
        
        for invalid_input in invalid_inputs:
            with pytest.raises(HunterValidationError):
                service_with_mock._validate_domain(invalid_input)

    # Name validation tests
    def test_validate_name_valid_names(self, service_with_mock: EmailFinderService) -> None:
        """Test name validation with valid names."""
        valid_names = [
            'John',
            'Mary Jane',
            'O\'Connor',
            'Jean-Pierre',
            'Dr. Smith',
            'Anne-Marie',
            'José',
            'Van Der Berg',
        ]
        
        for name in valid_names:
            # Should not raise any exception
            service_with_mock._validate_name(name, "Test name")

    def test_validate_name_invalid_names(self, service_with_mock: EmailFinderService) -> None:
        """Test name validation with invalid names."""
        invalid_names = [
            '',
            '   ',
            'John123',  # Numbers
            'John@Doe',  # Special characters
            'John#Doe',
            'John$Doe',
            'John%Doe',
            'a' * 101,  # Too long
        ]
        
        for name in invalid_names:
            with pytest.raises(HunterValidationError):
                service_with_mock._validate_name(name, "Test name")

    def test_validate_name_non_string(self, service_with_mock: EmailFinderService) -> None:
        """Test name validation with non-string inputs."""
        invalid_inputs = [None, 123, [], {}, True]
        
        for invalid_input in invalid_inputs:
            with pytest.raises(HunterValidationError):
                service_with_mock._validate_name(invalid_input, "Test name")

    # Response parsing tests
    def test_parse_response_email_found(self, service_with_mock: EmailFinderService) -> None:
        """Test response parsing when email is found."""
        response_data = {
            'data': {
                'email': 'john.doe@example.com',
                'score': 95,
                'first_name': 'John',
                'last_name': 'Doe',
                'position': 'CEO',
                'twitter': '@johndoe',
                'linkedin_url': 'https://linkedin.com/in/johndoe',
            }
        }
        
        result = service_with_mock._parse_response(response_data)
        
        assert isinstance(result, EmailFinderResult)
        assert result.email == 'john.doe@example.com'
        assert result.score == 95
        assert result.first_name == 'John'
        assert result.last_name == 'Doe'
        assert result.position == 'CEO'
        assert result.twitter == '@johndoe'
        assert result.linkedin_url == 'https://linkedin.com/in/johndoe'

    def test_parse_response_email_found_minimal(self, service_with_mock: EmailFinderService) -> None:
        """Test response parsing with minimal data when email is found."""
        response_data = {
            'data': {
                'email': 'jane.smith@example.com',
                'score': 80,
                'first_name': 'Jane',
                'last_name': 'Smith',
            }
        }
        
        result = service_with_mock._parse_response(response_data)
        
        assert isinstance(result, EmailFinderResult)
        assert result.email == 'jane.smith@example.com'
        assert result.score == 80
        assert result.first_name == 'Jane'
        assert result.last_name == 'Smith'
        assert result.position is None
        assert result.twitter is None
        assert result.linkedin_url is None

    def test_parse_response_no_email_found(self, service_with_mock: EmailFinderService) -> None:
        """Test response parsing when no email is found."""
        response_data = {
            'data': {
                'email': None,
                'score': 0,
                'first_name': 'John',
                'last_name': 'Doe',
            }
        }
        
        result = service_with_mock._parse_response(response_data)
        assert result is None

    def test_parse_response_empty_email(self, service_with_mock: EmailFinderService) -> None:
        """Test response parsing when email is empty string."""
        response_data = {
            'data': {
                'email': '',
                'score': 0,
                'first_name': 'John',
                'last_name': 'Doe',
            }
        }
        
        result = service_with_mock._parse_response(response_data)
        assert result is None

    def test_parse_response_invalid_format(self, service_with_mock: EmailFinderService) -> None:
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

    def test_parse_response_invalid_email_data(self, service_with_mock: EmailFinderService) -> None:
        """Test response parsing with invalid email data."""
        # Invalid email format should raise validation error
        response_data = {
            'data': {
                'email': 'invalid-email',
                'score': 95,
                'first_name': 'John',
                'last_name': 'Doe',
            }
        }
        
        with pytest.raises(HunterValidationError):
            service_with_mock._parse_response(response_data)

    # Integration tests with mock transport
    def test_find_email_success(self, service_with_mock: EmailFinderService, mock_transport: Mock) -> None:
        """Test successful email finding."""
        # Setup mock response
        mock_response = {
            'data': {
                'email': 'john.doe@example.com',
                'score': 95,
                'first_name': 'John',
                'last_name': 'Doe',
                'position': 'CEO',
            }
        }
        mock_transport.get.return_value = mock_response
        
        # Perform email finding
        result = service_with_mock.find_email('example.com', 'John', 'Doe')
        
        # Verify transport was called correctly
        mock_transport.get.assert_called_once_with(
            'email-finder', 
            {
                'domain': 'example.com',
                'first_name': 'John',
                'last_name': 'Doe',
            }
        )
        
        # Verify result
        assert isinstance(result, EmailFinderResult)
        assert result.email == 'john.doe@example.com'
        assert result.first_name == 'John'
        assert result.last_name == 'Doe'

    def test_find_email_not_found(self, service_with_mock: EmailFinderService, mock_transport: Mock) -> None:
        """Test email finding when no email is found."""
        # Setup mock response with no email
        mock_response = {
            'data': {
                'email': None,
                'score': 0,
                'first_name': 'John',
                'last_name': 'Doe',
            }
        }
        mock_transport.get.return_value = mock_response
        
        # Perform email finding
        result = service_with_mock.find_email('example.com', 'John', 'Doe')
        
        # Verify result is None
        assert result is None

    def test_find_email_with_whitespace(self, service_with_mock: EmailFinderService, mock_transport: Mock) -> None:
        """Test email finding with whitespace in names."""
        # Setup mock response
        mock_response = {
            'data': {
                'email': 'john.doe@example.com',
                'score': 90,
                'first_name': 'John',
                'last_name': 'Doe',
            }
        }
        mock_transport.get.return_value = mock_response
        
        # Perform email finding with whitespace
        result = service_with_mock.find_email('example.com', '  John  ', '  Doe  ')
        
        # Verify transport was called with trimmed names
        mock_transport.get.assert_called_once_with(
            'email-finder', 
            {
                'domain': 'example.com',
                'first_name': 'John',
                'last_name': 'Doe',
            }
        )
        
        # Verify result
        assert isinstance(result, EmailFinderResult)

    def test_find_email_invalid_domain(self, service_with_mock: EmailFinderService) -> None:
        """Test email finding with invalid domain."""
        with pytest.raises(HunterValidationError):
            service_with_mock.find_email('invalid..domain', 'John', 'Doe')

    def test_find_email_invalid_first_name(self, service_with_mock: EmailFinderService) -> None:
        """Test email finding with invalid first name."""
        with pytest.raises(HunterValidationError):
            service_with_mock.find_email('example.com', '', 'Doe')

    def test_find_email_invalid_last_name(self, service_with_mock: EmailFinderService) -> None:
        """Test email finding with invalid last name."""
        with pytest.raises(HunterValidationError):
            service_with_mock.find_email('example.com', 'John', '')

    def test_find_email_transport_error_propagation(
        self, 
        service_with_mock: EmailFinderService, 
        mock_transport: Mock
    ) -> None:
        """Test that transport errors are properly propagated."""
        # Setup mock to raise an exception
        mock_transport.get.side_effect = HunterAPIError("API Error", 400)
        
        # Verify exception is propagated
        with pytest.raises(HunterAPIError):
            service_with_mock.find_email('example.com', 'John', 'Doe')


# Integration tests with real HTTP transport (mocked responses)
class TestEmailFinderIntegration:
    """Integration tests for email finder with HTTP transport."""

    @pytest.fixture
    def service(self, api_key: str) -> EmailFinderService:
        """Create email finder service with real transport."""
        transport = HttpTransport(api_key=api_key)
        return EmailFinderService(transport)

    @responses.activate
    def test_find_email_integration_success(self, service: EmailFinderService) -> None:
        """Test successful email finding integration."""
        # Mock API response
        responses.add(
            responses.GET,
            'https://api.hunter.io/v2/email-finder',
            json={
                'data': {
                    'email': 'john.doe@example.com',
                    'score': 95,
                    'first_name': 'John',
                    'last_name': 'Doe',
                    'position': 'CEO',
                    'twitter': '@johndoe',
                    'linkedin_url': 'https://linkedin.com/in/johndoe',
                }
            },
            status=200
        )
        
        # Perform email finding
        result = service.find_email('example.com', 'John', 'Doe')
        
        # Verify result
        assert isinstance(result, EmailFinderResult)
        assert result.email == 'john.doe@example.com'
        assert result.score == 95
        assert result.first_name == 'John'
        assert result.last_name == 'Doe'
        assert result.position == 'CEO'
        assert result.twitter == '@johndoe'
        assert result.linkedin_url == 'https://linkedin.com/in/johndoe'

    @responses.activate
    def test_find_email_integration_not_found(self, service: EmailFinderService) -> None:
        """Test email finding integration when no email is found."""
        # Mock API response with no email
        responses.add(
            responses.GET,
            'https://api.hunter.io/v2/email-finder',
            json={
                'data': {
                    'email': None,
                    'score': 0,
                    'first_name': 'John',
                    'last_name': 'Doe',
                }
            },
            status=200
        )
        
        # Perform email finding
        result = service.find_email('example.com', 'John', 'Doe')
        
        # Verify result is None
        assert result is None

    @responses.activate
    def test_find_email_integration_request_parameters(self, service: EmailFinderService) -> None:
        """Test that request parameters are correctly sent."""
        # Mock API response
        responses.add(
            responses.GET,
            'https://api.hunter.io/v2/email-finder',
            json={
                'data': {
                    'email': 'jane.smith@company.com',
                    'score': 85,
                    'first_name': 'Jane',
                    'last_name': 'Smith',
                }
            },
            status=200
        )
        
        # Perform email finding
        result = service.find_email('company.com', 'Jane', 'Smith')
        
        # Verify request was made with correct parameters
        assert len(responses.calls) == 1
        request = responses.calls[0].request
        assert 'domain=company.com' in request.url
        assert 'first_name=Jane' in request.url
        assert 'last_name=Smith' in request.url
        
        # Verify result
        assert isinstance(result, EmailFinderResult)
        assert result.email == 'jane.smith@company.com'

    @responses.activate
    def test_find_email_integration_api_error(self, service: EmailFinderService) -> None:
        """Test email finding integration with API error."""
        # Mock API error response
        responses.add(
            responses.GET,
            'https://api.hunter.io/v2/email-finder',
            json={
                'errors': [
                    {
                        'id': 400,
                        'details': 'Invalid domain format'
                    }
                ]
            },
            status=400
        )
        
        # Verify API error is raised
        with pytest.raises((HunterAPIError, HunterValidationError)) as exc_info:
            service.find_email('example.com', 'John', 'Doe')
        
        assert 'Invalid domain format' in str(exc_info.value)