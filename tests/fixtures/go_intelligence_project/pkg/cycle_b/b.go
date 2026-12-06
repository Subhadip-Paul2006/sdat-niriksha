package cycle_b

import "example.com/intelligo/pkg/cycle_a"

// Pong alternates calls with cycle_a.Ping.
func Pong(n int) int {
	if n <= 0 {
		return 0
	}
	return cycle_a.Ping(n - 1)
}
