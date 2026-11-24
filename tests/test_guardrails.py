import pytest

from tinytrot_shop_assistant.guardrails import MAX_INPUT_CHARS, check_input, check_output


def test_input_at_limit_is_allowed():
    assert check_input("a" * MAX_INPUT_CHARS) is None


def test_input_over_limit_is_rejected():
    assert check_input("a" * (MAX_INPUT_CHARS + 1)) is not None


@pytest.mark.parametrize(
    "reply, allowed",
    [
        ("The party dress is ₹1999.", True),
        ("The blazer is ₹2,499.", True),
        ("The shirt is priced at 1299 INR.", True),  # currency after the number
        ("The shorts are Rs. 899.", True),
        ("Ages 10-11Y and 12Y are in stock.", True),  # numbers without currency are not prices
        ("No prices here.", True),
        ("The total is ₹4498.", False),  # computed total, not a catalog price
        ("Together that's 4498 INR.", False),
        ("Only 999 rupees today!", False),  # invented price
        ("Dress ₹1999, blazer ₹3000.", False),  # one bad price fails the reply
    ],
)
def test_output_prices_must_exist_in_catalog(reply: str, allowed: bool):
    assert check_output(reply) is allowed
