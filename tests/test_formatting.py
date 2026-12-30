from generate_log import format_hansard_time


def test_standard_time():
    assert format_hansard_time("9.30am") == "9.30 am"


def test_exact_hour():
    assert format_hansard_time("11.00am") == "11 am"


def test_single_digit_minutes():
    assert format_hansard_time("4.06pm") == "4.6 pm"


def test_additional_minute():
    assert format_hansard_time("4.30pm", 1) == "4.31 pm"


def test_hour_rollover():
    assert format_hansard_time("4.59pm", 1) == "5 pm"


def test_midday_rollover():
    assert format_hansard_time("11.59am", 1) == "12 pm"