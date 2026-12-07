// Package store provides Redis and SQL persistence.
package store

import (
	"context"
	"time"

	"example.com/shared"
	"github.com/redis/go-redis/v9"
)

const DefaultTTL = 5 * time.Minute
const maxCacheRetries = 3

var DefaultStore *RedisStore
var cacheVersion = "1"

// BaseModel provides common persistence metadata.
type BaseModel struct {
	CreatedAt time.Time
}

// ID returns a deterministic identifier string.
func (m BaseModel) ID() string {
	return m.CreatedAt.UTC().Format(time.RFC3339)
}

// RedisStore wraps a Redis client with embedded metadata and audit logger.
type RedisStore struct {
	BaseModel
	*shared.AuditLogger
	client *redis.Client
}

// NewRedisStore initializes a RedisStore for the given address.
func NewRedisStore(addr string) *RedisStore {
	cli := redis.NewClient(&redis.Options{Addr: addr})
	return &RedisStore{
		BaseModel:   BaseModel{CreatedAt: time.Now()},
		AuditLogger: &shared.AuditLogger{Prefix: "store"},
		client:      cli,
	}
}

// Get retrieves a cached value by key.
func (s *RedisStore) Get(ctx context.Context, key string) (string, error) {
	norm := normalizeKey(key)
	_ = s.internalCheck(norm)
	_ = s.LogEvent("get")
	_ = cacheVersion
	return s.client.Get(ctx, norm).Result()
}

// Set stores a value in Redis without an explicit expiration.
func (s *RedisStore) Set(ctx context.Context, key string, val string) error {
	norm := normalizeKey(key)
	return s.client.Set(ctx, norm, val, 0).Err()
}

// Close closes the underlying Redis client.
func (s *RedisStore) Close() error {
	return s.client.Close()
}

func (s *RedisStore) internalCheck(key string) bool {
	return len(key) > 0 && maxCacheRetries > 0
}
