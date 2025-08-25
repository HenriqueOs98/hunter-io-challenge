"""Unit tests for Hunter.io client data models."""

import pytest
from dataclasses import FrozenInstanceError
from typing import List

from hunter_client.models import (
    EmailAddress,
    EmailFinderResult,
    EmailVerificationResult,
    DomainSearchResult,
    Source,
)


class TestSource:
    """Test cases for Source dataclass."""

    def test_source_creation(self) -> None:
        """Test creating a Source instance with all required fields."""
        source = Source(
            domain="example.com",
            uri="https://example.com/about",
            extracted_on="2023-01-01",
            last_seen_on="2023-01-15",
            still_on_page=True,
        )
        
        assert source.domain == "example.com"
        assert source.uri == "https://example.com/about"
        assert source.extracted_on == "2023-01-01"
        assert source.last_seen_on == "2023-01-15"
        assert source.still_on_page is True

    def test_source_immutability(self) -> None:
        """Test that Source instances are immutable."""
        source = Source(
            domain="example.com",
            uri="https://example.com/about",
            extracted_on="2023-01-01",
            last_seen_on="2023-01-15",
            still_on_page=True,
        )
        
        with pytest.raises(FrozenInstanceError):
            source.domain = "newdomain.com"  # type: ignore


class TestEmailAddress:
    """Test cases for EmailAddress dataclass."""

    def test_email_address_creation_with_required_fields(self) -> None:
        """Test creating EmailAddress with only required fields."""
        sources: List[Source] = []
        email = EmailAddress(
            value="test@example.com",
            type="personal",
            confidence=95,
            sources=sources,
        )
        
        assert email.value == "test@example.com"
        assert email.type == "personal"
        assert email.confidence == 95
        assert email.sources == []
        assert email.first_name is None
        assert email.last_name is None
        assert email.position is None

    def test_email_address_creation_with_all_fields(self) -> None:
        """Test creating EmailAddress with all fields including optional ones."""
        source = Source(
            domain="example.com",
            uri="https://example.com/team",
            extracted_on="2023-01-01",
            last_seen_on="2023-01-15",
            still_on_page=True,
        )
        
        email = EmailAddress(
            value="john.doe@example.com",
            type="personal",
            confidence=98,
            sources=[source],
            first_name="John",
            last_name="Doe",
            position="Software Engineer",
        )
        
        assert email.value == "john.doe@example.com"
        assert email.type == "personal"
        assert email.confidence == 98
        assert len(email.sources) == 1
        assert email.sources[0] == source
        assert email.first_name == "John"
        assert email.last_name == "Doe"
        assert email.position == "Software Engineer"

    def test_email_address_immutability(self) -> None:
        """Test that EmailAddress instances are immutable."""
        sources: List[Source] = []
        email = EmailAddress(
            value="test@example.com",
            type="personal",
            confidence=95,
            sources=sources,
        )
        
        with pytest.raises(FrozenInstanceError):
            email.value = "new@example.com"  # type: ignore


