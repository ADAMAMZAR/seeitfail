// A refund needs someone's approval, and can never exceed what was paid.

export class RefundError extends Error {}

// The amount to refund, in cents.
export function refund(amount, paid, approved) {
  if (!approved) {
    throw new RefundError("needs approval");
  }
  if (amount > paid) {
    throw new RefundError("more than was paid");
  }
  return amount;
}
