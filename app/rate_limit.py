"""
Rate limiting — protects AI endpoints from abuse.

AI endpoints (suggest, predict, generate, chat) are expensive to serve
because each call runs inference on the local Ollama model. Without rate
limiting, a single misbehaving client can saturate the GPU/CPU and block
all other users.

Limits:
  - AI endpoints:   10 requests / minute per IP  (/suggest, /predict, etc.)
  - Data endpoints: 60 requests / minute per IP  (/low-stock, /trends, etc.)
  - Global:        120 requests / minute per IP  (catch-all)

Uses slowapi (a Starlette/FastAPI wrapper around the limits library).
"""

from slowapi import Limiter
from slowapi.util import get_remote_address

# Key function — rate-limit per client IP address.
# In production behind a reverse proxy, ensure the proxy sets
# X-Forwarded-For and that your server trusts it.
limiter = Limiter(key_func=get_remote_address)

# Limit strings — readable shorthand understood by the `limits` library.
AI_RATE_LIMIT = "10/minute"  # inference is expensive
DATA_RATE_LIMIT = "60/minute"  # DB-only reads are cheap
GLOBAL_RATE_LIMIT = "120/minute"  # absolute ceiling per IP