class TestDomainSearchResult:
    """Test cases for DomainSearchResult dataclass."""

    def test_domain_search_result_creation(self) -> None:
        """Test creating DomainSearchResult with all fields."""
        source = Source(
            domain="example.com",
            uri="https://example.com/team",
            extracted_on="2023-01-01",
            last_seen_on="2023-01-15",
            still_on_page=True,
        )
        
        email = EmailAddress(
            value="contact@example.com",
            type="generic",
            confidence=90,
            sources=[source],
        )
        
        result = DomainSearchResult(
            domain="example.com",
            disposable=False,
            webmail=False,
            accept_all=True,
            pattern="{first}.{last}@example.com",
            organization="Example Corp",
            emails=[email],
        )
        
        assert result.domain == "example.com"
        assert result.disposable is False
        assert result.webmail is False
        assert result.accept_all is True
        assert result.pattern == "{first}.{last}@example.com"
        assert result.organization == "Example Corp"
        assert len(result.emails) == 1
        assert result.emails[0] == email

    def test_domain_search_result_with_optional_none(self) -> None:
        """Test creating DomainSearchResult with None optional fields."""
        result = DomainSearchResult(
            domain="example.com",
            disposable=False,
            webmail=True,
            accept_all=False,
            pattern=None,
            organization=None,
            emails=[],
        )
        
        assert result.domain == "example.com"
        assert result.pattern is None
        assert result.organization is None
        assert result.emails == []

    def test_domain_search_result_immutability(self) -> None:
        """Test that DomainSearchResult instances are immutable."""
        result = DomainSearchResult(
            domain="example.com",
            disposable=False,
            webmail=False,
            accept_all=True,
            pattern=None,
            organization=None,
            emails=[],
        )
        
        with pytest.raises(FrozenInstanceError):
            result.domain = "newdomain.com"  # type: ignore


class TestEmailFinderResult:
    """Test cases for EmailFinderResult dataclass."""

    def test_email_finder_result_creation_required_fields(self) -> None:
        """Test creating EmailFinderResult with only required fields."""
        result = EmailFinderResult(
            email="john.doe@example.com",
            score=95,
            first_name="John",
            last_name="Doe",
        )
        
        assert result.email == "john.doe@example.com"
        assert result.score == 95
        assert result.first_name == "John"
        assert result.last_name == "Doe"
        assert result.position is None
        assert result.twitter is None
        assert result.linkedin_url is None

    def test_email_finder_result_creation_all_fields(self) -> None:
        """Test creating EmailFinderResult with all fields."""
        result = EmailFinderResult(
            email="john.doe@example.com",
            score=98,
            first_name="John",
            last_name="Doe",
            position="Senior Developer",
            twitter="@johndoe",
            linkedin_url="https://linkedin.com/in/johndoe",
        )
        
        assert result.email == "john.doe@example.com"
        assert result.score == 98
        assert result.first_name == "John"
        assert result.last_name == "Doe"
        assert result.position == "Senior Developer"
        assert result.twitter == "@johndoe"
        assert result.linkedin_url == "https://linkedin.com/in/johndoe"

    def test_email_finder_result_immutability(self) -> None:
        """Test that EmailFinderResult instances are immutable."""
        result = EmailFinderResult(
            email="john.doe@example.com",
            score=95,
            first_name="John",
            last_name="Doe",
        )
        
        with pytest.raises(FrozenInstanceError):
            result.email = "new@example.com"  # type: ignore


class TestEmailVerificationResult:
    """Test cases for EmailVerificationResult dataclass."""

    def test_email_verification_result_creation(self) -> None:
        """Test creating EmailVerificationResult with all fields."""
        result = EmailVerificationResult(
            email="test@example.com",
            result="deliverable",
            score=95,
            regexp=True,
            gibberish=False,
            disposable=False,
            webmail=False,
            mx_records=True,
            smtp_server=True,
            smtp_check=True,
            accept_all=False,
            block=False,
        )
        
        assert result.email == "test@example.com"
        assert result.result == "deliverable"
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

    def test_email_verification_result_different_statuses(self) -> None:
        """Test EmailVerificationResult with different result statuses."""
        statuses = ["deliverable", "undeliverable", "risky", "unknown"]
        
        for status in statuses:
            result = EmailVerificationResult(
                email="test@example.com",
                result=status,
                score=50,
                regexp=True,
                gibberish=False,
                disposable=False,
                webmail=True,
                mx_records=True,
                smtp_server=False,
                smtp_check=False,
                accept_all=True,
                block=False,
            )
            assert result.result == status

    def test_email_verification_result_immutability(self) -> None:
        """Test that EmailVerificationResult instances are immutable."""
        result = EmailVerificationResult(
            email="test@example.com",
            result="deliverable",
            score=95,
            regexp=True,
            gibberish=False,
            disposable=False,
            webmail=False,
            mx_records=True,
            smtp_server=True,
            smtp_check=True,
            accept_all=False,
            block=False,
        )
        
        with pytest.raises(FrozenInstanceError):
            result.email = "new@example.com"  # type: ignore


