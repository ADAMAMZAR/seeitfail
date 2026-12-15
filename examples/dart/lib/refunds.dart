/// Thrown for a refund that is not allowed.
class RefundError implements Exception {
  RefundError(this.reason);

  final String reason;
}

/// The amount to refund, in cents.
int refund(int amount, {required int paid, required bool approved}) {
  if (!approved) {
    throw RefundError('needs approval');
  }
  if (amount > paid) {
    throw RefundError('more than was paid');
  }
  return amount;
}
