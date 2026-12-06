module example.com/intelligo

go 1.22

require (
	github.com/redis/go-redis/v9 v9.5.1
	github.com/jackc/pgx/v5 v5.6.0
	golang.org/x/sync v0.7.0 // indirect
)

replace example.com/shared => ./local/shared
