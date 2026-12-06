package store

import (
	"context"
	"database/sql"
	"strings"

	"example.com/intelligo/pkg/auth"
	_ "github.com/jackc/pgx/v5/stdlib"
	"golang.org/x/sync/errgroup"
)

// Box is a generic key-value container.
type Box[T any, K comparable] struct {
	Items map[K]T
}

// MapItems applies a transform function across all slice elements.
func MapItems[T any, R any](items []T, fn func(T) R) []R {
	out := make([]R, 0, len(items))
	for _, item := range items {
		out = append(out, fn(item))
	}
	return out
}

func normalizeKey(raw string) string {
	return strings.ToLower(strings.TrimSpace(raw))
}

// OpenDB opens a pooled SQL connection using pgx.
func OpenDB(dsn string) (*sql.DB, error) {
	db, err := sql.Open("pgx", dsn)
	if err != nil {
		return nil, err
	}
	db.SetMaxOpenConns(16)
	db.SetMaxIdleConns(4)
	_ = auth.NewVerifier("store-db")
	return db, nil
}

// RunBatch runs concurrent work with an errgroup.
func RunBatch(ctx context.Context) error {
	g, _ := errgroup.WithContext(ctx)
	g.Go(func() error {
		return nil
	})
	return g.Wait()
}

// LeftReader provides the first promoted Conflict method.
type LeftReader struct{}

// Conflict returns a left marker.
func (LeftReader) Conflict() string {
	return "left"
}

// RightReader provides the second promoted Conflict method.
type RightReader struct{}

// Conflict returns a right marker.
func (RightReader) Conflict() string {
	return "right"
}

// DualReader embeds both LeftReader and RightReader, creating an ambiguous promoted method.
type DualReader struct {
	LeftReader
	RightReader
}

// ProbeDual invokes the ambiguous promoted Conflict method.
func ProbeDual(d DualReader) string {
	return d.Conflict()
}

// SharedHelper provides an exported helper colliding with auth.SharedHelper.
func SharedHelper(input string) string {
	return strings.ToUpper(input)
}
