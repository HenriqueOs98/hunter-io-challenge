"""Tests for email verification service."""

import pytest
import responses
from unittest.mock import Mock

from hunter_client.email_verifier import EmailVerifierService
from hunter_client.exceptions import HunterValidationError, HunterAPIError
from hunter_client.models import EmailVerificationResult
from hunter_client.transport import HttpTransport


class TestEmailVerifierService:
    """Test cases for EmailVerifierService."""

    @pytest.fixture
    def transport(self, api_key: str) -> HttpTransport:
        """Create HTTP transport instance for testing."""
        return HttpTransport(api_key=api_key)

    @pytest.fixture
    def service(self, transport: HttpTransport) -> EmailVerifierService:
        """Create email verifier service instance for testing."""
        return EmailVerifierService(transport)

    @pytest.fixture
    def mock_transport(self) -> Mock:
        """Create mock transport for isolated testing."""
        return Mock(spec=HttpTransport)

    @pytest.fixture
    def service_with_mock(self, mock_transport: Mock) -> EmailVerifierService:
        """Create email verifier service with mock transport."""
        return EmailVerifierService(mock_transport)

    def test_init(self, transport: HttpTransport) -> None:
        """Test service initialization."""
        service = EmailVerifierService(transport)
        assert service._transport is transport

    # Email validation tests
    def test_validate_email_valid_emails(self, service_with_mock: EmailVerifierService) -> None:
        """Test email validation with valid email addresses."""
        valid_emails = [
            'test@example.com',
            'user.name@domain.co.uk',
            'first.last+tag@subdomain.example.org',
            'user_name@example-domain.com',
            'test123@123domain.com',
            'a@b.co',
            'very.long.email.address@very.long.domain.name.example.com',
            'user+tag@example.com',
            'user_name@example.com',
            'user-name@example.com',
            'user.name@example.com',
        ]
        
        for email in valid_emails:
            # Should not raise any exception
            service_with_mock._validate_email(email)

    def test_validate_email_invalid_emails(self, service_with_mock: EmailVerifierService) -> None:
        """Test email validation with invalid email addresses."""
        invalid_emails = [
            '',
            '   ',
            'invalid-email',
            '@example.com',
            'user@',
            'user@@example.com',
            'user@example@com',
            'user@.example.com',
            'user@example.com.',
            'user@example..com',
            '.user@example.com',
            'user.@example.com',
            'user@example.c',  # TLD too short
            'user@example',  # No TLD
            'user name@example.com',  # Space in local part
            'user@exam ple.com',  # Space in domain
            'user@example.com@',
            'user@-example.com',
            'user@example-.com',
            'user@example.com-',
            'a' * 65 + '@example.com',  # Local part too long
            'user@' + 'a' * 254 + '.com',  # Domain too long
            'user@example.com' + 'a' * 300,  # Email too long
            'user..name@example.com',  # Consecutive dots in local part
            'user@example..com',  # Consecutive dots in domain
            'user#@example.com',  # Invalid character in local part
            'user@example#.com',  # Invalid character in domain
        ]
        
        for email in invalid_emails:
            with pytest.raises(HunterValidationError):
                service_with_mock._validate_email(email)

    def test_validate_email_non_string(self, service_with_mock: EmailVerifierService) -> None:
        """Test email validation with non-string inputs."""
        invalid_inputs = [None, 123, [], {}, True]
        
        for invalid_input in invalid_inputs:
            with pytest.raises(HunterValidationError):
                service_with_mock._validate_email(invalid_input)

    def test_validate_email_edge_cases(self, service_with_mock: EmailVerifierService) -> None:
        """Test email validation with edge cases."""
        # Test maximum valid lengths
        max_local = 'a' * 64 + '@example.com'
        service_with_mock._validate_email(max_local)  # Should not raise
        
        # Test just over maximum local part length
        over_max_local = 'a' * 65 + '@example.com'
        with pytest.raises(HunterValidationError):
            service_with_mock._validate_email(over_max_local)

    # Local part validation tests
    def test_validate_local_part_valid(self, service_with_mock: EmailVerifierService) -> None:
        """Test local part validation with valid inputs."""
        valid_local_parts = [
            'user',
            'user.name',
            'user_name',
            'user-name',
            'user+tag',
            'user123',
            'a',
            'test.email.address',
        ]
        
        for local_part in valid_local_parts:
            # Should not raise any exception
            service_with_mock._validate_local_part(local_part, f'{local_part}@example.com')

    def test_validate_local_part_invalid(self, service_with_mock: EmailVerifierService) -> None:
        """Test local part validation with invalid inputs."""
        invalid_cases = [
            ('', 'empty local part'),
            ('.user', 'starts with dot'),
            ('user.', 'ends with dot'),
            ('a' * 65, 'too long'),
            ('user..name', 'consecutive dots'),
            ('user#name', 'invalid character'),
            ('user@name', 'invalid character'),
            ('user name', 'space character'),
        ]
        
        for local_part, description in invalid_cases:
            with pytest.raises(HunterValidationError):
                service_with_mock._validate_local_part(local_part, f'{local_part}@example.com')

    # Domain part validation tests
    def test_validate_domain_part_valid(self, service_with_mock: EmailVerifierService) -> None:
        """Test domain part validation with valid inputs."""
        valid_domain_parts = [
            'example.com',
            'subdomain.example.com',
            'test-domain.co.uk',
            'a.b.co',
            'example123.com',
            'test.example-site.org',
        ]
        
        for domain_part in valid_domain_parts:
            # Should not raise any exception
            service_with_mock._validate_domain_part(domain_part, f'user@{domain_part}')

    def test_validate_domain_part_invalid(self, service_with_mock: EmailVerifierService) -> None:
        """Test domain part validation with invalid inputs."""
        invalid_cases = [
            ('', 'empty domain'),
            ('.example.com', 'starts with dot'),
            ('example.com.', 'ends with dot'),
            ('example..com', 'consecutive dots'),
            ('example', 'no TLD'),
            ('example.c', 'TLD too short'),
            ('a' * 254, 'too long'),
            ('example#.com', 'invalid character'),
            ('exam ple.com', 'space character'),
        ]
        
        for domain_part, description in invalid_cases:
            with pytest.raises(HunterValidationError):
                service_with_mock._validate_domain_part(domain_part, f'user@{domain_part}')

    # Response parsing tests
    def test_parse_response_deliverable(self, service_with_mock: EmailVerifierService) -> None:
        """Test response parsing for deliverable email."""
        response_data = {
            'data': {
                'email': 'john.doe@example.com',
                'result': 'deliverable',
                'score': 95,
                'regexp': True,
                'gibberish': False,
                'disposable': False,
                'webmail': False,
                'mx_records': True,
                'smtp_server': True,
                'smtp_check': True,
                'accept_all': False,
                'block': False,
            }
        }
        
        result = service_with_mock._parse_response(response_data)
        
        assert isinstance(result, EmailVerificationResult)
        assert result.email == 'john.doe@example.com'
        assert result.result == 'deliverable'
        assert result.score == 95
        assert result.regexp is True
        assert result.gibberish is False
        assert result.disposable is False
        assert result.webmail is False
        assert result.mx_records is True
        assert result.smtp_server is True
        assert result.smtp_check is True
        assert result.accept_all is False
        assert result.block is False

    def test_parse_response_undeliverable(self, service_with_mock: EmailVerifierService) -> None:
        """Test response parsing for undeliverable email."""
        response_data = {
            'data': {
                'email': 'invalid@nonexistent.com',
                'result': 'undeliverable',
                'score': 10,
                'regexp': True,
                'gibberish': False,
                'disposable': False,
                'webmail': False,
                'mx_records': False,
                'smtp_server': False,
                'smtp_check': False,
                'accept_all': False,
                'block': True,
            }
        }
        
        result = service_with_mock._parse_response(response_data)
        
        assert isinstance(result, EmailVerificationResult)
        assert result.email == 'invalid@nonexistent.com'
        assert result.result == 'undeliverable'
        assert result.score == 10
        assert result.block is True

    def test_parse_response_risky(self, service_with_mock: EmailVerifierService) -> None:
        """Test response parsing for risky email."""
        response_data = {
            'data': {
                'email': 'test@disposable.com',
                'result': 'risky',
                'score': 50,
                'regexp': True,
                'gibberish': False,
                'disposable': True,
                'webmail': False,
                'mx_records': True,
                'smtp_server': True,
                'smtp_check': False,
                'accept_all': True,
                'block': False,
            }
        }
        
        result = service_with_mock._parse_response(response_data)
        
        assert isinstance(result, EmailVerificationResult)
        assert result.result == 'risky'
        assert result.disposable is True
        assert result.accept_all is True

    def test_parse_response_unknown(self, service_with_mock: EmailVerifierService) -> None:
        """Test response parsing for unknown verification status."""
        response_data = {
            'data': {
                'email': 'test@unknown.com',
                'result': 'unknown',
                'score': 0,
                'regexp': True,
                'gibberish': False,
                'disposable': False,
                'webmail': True,
                'mx_records': True,
                'smtp_server': True,
                'smtp_check': False,
                'accept_all': False,
                'block': False,
            }
        }
        
        result = service_with_mock._parse_response(response_data)
        
        assert isinstance(result, EmailVerificationResult)
        assert result.result == 'unknown'
        assert result.webmail is True

    def test_parse_response_minimal_data(self, service_with_mock: EmailVerifierService) -> None:
        """Test response parsing with minimal required data."""
        response_data = {
            'data': {
                'email': 'test@example.com',
                'result': 'deliverable',
                'score': 80,
            }
        }
        
        result = service_with_mock._parse_response(response_data)
        
        assert isinstance(result, EmailVerificationResult)
        assert result.email == 'test@example.com'
        assert result.result == 'deliverable'
        assert result.score == 80
        # Check default values for missing fields
        assert result.regexp is False
        assert result.gibberish is False
        assert result.disposable is False
        assert result.webmail is False
        assert result.mx_records is False
        assert result.smtp_server is False
        assert result.smtp_check is False
        assert result.accept_all is False
        assert result.block is False

    def test_parse_response_invalid_format(self, service_with_mock: EmailVerifierService) -> None:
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

    def test_parse_response_invalid_verification_data(self, service_with_mock: EmailVerifierService) -> None:
        """Test response parsing with invalid verification data."""
        # Invalid result value should raise validation error
        response_data = {
            'data': {
                'email': 'test@example.com',
                'result': 'invalid_status',
                'score': 95,
            }
        }
        
        with pytest.raises(HunterValidationError):
            service_with_mock._parse_response(response_data)

    # Integration tests with mock transport
    def test_verify_email_success(self, service_with_mock: EmailVerifierService, mock_transport: Mock) -> None:
        """Test successful email verification."""
        # Setup mock response
        mock_response = {
            'data': {
                'email': 'john.doe@example.com',
                'result': 'deliverable',
                'score': 95,
                'regexp': True,
                'gibberish': False,
                'disposable': False,
                'webmail': False,
                'mx_records': True,
                'smtp_server': True,
                'smtp_check': True,
                'accept_all': False,
                'block': False,
            }
        }
        mock_transport.get.return_value = mock_response
        
        # Perform email verification
        result = service_with_mock.verify_email('john.doe@example.com')
        
        # Verify transport was called correctly
        mock_transport.get.assert_called_once_with(
            'email-verifier', 
            {'email': 'john.doe@example.com'}
        )
        
        # Verify result
        assert isinstance(result, EmailVerificationResult)
        assert result.email == 'john.doe@example.com'
        assert result.result == 'deliverable'
        assert result.score == 95

    def test_verify_email_with_whitespace(self, service_with_mock: EmailVerifierService, mock_transport: Mock) -> None:
        """Test email verification with whitespace in email."""
        # Setup mock response
        mock_response = {
            'data': {
                'email': 'test@example.com',
                'result': 'deliverable',
                'score': 90,
            }
        }
        mock_transport.get.return_value = mock_response
        
        # Perform email verification with whitespace
        result = service_with_mock.verify_email('  test@example.com  ')
        
        # Verify transport was called with trimmed email
        mock_transport.get.assert_called_once_with(
            'email-verifier', 
            {'email': 'test@example.com'}
        )
        
        # Verify result
        assert isinstance(result, EmailVerificationResult)

    def test_verify_email_invalid_email(self, service_with_mock: EmailVerifierService) -> None:
        """Test email verification with invalid email."""
        with pytest.raises(HunterValidationError):
            service_with_mock.verify_email('invalid-email')

    def test_verify_email_transport_error_propagation(
        self, 
        service_with_mock: EmailVerifierService, 
        mock_transport: Mock
    ) -> None:
        """Test that transport errors are properly propagated."""
        # Setup mock to raise an exception
        mock_transport.get.side_effect = HunterAPIError("API Error", 400)
        
        # Verify exception is propagated
        with pytest.raises(HunterAPIError):
            service_with_mock.verify_email('test@example.com')


