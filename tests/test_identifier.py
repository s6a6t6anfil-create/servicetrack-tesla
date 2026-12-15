"""Query identifier parsing for workshop vehicle searches. No database access."""
import pytest
from rest_framework.exceptions import ValidationError

from workshop.views import parse_identifier


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("0000000000000000042", 42),
        ("0", 0),
        ("9223372036854775806", 2**63 - 2),
        ("9223372036854775807", 2**63 - 1),
    ],
    ids=["padded-19-digits", "lower-bound", "below-upper-bound", "upper-bound"],
)
def test_parse_identifier_returns_integer(raw, expected):
    # Arrange
    field = "customer"

    # Act
    actual = parse_identifier(raw, field)

    # Assert
    assert type(actual) is int
    assert actual == expected


@pytest.mark.parametrize(
    ("raw", "reason"),
    [
        ("", "Потрібне невід’ємне ціле число до 9223372036854775807."),
        ("4٢", "Потрібне невід’ємне ціле число до 9223372036854775807."),
        ("00000000000000000042", "Потрібне невід’ємне ціле число до 9223372036854775807."),
        ("9223372036854775808", "Ідентифікатор перевищує допустимий діапазон."),
    ],
    ids=["empty", "mixed-digits", "padded-20-digits", "above-upper-bound"],
)
def test_parse_identifier_rejects_invalid_value(raw, reason):
    # Arrange
    field = "customer"

    # Act
    with pytest.raises(ValidationError) as error:
        parse_identifier(raw, field)

    # Assert
    assert error.value.detail == {field: reason}
    assert error.value.status_code == 400
