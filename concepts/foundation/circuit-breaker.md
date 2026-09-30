---
id: foundation.circuit-breaker
category: foundation
owning_agent: F-04
maturity: stable
languages: [any]
tags: [fault-tolerance, resilience, fallback, health]
related: [foundation.retries, foundation.fault-tolerance, foundation.message-queues]
---

# Foundation Concept: Circuit Breaker

## 1. Overview

A circuit breaker monitors calls to a remote service and stops attempting calls when failure rate exceeds a threshold, returning a fast error instead of waiting for timeouts. It exists because in distributed systems, when one downstream service becomes slow or unavailable, upstream callers wait on it, exhausting their resources (threads, connection pools, memory) and causing cascading failures that bring down the entire system. Named after its electrical counterpart, the pattern has three states — closed (normal), open (failing fast), and half-open (probing for recovery) — and transitions based on observed failure rates. It is one of the most important defensive patterns in microservice architectures, alongside retries and bulkheads.

## 2. Core Principles

- A circuit breaker must fail fast once tripped — the entire purpose is preventing slow timeouts from cascading.
- State transitions must be based on observed failure rates, not single failures — one error is noise, consecutive errors are signal.
- The half-open state must probe cautiously — only a small number of test requests should pass, not full traffic.
- Every open-circuit decision must be logged and observable.
- A circuit breaker is a complement to retries, not a substitute — retries handle transient failures, breakers handle prolonged outages.
- Fallback behavior when the circuit is open must be defined explicitly.

## 3. Sub-Concepts

### 3.1 State Machine

**Definition:** The three-state machine governing circuit breaker behavior: closed, open, half-open. Each state has distinct behavior and transition rules.

**Why it matters:** The state machine is the heart of the circuit breaker. Incorrect transitions cause prolonged downtime or fail to protect against cascading failures.

**Implementation patterns:**

```python
from enum import Enum
import time

class State(Enum):
    CLOSED = "closed"
    OPEN = "open"
    HALF_OPEN = "half_open"

class CircuitBreaker:
    def __init__(self, failure_threshold=5, reset_timeout=30):
        self.state = State.CLOSED
        self.failure_count = 0
        self.failure_threshold = failure_threshold
        self.reset_timeout = reset_timeout
        self.last_failure_time = None

    def allow_request(self) -> bool:
        if self.state == State.CLOSED: return True
        if self.state == State.OPEN:
            if time.time() - self.last_failure_time >= self.reset_timeout:
                self.state = State.HALF_OPEN
                return True
            return False
        return True  # Allow probes in half-open

    def record_success(self):
        if self.state == State.HALF_OPEN:
            self.state = State.CLOSED
            self.failure_count = 0
        else:
            self.failure_count = 0

    def record_failure(self):
        self.failure_count += 1
        self.last_failure_time = time.time()
        if self.state == State.HALF_OPEN:
            self.state = State.OPEN
        elif self.failure_count >= self.failure_threshold:
            self.state = State.OPEN
```

```go
// Go — gobreaker library
import "github.com/sony/gobreaker"

settings := gobreaker.Settings{
    Name:        "payment-service",
    MaxRequests: 3,
    Interval:    60 * time.Second,
    Timeout:     30 * time.Second,
    ReadyToTrip: func(counts gobreaker.Counts) bool {
        return counts.ConsecutiveFailures > 5
    },
    OnStateChange: func(name string, from, to gobreaker.State) {
        log.Printf("Circuit %s: %s -> %s", name, from, to)
    },
}

cb := gobreaker.NewCircuitBreaker(settings)
result, err := cb.Execute(func() (interface{}, error) {
    return paymentClient.ProcessPayment(ctx, req)
})
```

```typescript
// TypeScript — opossum
import CircuitBreaker from 'opossum';

const breaker = new CircuitBreaker(httpClient.request, {
  timeout: 3000,
  errorThresholdPercentage: 50,
  resetTimeout: 30000,
  rollingCountTimeout: 10000,
  rollingCountBuckets: 10,
  volumeThreshold: 5,
  name: 'external-api',
});
breaker.on('open', () => log.warn('Circuit opened'));
breaker.on('halfOpen', () => log.info('Circuit half-open'));
breaker.fallback(() => ({ data: getCachedResponse() }));
```

**Common mistakes:** Defining only two states without half-open → system cannot recover without manual reset. Single failure trips breaker.

