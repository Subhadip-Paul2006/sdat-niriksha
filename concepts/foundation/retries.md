---
id: foundation.retries
category: foundation
owning_agent: F-05
maturity: stable
languages: [any]
tags: [backoff, resilience, transient-faults, retry-storm]
related: [foundation.circuit-breaker, foundation.fault-tolerance]
---

# Foundation Concept: Retries

## 1. Overview

Retries are the practice of repeating a failed operation, optionally after a delay, in the hope that a transient failure resolves on the next attempt. They exist because distributed systems are inherently unreliable: packets are occasionally dropped, services briefly overload, databases experience brief locks, and cloud infrastructure occasionally restarts. Most failures are transient and retrying recovers without human intervention. However, retries are not free: each adds latency, consumes resources, and can trigger a retry storm where amplified traffic overwhelms a struggling downstream service. Effective retries require careful attention to backoff strategy, retry count limits, error classification, and coordination with circuit breakers.

## 2. Core Principles

- Retries must have an upper bound on attempt count — unbounded retries transform a brief outage into a prolonged resource drain.
- Retry delays must use exponential backoff with jitter — fixed delays create synchronized retry storms.
- Only idempotent or safe operations should be retried — retrying a payment without idempotency keys causes double-charging.
- Non-transient errors should not be retried — 4xx errors will fail again regardless of retry count.
- Retries and circuit breakers must work together — when a breaker is open, retries must not be attempted.
- Retry budgets must be enforced — limit total retries as a percentage of requests to prevent amplification.

## 3. Sub-Concepts

### 3.1 Backoff Strategies

**Definition:** Timing strategy governing delays between consecutive retry attempts. Primary strategies: no backoff, linear backoff, exponential backoff, and exponential backoff with jitter.

**Why it matters:** Without backoff, retries arrive as a synchronized wave, adding load when the service is least able to handle it. Exponential backoff spreads retries over a longer period. Jitter prevents synchronization across clients.

**Implementation patterns:**

```python
import random

def exponential_backoff(attempt, base_delay=1.0, max_delay=60.0):
    delay = min(base_delay * (2 ** attempt), max_delay)
    return random.uniform(0, delay)  # Full jitter

for attempt in range(max_retries):
    try: return make_request()
    except TransientError:
        if attempt < max_retries - 1:
            time.sleep(exponential_backoff(attempt))
            continue
        raise
```

```go
import "github.com/cenkalti/backoff/v4"

expBackoff := backoff.NewExponentialBackOff()
expBackoff.InitialInterval = 1 * time.Second
expBackoff.Multiplier = 2.0
expBackoff.MaxInterval = 30 * time.Second
expBackoff.MaxElapsedTime = 5 * time.Minute

err := backoff.RetryNotify(makeRequest, backoff.WithContext(expBackoff, ctx),
    func(err error, d time.Duration) { log.Infof("Retry after %v", d) })
```

```typescript
async function retryWithBackoff<T>(
  fn: () => Promise<T>, maxRetries = 3, baseDelayMs = 1000
): Promise<T> {
  for (let attempt = 0; attempt < maxRetries; attempt++) {
    try { return await fn(); }
    catch (err) {
      if (attempt >= maxRetries - 1) throw err;
      const delay = Math.min(baseDelayMs * Math.pow(2, attempt) + Math.random() * baseDelayMs * 0.5, 30000);
      await new Promise(r => setTimeout(r, delay));
    }
  }
  throw new Error('Unreachable');
}
```

**Scanner signals:** `2 ** attempt` or `Math.pow(2` in delay → exponential backoff. `random.uniform`/`Math.random` near delay → jitter. `tenacity`, `cenkalti/backoff` imports → library backoff.

### 3.2 Error Classification

**Definition:** Categorizing errors into transient (safe to retry) and permanent (do not retry). Retryable: connection refused, timeout, 503, 429. Non-retryable: 400, 401, 403, 404, 422.

**Why it matters:** Retrying non-transient errors wastes resources and can cause data corruption. 404 means resource doesn't exist — retrying won't help.

**Implementation patterns:**

