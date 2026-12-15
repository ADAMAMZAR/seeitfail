// Package refunds decides whether a refund may be made.
package refunds

import "errors"

// The reasons a refund is refused.
var (
	ErrNotApproved = errors.New("needs approval")
	ErrTooMuch     = errors.New("more than was paid")
)

// Refund returns the amount to refund, in cents.
func Refund(amount, paid int, approved bool) (int, error) {
	if !approved {
		return 0, ErrNotApproved
	}
	if amount > paid {
		return 0, ErrTooMuch
	}
	return amount, nil
}
