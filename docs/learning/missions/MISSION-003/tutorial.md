# Trace one call

Inside an async function, with a shared client and a configured upstream URL:

```python
response = await client.get(url, {"q": address}, tool="geocode", timeout=5, ttl=60)
payload = response.json()
```

On a miss, a 503 followed by a 200 incurs one backoff. The client stores the
successful response. Repeating the lookup during its TTL skips the upstream
and records a second span with `cache_hit=true`.
