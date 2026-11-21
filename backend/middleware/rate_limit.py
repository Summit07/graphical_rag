import logging
from typing import Set
from fastapi import Request, Response
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint

try:
    from backend.services.rate_limiter import get_rate_limiter
except ImportError:
    from services.rate_limiter import get_rate_limiter

logger = logging.getLogger(__name__)

# Paths that bypass rate limiting (documentation, OpenAPI specs, static assets, health probes)
EXCLUDED_PATHS: Set[str] = {
    "/docs",
    "/redoc",
    "/openapi.json",
    "/favicon.ico",
    "/health",
}


def get_client_ip(request: Request) -> str:
    """Extract real client IP supporting proxies, Cloudflare, load balancers, and Docker network."""
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        client_ip = forwarded.split(",")[0].strip()
        if client_ip:
            return client_ip

    cf_connecting_ip = request.headers.get("cf-connecting-ip")
    if cf_connecting_ip:
        return cf_connecting_ip.strip()

    real_ip = request.headers.get("x-real-ip")
    if real_ip:
        return real_ip.strip()

    if request.client and request.client.host:
        return request.client.host

    return "127.0.0.1"


class RateLimitMiddleware(BaseHTTPMiddleware):
    """
    FastAPI Middleware enforcing Redis-backed rate limits and temporary bans:
    - Endpoint /eval/run: 1 request/sec limit -> 50 minutes ban (3000s TTL).
    - Global burst: 5 requests/sec limit -> 30 minutes ban (1800s TTL).
    - Global traffic: 250 requests/min limit -> 40 minutes ban (2400s TTL).
    - Auto-unban when TTL expires in Redis.
    """

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        path = request.url.path

        # Skip excluded endpoints
        if path in EXCLUDED_PATHS or path.startswith("/static"):
            return await call_next(request)

        client_ip = get_client_ip(request)
        rate_limiter = get_rate_limiter()

        allowed, ban_details = rate_limiter.check_rate_limit(client_ip, path=path)

        is_eval_run = path in ("/eval/run", "/eval/run/") or path.startswith("/eval/run")
        limit_second_header = "1" if is_eval_run else "5"

        if not allowed and ban_details:
            retry_after = str(ban_details.get("retry_after_seconds", 1800))
            return JSONResponse(
                status_code=429,
                content={
                    "error": "Rate limit exceeded. Client is temporarily banned.",
                    "detail": "You have exceeded the API rate limit and your IP has been temporarily restricted.",
                    "reason": ban_details.get("reason"),
                    "ban_duration_minutes": ban_details.get("ban_duration_minutes"),
                    "retry_after_seconds": ban_details.get("retry_after_seconds"),
                    "banned_until": ban_details.get("banned_until"),
                    "client_ip": client_ip,
                },
                headers={
                    "Retry-After": retry_after,
                    "X-RateLimit-Banned": "true",
                    "X-RateLimit-Limit-Second": limit_second_header,
                    "X-RateLimit-Limit-Minute": "250",
                    "X-RateLimit-Retry-After": retry_after,
                },
            )

        response = await call_next(request)

        # Attach rate limit advisory headers to successful responses
        response.headers["X-RateLimit-Limit-Second"] = limit_second_header
        response.headers["X-RateLimit-Limit-Minute"] = "250"
        return response