**Scanner signals:** Import of `gobreaker`, `opossum`, `pybreaker`, `resilience4j` → CB library in use. State constants `CLOSED`, `OPEN`, `HALF_OPEN` → explicit state machine.

### 3.2 Failure Detection Strategies

**Definition:** Metrics and thresholds for transitioning from closed to open. Strategies: consecutive failures, failure rate over window, response time threshold, exception-type filtering.

**Why it matters:** Some failures are expected (4xx = client error). 5xx, connection refused, and timeouts indicate service unhealthiness. Misclassification causes false positives or false negatives.

**Implementation patterns:**

```python
class FailureDetector:
    def __init__(self, window_seconds=60, min_requests=10, failure_rate=0.5):
        self.min_requests = min_requests
        self.failure_rate = failure_rate
        self.recent = deque()
        self.consecutive_failures = 0

    def record(self, success):
        now = time.time()
        self.recent.append((now, success))
        while self.recent and self.recent[0][0] < now - self.window_seconds:
            self.recent.popleft()
        self.consecutive_failures = 0 if success else self.consecutive_failures + 1

    def should_trip(self):
        if len(self.recent) < self.min_requests: return False
        failures = sum(1 for _, ok in self.recent if not ok)
        return (failures / len(self.recent)) >= self.failure_rate
```

**Common mistakes:** Tripping on 4xx errors (client mistakes, not service unhealthiness). Counting connection timeouts as successful because they raised cleanly.

**Scanner signals:** Logic filtering on HTTP status code (5xx only) before recording failures → good practice. `errorThresholdPercentage` setting → rate-based detection.

### 3.3 Fallback Strategies

**Definition:** Behavior when circuit is open and a call is rejected. Common fallbacks: cached response, default value, graceful error, simplified local logic.

**Why it matters:** Without fallback, caller receives raw CB errors propagating upstream. Good fallback turns outage into graceful degradation.

**Implementation patterns:**

```python
def get_product_with_breaker(product_id):
    try:
        return breaker.call(lambda: fetch_product_from_api(product_id))
    except CircuitBreakerOpen:
        return get_stale_cached_product(product_id)
    except Exception as e:
        return get_default_product()
```

```typescript
breaker.fallback((args, error) => {
  log.warn(`Circuit fallback triggered: ${error.message}`);
  return getCachedResponse(args[0]);
});
```

**Common mistakes:** No fallback defined → caller receives raw errors. Fallback returns same default regardless of input. Fallback calls same failing service → recursive failure loop.

**Scanner signals:** `.fallback()`, `def fallback`, `onFallback` → fallback configured. No fallback but CB present → misconfiguration.

### 3.4 Integration with Timeouts and Bulkheads

**Definition:** Circuit breakers pair with per-call timeouts (prevent individual calls from hanging) and bulkhead isolation (prevent one failure consuming all resources).

**Why it matters:** A CB without timeouts cannot fail fast. Without bulkhead isolation, a single failing service can overwhelm the caller.

**Implementation patterns:**

```python
semaphore = asyncio.Semaphore(10)  # Bulkhead

async def call_with_breaker_and_bulkhead(req):
    async with semaphore:
        try:
            return await breaker.call_async(
                lambda: external_api.request(req),
                timeout=3
            )
        except CircuitBreakerOpen:
            return get_fallback_response()
```

**Scanner signals:** `timeout` in CB config → per-call timeout enforced. `Semaphore` or thread pool around CB calls → bulkhead pattern.

### 3.5 Distributed Circuit Breaker Coordination

**Definition:** When multiple service instances call the same downstream service, distributed coordination allows them to share state so the entire fleet fails fast, not just individual instances.

**Why it matters:** Without coordination, 100 instances each needing 5 failures create 500 failures before all circuits open.

**Implementation patterns:**

```go
func (d *DistributedBreaker) IsOpen(serviceKey string) (bool, error) {
    state, err := d.redis.Get(ctx, "circuit:"+serviceKey).Result()
    if err == redis.Nil { return false, nil }
    return state == "open", err
}
```

**Scanner signals:** Shared state store (Redis, ZooKeeper) for CB state → distributed coordination. Each instance has separate CB → per-instance breakers.

### 3.6 Observability and Metrics

**Definition:** Metrics, logs, alerts giving operators visibility into CB behavior and downstream health.

