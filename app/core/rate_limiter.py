import time
from typing import Dict, Optional, Tuple
from collections import defaultdict, deque
from fastapi import Request, HTTPException
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response


class RateLimitStore:
    """
    In-memory store for rate limiting data.
    In production, consider using Redis for distributed systems.
    """
    
    def __init__(self):
        self._store: Dict[str, deque] = defaultdict(deque)
        self._locks: Dict[str, float] = {}

    def add_request(self, key: str, timestamp: float) -> None:
        """Add a request timestamp to the store."""
        self._store[key].append(timestamp)

    def get_request_count(self, key: str, window_seconds: int) -> int:
        """Get number of requests in the time window."""
        now = time.time()
        cutoff = now - window_seconds
        
        # Remove old entries
        while self._store[key] and self._store[key][0] < cutoff:
            self._store[key].popleft()
            
        return len(self._store[key])

    def is_blocked(self, key: str) -> Tuple[bool, Optional[float]]:
        """Check if key is currently blocked and return remaining time."""
        if key in self._locks:
            remaining = self._locks[key] - time.time()
            if remaining > 0:
                return True, remaining
            else:
                del self._locks[key]
                return False, None
        return False, None

    def block_key(self, key: str, duration_seconds: int) -> None:
        """Block a key for specified duration."""
        self._locks[key] = time.time() + duration_seconds

    def cleanup_old_entries(self, max_age_seconds: int = 3600) -> None:
        """Cleanup entries older than max_age_seconds."""
        cutoff = time.time() - max_age_seconds
        
        # Clean request entries
        keys_to_remove = []
        for key, timestamps in self._store.items():
            while timestamps and timestamps[0] < cutoff:
                timestamps.popleft()
            if not timestamps:
                keys_to_remove.append(key)
        
        for key in keys_to_remove:
            del self._store[key]
        
        # Clean expired blocks
        expired_blocks = [key for key, expiry in self._locks.items() if expiry < time.time()]
        for key in expired_blocks:
            del self._locks[key]


class RateLimitRule:
    """Rate limiting rule configuration."""
    
    def __init__(
        self, 
        requests: int, 
        window_seconds: int, 
        block_duration_seconds: int = 60,
        key_func: Optional[callable] = None
    ):
        self.requests = requests
        self.window_seconds = window_seconds
        self.block_duration_seconds = block_duration_seconds
        self.key_func = key_func or self._default_key_func

    def _default_key_func(self, request: Request) -> str:
        """Default key function using client IP."""
        return f"ip:{request.client.host}"

    def get_key(self, request: Request) -> str:
        """Get the rate limiting key for a request."""
        return self.key_func(request)


class RateLimitMiddleware(BaseHTTPMiddleware):
    """
    Rate limiting middleware for FastAPI applications.
    """
    
    def __init__(self, app, default_rule: Optional[RateLimitRule] = None):
        super().__init__(app)
        self.store = RateLimitStore()
        self.path_rules: Dict[str, RateLimitRule] = {}
        self.default_rule = default_rule or RateLimitRule(
            requests=100, 
            window_seconds=60,
            block_duration_seconds=60
        )

    def add_rate_limit(self, path: str, rule: RateLimitRule) -> None:
        """Add rate limit rule for specific path."""
        self.path_rules[path] = rule

    def get_rule_for_path(self, path: str) -> RateLimitRule:
        """Get rate limit rule for path."""
        # Exact match first
        if path in self.path_rules:
            return self.path_rules[path]
        
        # Check for wildcard matches
        for pattern, rule in self.path_rules.items():
            if pattern.endswith('*') and path.startswith(pattern[:-1]):
                return rule
        
        return self.default_rule

    async def dispatch(self, request: Request, call_next) -> Response:
        """Process request with rate limiting."""
        path = request.url.path
        rule = self.get_rule_for_path(path)
        key = rule.get_key(request)
        
        # Check if currently blocked
        is_blocked, remaining_time = self.store.is_blocked(key)
        if is_blocked:
            raise HTTPException(
                status_code=429,
                detail={
                    "error": "Rate limit exceeded",
                    "retry_after": int(remaining_time) + 1
                }
            )
        
        # Check request count in window
        current_count = self.store.get_request_count(key, rule.window_seconds)
        
        if current_count >= rule.requests:
            # Block the key
            self.store.block_key(key, rule.block_duration_seconds)
            raise HTTPException(
                status_code=429,
                detail={
                    "error": "Rate limit exceeded",
                    "retry_after": rule.block_duration_seconds
                }
            )
        
        # Add current request
        self.store.add_request(key, time.time())
        
        # Process request
        response = await call_next(request)
        
        # Add rate limit headers
        response.headers["X-RateLimit-Limit"] = str(rule.requests)
        response.headers["X-RateLimit-Remaining"] = str(rule.requests - current_count - 1)
        response.headers["X-RateLimit-Reset"] = str(int(time.time() + rule.window_seconds))
        
        return response


