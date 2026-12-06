package store

func TestNormalizeKey() bool {
	return normalizeKey("  AbC  ") == "abc"
}
