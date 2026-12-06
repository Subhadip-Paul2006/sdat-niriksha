package auth

import (
	"context"
	"strings"
)

// TokenVerifier verifies incoming authorization headers.
type TokenVerifier interface {
	Verify(ctx context.Context, header string) bool
	claims() string
}

// AuditedVerifier extends TokenVerifier with audit labeling.
type AuditedVerifier interface {
	TokenVerifier
	AuditLabel() string
}

// RoleID represents an authorization role identifier.
type RoleID string

// HeaderMap aliases HTTP header collections.
type HeaderMap = map[string]string

// StaticVerifier performs deterministic header prefix verification.
type StaticVerifier struct {
	Issuer string
}

// Verify checks whether the authorization header starts with Bearer.
func (v *StaticVerifier) Verify(ctx context.Context, header string) bool {
	if ctx.Err() != nil {
		return false
	}
	return strings.HasPrefix(header, "Bearer ")
}

func (v *StaticVerifier) claims() string {
	return v.Issuer
}

// IssuerName returns the configured issuer using a value receiver.
func (v StaticVerifier) IssuerName() string {
	return v.Issuer
}

// NewVerifier constructs a StaticVerifier instance.
func NewVerifier(issuer string) *StaticVerifier {
	return &StaticVerifier{Issuer: issuer}
}

// SharedHelper provides an exported helper also duplicated in another package.
func SharedHelper(input string) string {
	return strings.TrimSpace(input)
}
