package main

import (
	"context"
	"fmt"
	"time"

	"example.com/intelligo/pkg/auth"
	"example.com/intelligo/pkg/cycle_a"
	storepkg "example.com/intelligo/pkg/store"
	. "example.com/shared"
)

func main() {
	store := storepkg.NewRedisStore("localhost:6379")
	defer store.Close()

	verifier := auth.NewVerifier("intelligo")
	_ = HandleRequest(context.Background(), verifier, store, "item-1")
	_ = countdown(3)
	_ = cycle_a.Ping(2)

	func(label string) {
		fmt.Println(label)
	}("boot")

	go backgroundWorker(context.Background())
	go func() {
		_ = FormatTag("async")
	}()
}

// HandleRequest processes a request across auth, store, and shared helpers.
func HandleRequest(
	ctx context.Context,
	verifier auth.TokenVerifier,
	store *storepkg.RedisStore,
	key string,
) string {
	cctx, cancel := context.WithTimeout(ctx, 2*time.Second)
	defer cancel()

	ok := verifier.Verify(cctx, "Bearer demo")
	if !ok {
		return ""
	}
	_ = store.ID()
	_ = store.LogEvent("req")

	mapped := storepkg.MapItems[int, string]([]int{1}, func(v int) string {
		return fmt.Sprint(v)
	})
	wrap := func(s string) string {
		return FormatTag(s)
	}
	_ = wrap(key)

	_, _ = getDynamicStore().Get(cctx, key)
	_ = SharedHelper(key)
	_ = len(mapped)
	return key
}

func countdown(n int) int {
	if n <= 0 {
		return 0
	}
	return countdown(n - 1)
}

func backgroundWorker(ctx context.Context) {
	_ = ctx.Err()
}

func getDynamicStore() *storepkg.RedisStore {
	return storepkg.DefaultStore
}
