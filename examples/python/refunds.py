"""A refund needs someone's approval, and can never exceed what was paid."""


class RefundError(Exception):
    """A refund that is not allowed."""


def refund(amount: int, paid: int, approved: bool) -> int:
    """The amount to refund, in cents."""
    if not approved:
        raise RefundError("needs approval")
    if amount > paid:
        raise RefundError("more than was paid")
    return amount
