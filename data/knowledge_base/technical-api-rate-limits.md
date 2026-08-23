# API Rate Limits

Standard plans are limited to 100 requests per minute per API key; Business and above are limited
to 1000 requests per minute. Rate limit responses return HTTP 429 with a Retry-After header. Limits
apply per API key, not per account, so a customer using multiple keys should distribute load
accordingly. Reports of hitting limits far below documented thresholds should be escalated with
the API key ID and a sample of recent request timestamps.