**Why it matters:** Without observability, CBs trip silently and teams don't know why traffic is failing fast.

**Implementation patterns:**

```python
def on_state_change(old_state, new_state, service_name):
    metrics.increment(f"circuit_breaker.transitions.{new_state}", tags={"service": service_name})
    log.info(f"Circuit {service_name}: {old_state} -> {new_state}")

circuit_state = Gauge('circuit_breaker_state', 'State (0=closed, 1=half_open, 2=open)', ['service'])
circuit_rejections_total = Counter('circuit_breaker_rejections_total', 'Calls rejected', ['service'])
```

**Scanner signals:** Metric names `circuit_breaker_state`, `circuit_breaker_trips` → observability in place. Log messages on state transitions → good practice.

## 4. Scanner Signals

### 4.1 Presence Signals

| Signal | Languages | Scanner Pattern | Confidence |
|---------|-----------|-----------------|------------|
| Import of CB library | Any | regex: `import pybreaker\|import opossum\|import resilience4j\|gobreaker\|circuitbreaker` | High |
| State constants CLOSED/OPEN/HALF_OPEN | Any | regex: `CLOSED\|OPEN\|HALF_OPEN\|gobreaker\.StateOpen` | High |
| Failure threshold config | Any | regex: `failureThreshold\|failure_threshold\|errorThresholdPercentage\|consecutive_failures` | High |
| Reset/timeout config | Any | regex: `resetTimeout\|reset_timeout\|sleepWindowInMilliseconds` | High |
| Fallback handler function | Any | regex: `fallback\s*[=:]\|def fallback\|onFallback\|fallbackFn` | High |
| State change listener | Any | regex: `onStateChange\|on_state_change\|on\('open'\|on\('halfOpen'` | High |
| Bulkhead pattern around CB | Any | regex: `Semaphore\|ThreadPoolExecutor` near CB usage | Medium |
| Per-call timeout | Any | regex: `cb\.call\(.*timeout\|requestTimeout\|callTimeout` | High |
| CB metric names | Any | regex: `circuit_breaker_state\|cb_state\|circuit_trips` | High |

### 4.2 Absence Signals

| Signal | Languages | Scanner Pattern | Confidence |
|---------|-----------|-----------------|------------|
| No CB library imports | Any | Absence of CB library patterns in dependencies | High |
| External HTTP calls without error/timeout handling | Any | `requests.get\|http.Get\|axios.get` without try/catch | Medium |
| No fallback for external service calls | Any | External calls without fallback or catch block | Medium |

### 4.3 Misconfiguration Signals

| Signal | Languages | Scanner Pattern | Confidence |
|---------|-----------|-----------------|------------|
| Failure threshold = 1 (trips on first error) | Any | regex: `failureThreshold\s*[=:]\s*1\|failure_threshold\s*=\s*1` | High |
| Reset timeout = 0 (immediate retry) | Any | regex: `resetTimeout\s*[=:]\s*0\|reset_timeout\s*=\s*0` | High |
| No minimum request volume threshold | Any | CB config without `volumeThreshold\|min_requests\|requestVolumeThreshold` | Medium |
| Catching all exceptions including 4xx | Any | `except Exception\|catch (err: any)` without error type filter | Medium |
| No timeout on individual calls | Any | External call without per-call `timeout` | Medium |
| Fallback that re-calls same service | Any | Fallback function calls same external service being protected | High |
| Open-circuit but no alert configured | Any | CB present but no metric/log for state changes | Medium |
| Same CB for all endpoints | Any | Single CB instance protecting multiple endpoints with different SLAs | Medium |

## 5. Anti-Patterns

### Anti-Pattern: Circuit Breaker Without Fallback

**Description:**
```python
breaker = pybreaker.CircuitBreaker(fail_max=5, reset_timeout=30)

@app.route('/api/products/<id>')
def get_product(id):
    return breaker.call(external_api.get_product, id)
    # When open, returns 500 to user
```

**Why it's dangerous:** When circuit opens, app returns raw errors instead of degraded responses. No benefit over letting requests fail.

**Fix:**
```python
@app.route('/api/products/<id>')
def get_product(id):
    try:
        return breaker.call(external_api.get_product, id)
    except pybreaker.CircuitBreakerError:
        cached = cache.get(f"product:{id}")
        return (cached, 200) if cached else ({"error": "Unavailable"}, 503)
```

### Anti-Pattern: Trips on First Error