```python
RETRYABLE_STATUS = {408, 429, 502, 503, 504}
RETRYABLE_EXCEPTIONS = (ConnectionError, TimeoutError, ConnectionRefusedError, OSError)

def classify_error(e) -> bool:
    if isinstance(e, Exception):
        return isinstance(e, RETRYABLE_EXCEPTIONS)
    status = getattr(e, 'status_code', None)
    return status in RETRYABLE_STATUS

def safe_retry(fn, max_retries=3):
    for attempt in range(max_retries):
        try: return fn()
        except Exception as e:
            if not classify_error(e): raise
            if attempt >= max_retries - 1: raise
            time.sleep(exponential_backoff(attempt))
```

**Scanner signals:** Explicit retryable status code list → error classification. Broad `except Exception` without filtering → retries non-transient errors.

### 3.3 Idempotency and Safety

**Definition:** Requirement that a retried operation produces the same result whether executed once or multiple times. Idempotency keys are unique identifiers sent by the client so the server deduplicates retried requests.

**Why it matters:** Without idempotency, retrying POST can result in duplicate resources. A retried payment causes double-charging.

**Implementation patterns:**

```python
import uuid

def charge_customer(customer_id, amount):
    idempotency_key = str(uuid.uuid4())  # Generate ONCE, reuse all retries
    for attempt in range(3):
        response = requests.post(
            "https://api.payment.com/charges",
            json={"customer_id": customer_id, "amount": amount},
            headers={"Idempotency-Key": idempotency_key},
            timeout=10,
        )
        if response.ok: return response.json()
    raise Exception("Payment failed")
```

```go
func CreateOrder(ctx context.Context, client PaymentClient, order Order) (*PaymentResult, error) {
    key := uuid.New().String()
    return retryWithBackoff(func() (*PaymentResult, error) {
        return client.Charge(ctx, order, key) // Same key on all retries
    }, 3)
}
```

**Scanner signals:** `Idempotency-Key` header usage → idempotency pattern present. `uuid.uuid4()` near retry loop → key generation.

### 3.4 Retry Storms and Amplification

**Definition:** Retry storm occurs when many clients retry simultaneously after a failure, multiplying request volume hitting a recovering service. 1,000 clients × 3 retries = 3,000 requests instead of 1,000.

**Why it matters:** Retry storms are a common cause of cascading failures. An entire page-load outage can be caused by one slow endpoint causing thousands of clients to retry.

**Implementation patterns:**

```python
class RetryBudget:
    def __init__(self, budget_fraction=0.1):
        self.budget_fraction = budget_fraction
        self.total_requests = 0
        self.total_retries = 0

    def allow_retry(self) -> bool:
        if self.total_requests < 100: return True
        return (self.total_retries / self.total_requests) < self.budget_fraction
```

**Scanner signals:** Budget logic around retries → storm prevention in place. No retry limiting → potential for storms.

### 3.5 Retry-Aware Client Configuration

**Definition:** Client-side settings controlling retry behavior: max retry count, backoff parameters, retryable status codes, exception types.

**Why it matters:** Different services need different retry strategies. A payment API should retry fewer times than a search API. Hardcoded retry counts that work for one service are harmful for another.

**Implementation patterns:**

```python
RETRY_CONFIG = {
    "payment_api": {
        "max_retries": 3,
        "retryable_status": [502, 503, 504],
        "require_idempotency_key": True,
    },
    "search_api": {
        "max_retries": 5,
        "retryable_status": [408, 429, 502, 503, 504],
        "require_idempotency_key": False,  # GET is idempotent
    },
}
```

**Scanner signals:** Per-service retry configs → differentiated strategy. Hardcoded retry count → inflexible.

### 3.6 Hedged Requests

**Definition:** Client sends a backup request to a second server if the first request is slow, rather than waiting for it to complete. First response to arrive is used; the other is discarded.

**Why it matters:** Hedged requests reduce tail latency without requiring all requests to hit faster servers.

**Implementation patterns:**

```go
func hedgedRequest(ctx context.Context, endpoints []string, req *http.Request) (*http.Response, error) {
    respCh := make(chan *http.Response, 1)
    go func() {
        resp, _ := http.DefaultClient.Do(req.Clone(ctx))
        if resp != nil { respCh <- resp }
    }()
    select {
    case resp := <-respCh: return resp, nil
    case <-time.After(100 * time.Millisecond):
        // First request is slow — hedge to second endpoint
        req2 := req.Clone(ctx)
        req2.URL, _ = url.Parse(endpoints[1])
        resp, _ := http.DefaultClient.Do(req2)
        if resp != nil { respCh <- resp }
        return <-respCh, nil
    }
}
```

