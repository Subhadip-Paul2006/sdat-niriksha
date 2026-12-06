package cycle_a

import "example.com/intelligo/pkg/cycle_b"

// Ping alternates calls with cycle_b.Pong.
func Ping(n int) int {
	if n <= 0 {
		return 0
	}
	return cycle_b.Pong(n - 1)
}