**Description:**
```python
breaker = pybreaker.CircuitBreaker(fail_max=1)  # Single failure!
```

**Why it's dangerous:** A single transient error trips breaker for entire reset period, converting 1-second blip into 30-second outage.

**Fix:**
```python
breaker = pybreaker.CircuitBreaker(
    fail_max=5,           # 5 consecutive failures
    reset_timeout=30,
    request_volume_threshold=10,
    error_threshold_percentage=50,
)
```

### Anti-Pattern: No Per-Call Timeout

**Description:**
```python
def call_api(req):
    return requests.get(url, json=req)  # May hang indefinitely
breaker.call(call_api, req)
```

**Why it's dangerous:** Without per-call timeout, request can hang for minutes. CB cannot fail fast.

**Fix:**
```python
def call_api(req):
    return requests.get(url, json=req, timeout=3)  # 3-second timeout
breaker.call(call_api, req)
```

### Anti-Pattern: Recursive Fallback

**Description:**
```python
def get_product(id):
    try: return breaker.call(external_api.get_product, id)
    except pybreaker.CircuitBreakerError:
        return external_api.get_product_fallback(id)  # Same failing service!
```

**Why it's dangerous:** Fallback calls same service, bypassing CB protection.

**Fix:**
```python
def get_product(id):
    try: return breaker.call(external_api.get_product, id)
    except pybreaker.CircuitBreakerError:
        return cache.get(f"product:{id}") or DEFAULT_PRODUCT  # Local data only
```

### Anti-Pattern: One Global CB Per Service

**Description:**
```python
service_breaker = pybreaker.CircuitBreaker(fail_max=5)
def get_product(id): return service_breaker.call(api.get_product, id)
def update_user(id, data): return service_breaker.call(api.update_user, id)
def search(query): return service_breaker.call(api.search, query)
```

**Why it's dangerous:** Different endpoints have different SLAs. Failing `/search` trips CB blocking all endpoints.

**Fix:**
```python
product_breaker = pybreaker.CircuitBreaker(fail_max=5, name="get_product")
search_breaker = pybreaker.CircuitBreaker(fail_max=3, name="search")
def get_product(id): return product_breaker.call(api.get_product, id)
def search(query): return search_breaker.call(api.search, query)
```

### Anti-Pattern: Counting Client Errors (4xx) as Service Failures

**Description:**
```python
def call_api(req):
    response = requests.get(url, params=req, timeout=3)
    response.raise_for_status()  # 4xx and 5xx both count
    return response.json()
breaker.call(call_api, req)
```

**Why it's dangerous:** Client errors indicate caller mistakes, not service unhealthiness. Including them causes unnecessary tripping.

**Fix:**
```python
class ServerError(Exception): pass
class ClientError(Exception): pass

def call_api(req):
    response = requests.get(url, params=req, timeout=3)
    if response.status_code >= 500:
        raise ServerError(response.text)
    elif response.status_code >= 400:
        raise ClientError(response.status_code)  # Excluded
    return response.json()

breaker = pybreaker.CircuitBreaker(fail_max=5, exclude=[ClientError])
```

### Anti-Pattern: Synchronous Sleep in Async Context

**Description:**
```python
async def get_data_async(req):
    if circuit_is_open:
        time.sleep(5)  # Blocks event loop!
```

**Why it's dangerous:** Blocking sleep in async function freezes event loop, preventing other requests.

**Fix:**
```python
async def get_data_async(req):
    if circuit_is_open:
        await asyncio.sleep(0.1)  # Non-blocking
        return get_fallback()
```

## 6. Configuration Reference

| Parameter | Type | Default | Recommended | Description |
|-----------|------|---------|-------------|-------------|
| `failureThreshold` | int | 5 | 5–10 | Consecutive failures before opening |
| `requestVolumeThreshold` | int | 10 | 10–20 | Min requests in window before failure rate evaluated |
| `errorThresholdPercentage` | int | 50 | 50–80 | Failure rate % that triggers opening |
| `resetTimeout` | int (seconds) | 60 | 30–60 | Time circuit stays open before half-open |
| `callTimeout` | int (ms) | 1000 | 3000 | Per-call timeout |
| `halfOpenMaxConcurrentCalls` | int | 1 | 3–10 | Test requests in half-open |
| `successThresholdToClose` | int | 2 | 3–5 | Successful probes to fully close |
| `rollingCountWindow` | int (ms) | 10000 | 10000 | Window for failure rate calculation |
| `rollingCountBuckets` | int | 10 | 10 | Buckets within rolling window |
| `slowCallDurationThreshold` | int (ms) | N/A | 5000 | Calls slower than this counted as failures |
| `slowCallRateThreshold` | int | N/A | 50 | Slow call rate % that triggers opening |
| `automaticTransitionFromOpenToHalfOpenEnabled` | bool | false | true | Auto-transition without a call |