**Scanner signals:** Timeout-based secondary request dispatch → hedged request pattern.

## 4. Scanner Signals

### 4.1 Presence Signals

| Signal | Languages | Scanner Pattern | Confidence |
|---------|-----------|-----------------|------------|
| Import of retry library | Any | regex: `from tenacity\|import tenacity\|import backoff\|import opossum\|import gobreaker\|github.com/cenkalti/backoff` | High |
| `@retry` decorator on function | Python | AST: `@retry`, `@retrying.retry`, `@backoff.on_exception` | High |
| Manual retry loop | Any | regex: `for\s+\w+\s+in\s+range.*retries?\|--- for.*attempt.*with.*except` | High |
| `Retry-After` header handling | Any | regex: `Retry-After\|retry_after` | High |
| Exponential delay calculation | Any | regex: `2\s*\*\*\s*\w+\|Math\.pow\(2\|math\.pow\(2` near retry logic | High |
| Jitter near delay | Any | regex: `random\.uniform\|Math\.random\|rand\.Intn` near sleep/delay | High |
| Idempotency key header | Any | regex: `Idempotency-Key\|idempotency_key\|IdempotencyKey` | High |
| Error classification logic | Any | regex: `should_retry\|RETRYABLE\|retryable_status\|classify_error` | High |
| `Retry-After` header read | Any | regex: `headers\[.Retry.After.\]` | Medium |
| Correlation ID in retry | Any | regex: `correlation_id\|X-Correlation-ID\|X-Request-ID` | Medium |

### 4.2 Absence Signals

| Signal | Languages | Scanner Pattern | Confidence |
|---------|-----------|-----------------|------------|
| No retry logic on external service calls | Any | HTTP/gRPC call without retry wrapper or decorator | Medium |
| No timeout on external calls | Any | `requests.get/axios.get/http.Get` without `timeout` parameter | High |
| POST/PUT retried without idempotency key | Any | Retry loop wrapping non-GET without `Idempotency-Key` header | High |
| No backoff strategy (identical delays) | Any | Retry attempts with identical/no delay between them | Medium |

### 4.3 Misconfiguration Signals

| Signal | Languages | Scanner Pattern | Confidence |
|---------|-----------|-----------------|------------|
| Unlimited retries | Any | regex: `max_retries\s*=\s*None\|max_tries\s*=\s*None` | High |
| Fixed delay (no backoff) | Any | `time.sleep(1)` repeated identically in retry loop | Medium |
| Retrying on all exceptions | Any | `except Exception\|catch (error)` without error type filter | High |
| No max retry count | Any | `while True:` retry loop without counter | High |
| Per-call timeout missing | Any | External call inside retry without explicit `timeout` | High |
| No idempotency key on retried POST/PUT | Any | Retry wrapping POST/PUT without idempotency mechanism | High |
| Retry count >= 10 | Any | `max_retries >= 10` → potential amplification | Medium |
| Retrying 4xx codes | Any | Retry on 400, 401, 403, 404 | High |
| Retry delay shorter than per-call timeout | Any | Backoff delay < timeout → retries start before previous times out | Medium |

## 5. Anti-Patterns

### Anti-Pattern: Unbounded Retries

**Description:**
```python
def call_with_retry(fn):
    while True:
        try: return fn()
        except Exception: time.sleep(1)  # Retries forever
```

**Why it's dangerous:** Infinite retry hammering a failing service indefinitely.

**Fix:**
```python
@retry(stop=stop_after_attempt(3), reraise=True)
def call_with_retry(fn): return fn()
```

### Anti-Pattern: Retrying Non-Transient Errors

**Description:**
```python
def get_user(user_id):
    for attempt in range(5):
        response = requests.get(f"https://api/users/{user_id}", timeout=5)
        if response.ok: return response.json()
    raise Exception("User not found")  # 404 was correct all along
```

