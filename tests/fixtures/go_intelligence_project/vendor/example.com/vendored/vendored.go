package vendored

// VendoredOnly must never be indexed when vendor exclusions apply.
func VendoredOnly() string {
	return "vendored"
}
