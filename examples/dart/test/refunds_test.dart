import 'package:refunds/refunds.dart';
import 'package:test/test.dart';

void main() {
  group('refunds', () {
    test('a refund needs approval', () {
      expect(
        () => refund(500, paid: 1000, approved: false),
        throwsA(isA<RefundError>()),
      );
    });

    test('a refund cannot exceed the payment', () {
      expect(
        () => refund(1500, paid: 1000, approved: true),
        throwsA(isA<RefundError>()),
      );
    });
  });
}
