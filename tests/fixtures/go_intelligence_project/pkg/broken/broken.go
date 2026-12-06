package broken

type ValidBefore struct {
	Name string
}

func ValidBeforeFn() int {
	return 1
}

func MalformedFn(x int {
	return (x +
}

func ValidAfterFn() int {
	return 2
}