# Integration tests with real HTTP transport (mocked responses)
class TestEmailVerifierIntegration:
    """Integration tests for email verifier with HTTP transport."""

    @pytest.fixture
    def service(self, api_key: str) -> EmailVerifierService:
        """Create email verifier service with real transport."""
        transport = HttpTransport(api_key=api_key)
        return EmailVerifierService(transport)

    @responses.activate
    def test_verify_email_integration_deliverable(self, service: EmailVerifierService) -> None:
        """Test successful email verification integration for deliverable email."""
        # Mock API response
        responses.add(
            responses.GET,
            'https://api.hunter.io/v2/email-verifier',
            json={
                'data': {
                    'email': 'john.doe@example.com',
                    'result': 'deliverable',
                    'score': 95,
                    'regexp': True,
                    'gibberish': False,
                    'disposable': False,
                    'webmail': False,
                    'mx_records': True,
                    'smtp_server': True,
                    'smtp_check': True,
                    'accept_all': False,
                    'block': False,
                }
            },
            status=200
        )
        
        # Perform email verification
        result = service.verify_email('john.doe@example.com')
        
        # Verify result
        assert isinstance(result, EmailVerificationResult)
        assert result.email == 'john.doe@example.com'
        assert result.result == 'deliverable'
        assert result.score == 95
        assert result.regexp is True
        assert result.mx_records is True
        assert result.smtp_check is True

    @responses.activate
    def test_verify_email_integration_undeliverable(self, service: EmailVerifierService) -> None:
        """Test email verification integration for undeliverable email."""
        # Mock API response
        responses.add(
            responses.GET,
            'https://api.hunter.io/v2/email-verifier',
            json={
                'data': {
                    'email': 'invalid@nonexistent.com',
                    'result': 'undeliverable',
                    'score': 5,
                    'regexp': True,
                    'gibberish': False,
                    'disposable': False,
                    'webmail': False,
                    'mx_records': False,
                    'smtp_server': False,
                    'smtp_check': False,
                    'accept_all': False,
                    'block': True,
                }
            },
            status=200
        )
        
        # Perform email verification
        result = service.verify_email('invalid@nonexistent.com')
        
        # Verify result
        assert isinstance(result, EmailVerificationResult)
        assert result.result == 'undeliverable'
        assert result.score == 5
        assert result.block is True
        assert result.mx_records is False

    @responses.activate
    def test_verify_email_integration_risky(self, service: EmailVerifierService) -> None:
        """Test email verification integration for risky email."""
        # Mock API response
        responses.add(
            responses.GET,
            'https://api.hunter.io/v2/email-verifier',
            json={
                'data': {
                    'email': 'test@disposable.com',
                    'result': 'risky',
                    'score': 45,
                    'regexp': True,
                    'gibberish': False,
                    'disposable': True,
                    'webmail': False,
                    'mx_records': True,
                    'smtp_server': True,
                    'smtp_check': False,
                    'accept_all': True,
                    'block': False,
                }
            },
            status=200
        )
        
        # Perform email verification
        result = service.verify_email('test@disposable.com')
        
        # Verify result
        assert isinstance(result, EmailVerificationResult)
        assert result.result == 'risky'
        assert result.disposable is True
        assert result.accept_all is True

    @responses.activate
    def test_verify_email_integration_request_parameters(self, service: EmailVerifierService) -> None:
        """Test that request parameters are correctly sent."""
        # Mock API response
        responses.add(
            responses.GET,
            'https://api.hunter.io/v2/email-verifier',
            json={
                'data': {
                    'email': 'test@company.com',
                    'result': 'deliverable',
                    'score': 85,
                }
            },
            status=200
        )
        
        # Perform email verification
        result = service.verify_email('test@company.com')
        
        # Verify request was made with correct parameters
        assert len(responses.calls) == 1
        request = responses.calls[0].request
        assert 'email=test%40company.com' in request.url
        
        # Verify result
        assert isinstance(result, EmailVerificationResult)
        assert result.email == 'test@company.com'

    @responses.activate
    def test_verify_email_integration_api_error(self, service: EmailVerifierService) -> None:
        """Test email verification integration with API error."""
        # Mock API error response
        responses.add(
            responses.GET,
            'https://api.hunter.io/v2/email-verifier',
            json={
                'errors': [
                    {
                        'id': 400,
                        'details': 'Invalid email format'
                    }
                ]
            },
            status=400
        )
        
        # Verify API error is raised
        with pytest.raises((HunterAPIError, HunterValidationError)) as exc_info:
            service.verify_email('test@example.com')
        
        assert 'Invalid email format' in str(exc_info.value)

    @responses.activate
    def test_verify_email_integration_all_verification_statuses(self, service: EmailVerifierService) -> None:
        """Test email verification integration with all possible verification statuses."""
        test_cases = [
            ('deliverable', 95),
            ('undeliverable', 5),
            ('risky', 50),
            ('unknown', 0),
        ]
        
        for result_status, expected_score in test_cases:
            # Clear previous responses
            responses.reset()
            
            # Mock API response
            responses.add(
                responses.GET,
                'https://api.hunter.io/v2/email-verifier',
                json={
                    'data': {
                        'email': f'test-{result_status}@example.com',
                        'result': result_status,
                        'score': expected_score,
                    }
                },
                status=200
            )
            
            # Perform email verification
            result = service.verify_email(f'test-{result_status}@example.com')
            
            # Verify result
            assert isinstance(result, EmailVerificationResult)
            assert result.result == result_status
            assert result.score == expected_score