package refunds

import (
	"errors"
	"testing"
)

func TestRefundNeedsApproval(t *testing.T) {
	if _, err := Refund(500, 1000, false); !errors.Is(err, ErrNotApproved) {
		t.Fatalf("got %v, want ErrNotApproved", err)
	}
}

func TestRefundCappedAtPayment(t *testing.T) {
	if _, err := Refund(1500, 1000, true); !errors.Is(err, ErrTooMuch) {
		t.Fatalf("got %v, want ErrTooMuch", err)
	}
}