**Why it's dangerous:** 404/400/401 won't resolve on retry. Wastes 5x latency and resources.

**Fix:**
```python
RETRYABLE_STATUS = {408, 429, 502, 503, 504}
def get_user(user_id):
    for attempt in range(3):
        response = requests.get(f"https://api/users/{user_id}", timeout=5)
        if response.status_code in RETRYABLE_STATUS:
            time.sleep(2 ** attempt + random.random())
            continue
        return response.json() if response.ok else None
```

### Anti-Pattern: Fixed Delay Retry Storm

**Description:**
```python
def retry_loop(fn):
    for attempt in range(5):
        try: return fn()
        except: time.sleep(5)  # All clients retry together
```

**Why it's dangerous:** All clients retry simultaneously → wave of requests hits degraded service.

**Fix:**
```python
def retry_with_backoff(fn, max_retries=5):
    for attempt in range(max_retries):
        try: return fn()
        except:
            if attempt < max_retries - 1:
                delay = random.uniform(0, 2 ** attempt)  # Full jitter
                time.sleep(delay)
            else: raise
```

### Anti-Pattern: Retrying Non-Idempotent Operations Without Keys

**Description:**
```python
def charge_customer(customer_id, amount):
    for attempt in range(3):
        response = requests.post("https://api.payment.com/charges",
            json={"customer_id": customer_id, "amount": amount})
        if response.ok: return response.json()
```

**Why it's dangerous:** First attempt may succeed but response lost. Second attempt double-charges.

**Fix:**
```python
def charge_customer(customer_id, amount):
    key = generate_request_id()  # Generate ONCE, reuse all retries
    for attempt in range(3):
        response = requests.post("https://api.payment.com/charges",
            json={"customer_id": customer_id, "amount": amount},
            headers={"Idempotency-Key": key})
```

### Anti-Pattern: Retry Storm Amplification Without Budget

**Description:** Each client retries 3 times independently: 1000 clients × 3 = 3000 requests.

**Why it's dangerous:** During outage, amplified load overwhelms already-struggling service.

**Fix:** Use retry budget limiting total retries as percentage of requests.

### Anti-Pattern: Retry Without Circuit Breaker

**Description:**
```python
@retry(max_retries=10, wait=exponential(multiplier=1, min=1, max=60))
def call_downstream(): return requests.get("https://failing-service.com/api", timeout=5)
```

**Why it's dangerous:** During prolonged outage, retries exhaust while downstream keeps receiving amplified load.

**Fix:**
```python
service_breaker = pybreaker.CircuitBreaker(fail_max=5, reset_timeout=60, exclude=[ClientError])
@retry(max_retries=3, wait=exponential(multiplier=1, min=1, max=10))
def call_with_breaker():
    try: return service_breaker.call(lambda: requests.get(url, timeout=5))
    except pybreaker.CircuitBreakerError: return get_fallback_data()
```

### Anti-Pattern: Retry With Side Effects

**Description:**
```python
def process_order_and_send_email(order_id):
    for attempt in range(3):
        process_order(order_id)  # DB write — side effect
        send_confirmation_email(order_id)  # Sends email — side effect
```

**Why it's dangerous:** If email send fails but order was processed, retrying sends duplicate email. If order partially succeeded before failure, retrying may corrupt state.

**Fix:** Separate side effects from idempotent operations. Email should have its own retry with idempotency key.

## 6. Configuration Reference

| Parameter | Type | Default | Recommended | Description |
|-----------|------|---------|-------------|-------------|
| `max_retries` | int | 3 | 3–5 | Max retry attempts after initial call |
| `base_delay_seconds` | float | 1.0 | 1.0 | Initial delay before first retry |
| `backoff_multiplier` | float | 2.0 | 2.0 | Multiplier for exponential backoff |
| `max_delay_seconds` | float | 60.0 | 60.0 | Maximum backoff delay cap |
| `jitter` | bool | true | true | Randomize backoff delay |
| `jitter_type` | string | "full" | "full" | "full" = uniform(0, delay) |
| `retryable_status_codes` | list[int] | [408,429,502,503,504] | [408,429,502,503,504] | HTTP statuses that trigger retry |
| `retryable_exceptions` | list[string] | ["Timeout","ConnectionError"] | ["Timeout","ConnectionError","ServiceUnavailable"] | Exception types to retry |
| `retry_timeout_seconds` | int | 30 | 30 | Total time window for all retries |
| `per_call_timeout_seconds` | int | 5 | 5 | Timeout per attempt |
| `retry_budget_fraction` | float | 0.1 | 0.1 | Max fraction of requests that can be retries |
| `idempotency_key_header` | string | "Idempotency-Key" | "Idempotency-Key" | Header name for idempotency |
| `hedged_request_delay_ms` | int | 100 | 100 | Delay before hedged request |
| `RETRY_MAX_RETRIES` | env | 3 | 3 | Override via environment |
| `RETRY_BASE_DELAY_MS` | env | 1000 | 1000 | Override base delay via environment |

