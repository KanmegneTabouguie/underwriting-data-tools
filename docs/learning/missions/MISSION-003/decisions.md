# Decisions

- A failed logical call counts once after two retries. The default breaker opens
  after three consecutive failed calls and admits one probe after 30 seconds.
- A 4xx response establishes reachability and returns a typed error immediately.
- Adapters opt into caching with a positive TTL in seconds. Supply the dataset
  version for versioned lookups. Cache keys hash the request identity.
- Synchronous Redis operations run in worker threads so network waits leave the
  event loop available. Each logical call produces one span across all attempts.