# Helper functions for creating common rate limit rules

def create_ip_rate_limit(requests: int, window_seconds: int, block_duration_seconds: int = 60) -> RateLimitRule:
    """Create rate limit rule based on IP address."""
    return RateLimitRule(requests, window_seconds, block_duration_seconds)


def create_user_rate_limit(requests: int, window_seconds: int, block_duration_seconds: int = 60) -> RateLimitRule:
    """Create rate limit rule based on authenticated user."""
    def user_key_func(request: Request) -> str:
        # Try to extract user ID from JWT token
        auth_header = request.headers.get("authorization")
        if auth_header and auth_header.startswith("Bearer "):
            try:
                from app.core.auth_utils import decode_token
                token = auth_header.split(" ")[1]
                payload = decode_token(token)
                if payload and "user_id" in payload:
                    return f"user:{payload['user_id']}"
            except Exception:
                pass
        
        # Fallback to IP if no user found
        return f"ip:{request.client.host}"
    
    return RateLimitRule(requests, window_seconds, block_duration_seconds, user_key_func)


def create_endpoint_rate_limit(requests: int, window_seconds: int, block_duration_seconds: int = 60) -> RateLimitRule:
    """Create rate limit rule based on IP + endpoint combination."""
    def endpoint_key_func(request: Request) -> str:
        return f"ip:{request.client.host}:path:{request.url.path}"
    
    return RateLimitRule(requests, window_seconds, block_duration_seconds, endpoint_key_func)


def configure_rate_limits(app):
    """
    Configure rate limiting rules for the FastAPI application.
    """
    
    # Create rate limit middleware with default rule
    rate_limiter = RateLimitMiddleware(
        app,
        default_rule=create_ip_rate_limit(requests=100, window_seconds=60)  # 100 requests per minute per IP
    )
    
    # Authentication endpoints - stricter limits
    rate_limiter.add_rate_limit(
        "/auth/login", 
        create_ip_rate_limit(requests=5, window_seconds=60, block_duration_seconds=300)  # 5 attempts per minute, 5min block
    )
    
    rate_limiter.add_rate_limit(
        "/auth/refresh", 
        create_ip_rate_limit(requests=10, window_seconds=60)  # 10 refresh attempts per minute
    )
    
    rate_limiter.add_rate_limit(
        "/register", 
        create_ip_rate_limit(requests=3, window_seconds=3600)  # 3 registrations per hour per IP
    )
    
    # User endpoints - moderate limits
    rate_limiter.add_rate_limit(
        "/users*", 
        create_user_rate_limit(requests=50, window_seconds=60)  # 50 requests per minute per user
    )
    
    # Admin endpoints - more permissive for authenticated admins
    rate_limiter.add_rate_limit(
        "/admin*", 
        create_user_rate_limit(requests=200, window_seconds=60)  # 200 requests per minute per admin
    )
    
    # Health check - very permissive
    rate_limiter.add_rate_limit(
        "/health*", 
        create_ip_rate_limit(requests=1000, window_seconds=60)  # 1000 requests per minute
    )
    
    return rate_limiter