## 7. Integration Points

- **Depends on:** Circuit breakers (stop retries when circuit is open) and idempotency mechanisms (make retries safe for non-GET operations).
- **Used by:** HTTP/gRPC clients calling external services, database runners, message queue consumers, payment processors.
- **Pairs with circuit breakers:** Retries handle transient failures; CB handles prolonged outages. When CB is open, retries must not be attempted.
- **Pairs with caching:** When retries exhaust, fall back to cached data for degraded experience.
- **Pairs with message queues:** Failed messages after retries exhaust go to DLQ for later processing.
- **Interacts with distributed tracing:** Retry attempts carry same trace/correlation ID for full chain visibility.

## 8. Observability

| Metric | Tool | Threshold | Action |
|--------|------|-----------|--------|
| Retry rate | Prometheus | > 20% warn, > 50% page | Widespread transient failures |
| Retry count per operation | Prometheus | p99 > 1 → warn | Many ops need multiple attempts |
| Retry storm events | Prometheus | Any → warn | Amplification detected |
| Circuit breaker open count | Prometheus | Any → page | Retries should not be occurring |
| Downstream latency p99 | Prometheus | > 5x baseline → warn | Retries caused by slow downstream |
| Idempotency key reuse rate | Prometheus | Low rate → warn | Keys not generated correctly |
| Non-transient errors being retried | Prometheus | Any → warn | Bug in error classification |
| Request amplification factor | Calculated | > 2x → warn | Retries doubling downstream load |

**Log messages:**
```
WARN: Retry 2/5 for operation=get_user status=503 latency=1.2s backoff=2.1s
WARN: Retry storm: 340 retries/sec for operation=search
ERROR: Max retries exhausted for operation=charge_payment status=502 after 3 attempts
```

**Alerts:** Retry rate > 50% for 5 min → page. Retry storm → page immediately. Non-transient errors being retried → warn.

## 9. Evolution / Version Tracking

Early applications used simple retry loops with fixed delays. TCP retransmission uses exponential backoff, popularized in application-level retries via Netflix Hystrix and Resilience4j. Addition of jitter was critical — AWS SDKs and researchers found exponential backoff without jitter still causes synchronized waves.

Current best practice: bounded retry count (3–5), exponential backoff with full jitter, explicit error classification, idempotency keys for non-GET, retry budgets, circuit breaker integration. Leading libraries: tenacity (Python), Resilience4j (Java).

Emerging patterns: adaptive retries learning from historical success rates; hedged requests for tail-latency reduction; service mesh retry policies (Envoy, Istio). Google SRE popularized retry budgets for controlling amplification.

Deprecated: infinite retry loops, retrying without backoff, retrying 4xx errors, retrying without idempotency keys, retries without circuit breakers.

## 10. References

- AWS Architecture Blog — Exponential Backoff and Jitter: https://aws.amazon.com/blogs/architecture/exponential-backoff-and-jitter/
- Google SRE Book — Cascading Failures: https://sre.google/sre-book/handling-overload/
- tenacity: https://tenacity.readthedocs.io/
- Resilience4j Retry: https://resilience4j.readme.io/docs/retry
- cenkalti/backoff (Go): https://github.com/cenkalti/backoff
- Microsoft Azure — Retry Pattern: https://learn.microsoft.com/en-us/azure/architecture/patterns/retry
- Idempotency — Alex DeBrie: https://www.alexdebrie.com/posts/idempotency/