class TestModelValidation:
    """Test cases for model validation."""

    def test_email_address_invalid_email_format(self) -> None:
        """Test EmailAddress validation with invalid email format."""
        with pytest.raises(ValueError, match="Invalid email format"):
            EmailAddress(
                value="invalid-email",
                type="personal",
                confidence=95,
                sources=[],
            )

    def test_email_address_invalid_confidence(self) -> None:
        """Test EmailAddress validation with invalid confidence."""
        with pytest.raises(ValueError, match="Confidence must be an integer between 0 and 100"):
            EmailAddress(
                value="test@example.com",
                type="personal",
                confidence=150,
                sources=[],
            )

    def test_email_finder_result_invalid_email(self) -> None:
        """Test EmailFinderResult validation with invalid email."""
        with pytest.raises(ValueError, match="Invalid email format"):
            EmailFinderResult(
                email="invalid-email",
                score=95,
                first_name="John",
                last_name="Doe",
            )

    def test_email_finder_result_invalid_score(self) -> None:
        """Test EmailFinderResult validation with invalid score."""
        with pytest.raises(ValueError, match="Score must be an integer between 0 and 100"):
            EmailFinderResult(
                email="test@example.com",
                score=-10,
                first_name="John",
                last_name="Doe",
            )

    def test_email_finder_result_empty_names(self) -> None:
        """Test EmailFinderResult validation with empty names."""
        with pytest.raises(ValueError, match="First name must be a non-empty string"):
            EmailFinderResult(
                email="test@example.com",
                score=95,
                first_name="",
                last_name="Doe",
            )

    def test_email_verification_result_invalid_result(self) -> None:
        """Test EmailVerificationResult validation with invalid result."""
        with pytest.raises(ValueError, match="Result must be one of"):
            EmailVerificationResult(
                email="test@example.com",
                result="invalid_status",
                score=95,
                regexp=True,
                gibberish=False,
                disposable=False,
                webmail=False,
                mx_records=True,
                smtp_server=True,
                smtp_check=True,
                accept_all=False,
                block=False,
            )


class TestModelTypeAnnotations:
    """Test cases to verify proper type annotations."""

    def test_models_have_proper_annotations(self) -> None:
        """Test that all models have proper type annotations."""
        # This test ensures that the models can be instantiated
        # and that mypy will catch type errors
        
        source = Source(
            domain="test.com",
            uri="https://test.com",
            extracted_on="2023-01-01",
            last_seen_on="2023-01-01",
            still_on_page=True,
        )
        
        email = EmailAddress(
            value="test@test.com",
            type="personal",
            confidence=90,
            sources=[source],
        )
        
        domain_result = DomainSearchResult(
            domain="test.com",
            disposable=False,
            webmail=False,
            accept_all=True,
            pattern=None,
            organization=None,
            emails=[email],
        )
        
        finder_result = EmailFinderResult(
            email="test@test.com",
            score=90,
            first_name="Test",
            last_name="User",
        )
        
        verification_result = EmailVerificationResult(
            email="test@test.com",
            result="deliverable",
            score=95,
            regexp=True,
            gibberish=False,
            disposable=False,
            webmail=False,
            mx_records=True,
            smtp_server=True,
            smtp_check=True,
            accept_all=False,
            block=False,
        )
        
        # If we get here without type errors, the annotations are working
        assert isinstance(source, Source)
        assert isinstance(email, EmailAddress)
        assert isinstance(domain_result, DomainSearchResult)
        assert isinstance(finder_result, EmailFinderResult)
        assert isinstance(verification_result, EmailVerificationResult)