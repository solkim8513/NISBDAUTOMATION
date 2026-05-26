from datetime import date

from src.date_utils import business_days_remaining, parse_date


def test_parse_two_digit_year_formats_as_2000s():
    expected = date(2026, 4, 1)

    assert parse_date("04.01.26") == expected
    assert parse_date("4.1.26") == expected
    assert parse_date("04/01/26") == expected
    assert parse_date("04-01-26") == expected
    assert parse_date("04.01.2026") == expected


def test_business_days_remaining_excludes_start_includes_due_date():
    assert business_days_remaining(date(2026, 5, 26), date(2026, 5, 26)) == 0
    assert business_days_remaining(date(2026, 5, 26), date(2026, 5, 27)) == 1
    assert business_days_remaining(date(2026, 5, 29), date(2026, 6, 1)) == 1
    assert business_days_remaining(date(2026, 5, 26), date(2026, 5, 22)) == -2
