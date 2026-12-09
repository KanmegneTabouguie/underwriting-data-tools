# MISSION-003 · Resilient upstream reads

Story 3.2 gives Epic 2 adapters one asynchronous GET operation. Create one
ResilientHttpClient per application session so calls to the same host share
breaker history. The caller owns and closes the httpx.AsyncClient.
