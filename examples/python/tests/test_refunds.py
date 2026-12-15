import pytest
from refunds import RefundError, refund


def test_refund_needs_approval():
    with pytest.raises(RefundError):
        refund(500, paid=1000, approved=False)


def test_refund_capped_at_payment():
    with pytest.raises(RefundError):
        refund(1500, paid=1000, approved=True)


def test_refund_returns_the_amount():
    assert refund(500, paid=1000, approved=True) == 500