## 7. Integration Points

- **Depends on:** Reasonable timeout configuration for protected calls. Without timeouts, CB cannot fail fast.
- **Used by:** Service-to-service HTTP clients, DB connection managers (when DB is degraded), external API integrations (payment gateways, third-party services), message queue consumers.
- **Pairs with retries:** Retries handle transient failures; CB handles prolonged outages. When CB is open, retries should NOT be attempted. Convention: try with retry → retries exhausted → fall back to CB → if open → return fallback.
- **Pairs with bulkheads:** Without bulkheads, even CB doesn't prevent resource exhaustion during brief window before it opens.
- **Interacts with message queues:** When downstream services fail, messages redirected to dead letter queue instead of being lost.

## 8. Observability

| Metric | Tool | Threshold | Action |
|--------|------|-----------|--------|
| Circuit state | Prometheus | Any non-closed >5 min → page | Investigate downstream health |
| State transition rate | Prometheus | Any non-zero → page | Downstream likely degraded |
| Open circuit duration | Prometheus | > 5 min warn, > 15 min page | Slow recovery |
| Call rejection rate | Prometheus | > 10% → warn | High fallback rate |
| Failure rate of protected calls | Prometheus | > 50% → trip | Downstream unhealthy |
| Slow call rate | Prometheus | > 50% slow → trip | Performance degradation |
| Half-open success rate | Prometheus | < 50% → warn | Intermittent failures |
| Fallback invocation rate | Prometheus | > 5% → warn | Users receiving degraded responses |

**Log messages:**
```
INFO: Circuit breaker state CLOSED -> OPEN for service=payment-api (failures=5/5)
INFO: Circuit breaker state OPEN -> HALF_OPEN for service=payment-api after 30s
WARN: Circuit breaker call rejected for service=payment-api (state=OPEN)
ERROR: Protected call failed for service=payment-api error="connection refused"
INFO: Circuit breaker state HALF_OPEN -> CLOSED for service=payment-api
```

**Alerts:** Transitions to OPEN → page. Open > 15 min → page. Call rejection > 10% for 5 min → warn.

## 9. Evolution / Version Tracking

The circuit breaker pattern was popularized by Michael Nygard in "Release It!" (2007). Early implementations were custom Java code tied to specific threading models. From 2007–2015, the pattern saw limited adoption in monolithic Java/.NET applications. From 2015 onward, microservices and polyglot persistence made CBs a first-class concern.

Libraries: Hystrix (2012, Netflix, now maintenance), Resilience4j (2015, Java, modern successor), Polly (.NET), pybreaker/circuitbreaker (Python), gobreaker (Go), opossum (Node.js). Hystrix's dashboard became iconic. Modern best practice: library-provided CBs with timeout configuration and observability.

Emerging patterns: adaptive CBs tuning thresholds based on observed behavior; distributed CBs coordinating across instances via shared state; service mesh sidecars (Istio, Linkerd) enforcing CB at proxy layer.

Deprecated: Hystrix-style wrappers requiring extensive custom config; CBs without fallback; counting 4xx as failures.

## 10. References

- Michael Nygard, "Release It!" (2nd Edition), Stability Patterns: https://pragprog.com/titles/mnee2/release-it-second-edition/
- Resilience4j Circuit Breaker: https://resilience4j.readme.io/docs/circuitbreaker
- sony/gobreaker: https://github.com/sony/gobreaker
- opossum: https://github.com/nodeshift/opossum
- pybreaker: https://github.com/danielfm/pybreaker
- Microsoft Azure — Circuit Breaker Pattern: https://learn.microsoft.com/en-us/azure/architecture/patterns/circuit-breaker
- Martin Fowler — Circuit Breaker: https://martinfowler.com/bliki/CircuitBreaker.html
- Istio Circuit Breaking: https://istio.io/latest/docs/tasks/traffic-management/circuit-breaking/
