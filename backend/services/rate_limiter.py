import json
import logging
import threading
import time
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

try:
    import redis
    REDIS_AVAILABLE = True
except ImportError:
    REDIS_AVAILABLE = False

try:
    from backend.core.config import get_settings
except ImportError:
    from core.config import get_settings

logger = logging.getLogger(__name__)


class InMemoryRateLimiter:
    """Thread-safe in-memory rate limiter and ban store fallback when Redis is offline."""

    def __init__(self):
        self._lock = threading.RLock()
        self._bans: Dict[str, Dict[str, Any]] = {}
        self._sec_windows: Dict[str, List[float]] = {}
        self._min_windows: Dict[str, List[float]] = {}
        self._eval_sec_windows: Dict[str, List[float]] = {}

    def is_banned(self, client_id: str) -> Tuple[bool, Optional[Dict[str, Any]]]:
        now = time.time()
        with self._lock:
            ban_info = self._bans.get(client_id)
            if not ban_info:
                return False, None

            banned_until = ban_info.get("banned_until_ts", 0)
            remaining_seconds = int(banned_until - now)
            if remaining_seconds <= 0:
                # Ban expired, clean up
                del self._bans[client_id]
                return False, None

            return True, {
                "banned": True,
                "reason": ban_info.get("reason", "Rate limit exceeded"),
                "retry_after_seconds": remaining_seconds,
                "ban_duration_minutes": ban_info.get("duration_minutes", 30),
                "banned_until": ban_info.get("banned_until_iso"),
            }

    def ban_client(self, client_id: str, duration_seconds: int, reason: str) -> Dict[str, Any]:
        now = time.time()
        banned_until_ts = now + duration_seconds
        banned_until_iso = datetime.fromtimestamp(banned_until_ts, tz=timezone.utc).isoformat()
        duration_minutes = duration_seconds // 60

        ban_data = {
            "client_id": client_id,
            "reason": reason,
            "duration_seconds": duration_seconds,
            "duration_minutes": duration_minutes,
            "banned_at_ts": now,
            "banned_until_ts": banned_until_ts,
            "banned_until_iso": banned_until_iso,
        }

        with self._lock:
            self._bans[client_id] = ban_data
            # Clear request windows on ban
            self._sec_windows.pop(client_id, None)
            self._min_windows.pop(client_id, None)
            self._eval_sec_windows.pop(client_id, None)

        return ban_data

    def record_and_check(
        self,
        client_id: str,
        limit_sec: int,
        ban_sec_duration: int,
        limit_min: int,
        ban_min_duration: int,
        is_eval_run: bool = False,
        eval_limit_sec: int = 1,
        eval_ban_duration: int = 3000,
    ) -> Tuple[bool, Optional[Dict[str, Any]]]:
        banned, ban_details = self.is_banned(client_id)
        if banned:
            return False, ban_details

        now = time.time()
        with self._lock:
            # 1. Endpoint-Specific: /eval/run rate limiting (1 req/sec -> 50 min ban)
            if is_eval_run:
                eval_timestamps = self._eval_sec_windows.setdefault(client_id, [])
                cutoff_eval = now - 1.0
                eval_timestamps = [t for t in eval_timestamps if t > cutoff_eval]
                eval_timestamps.append(now)
                self._eval_sec_windows[client_id] = eval_timestamps

                if len(eval_timestamps) > eval_limit_sec:
                    # Exceeded 1 req/sec on /eval/run -> Ban for 50 minutes (3000s)
                    reason = f"Exceeded rate limit of {eval_limit_sec} req/sec on /eval/run endpoint (blocked for {eval_ban_duration // 60} minutes)"
                    logger.warning(f"🚨 [RATE LIMIT] Banning {client_id} for {eval_ban_duration // 60} mins: {reason}")
                    ban_data = self.ban_client(client_id, eval_ban_duration, reason)
                    return False, {
                        "banned": True,
                        "reason": reason,
                        "retry_after_seconds": eval_ban_duration,
                        "ban_duration_minutes": eval_ban_duration // 60,
                        "banned_until": ban_data["banned_until_iso"],
                    }

            # 2. General 1-second sliding window
            sec_timestamps = self._sec_windows.setdefault(client_id, [])
            cutoff_sec = now - 1.0
            sec_timestamps = [t for t in sec_timestamps if t > cutoff_sec]
            sec_timestamps.append(now)
            self._sec_windows[client_id] = sec_timestamps

            if len(sec_timestamps) > limit_sec:
                # Exceeded 5 req/sec -> Ban for 30 minutes (1800s)
                reason = f"Exceeded rate limit of {limit_sec} req/sec (hit {len(sec_timestamps)} req/sec)"
                logger.warning(f"🚨 [RATE LIMIT] Banning {client_id} for 30 mins: {reason}")
                ban_data = self.ban_client(client_id, ban_sec_duration, reason)
                return False, {
                    "banned": True,
                    "reason": reason,
                    "retry_after_seconds": ban_sec_duration,
                    "ban_duration_minutes": ban_sec_duration // 60,
                    "banned_until": ban_data["banned_until_iso"],
                }

            # 3. General 60-second sliding window
            min_timestamps = self._min_windows.setdefault(client_id, [])
            cutoff_min = now - 60.0
            min_timestamps = [t for t in min_timestamps if t > cutoff_min]
            min_timestamps.append(now)
            self._min_windows[client_id] = min_timestamps

            if len(min_timestamps) > limit_min:
                # Exceeded 250 req/min -> Ban for 40 minutes (2400s)
                reason = f"Exceeded rate limit of {limit_min} req/min (hit {len(min_timestamps)} req/min)"
                logger.warning(f"🚨 [RATE LIMIT] Banning {client_id} for 40 mins: {reason}")
                ban_data = self.ban_client(client_id, ban_min_duration, reason)
                return False, {
                    "banned": True,
                    "reason": reason,
                    "retry_after_seconds": ban_min_duration,
                    "ban_duration_minutes": ban_min_duration // 60,
                    "banned_until": ban_data["banned_until_iso"],
                }

        return True, None

    def unban(self, client_id: str) -> bool:
        with self._lock:
            if client_id in self._bans:
                del self._bans[client_id]
                return True
        return False

    def get_stats(self, client_id: str) -> Dict[str, Any]:
        now = time.time()
        with self._lock:
            sec_count = len([t for t in self._sec_windows.get(client_id, []) if t > now - 1.0])
            min_count = len([t for t in self._min_windows.get(client_id, []) if t > now - 60.0])
            banned = client_id in self._bans
            ban_info = self._bans.get(client_id)
            remaining_ttl = int(ban_info["banned_until_ts"] - now) if (ban_info and banned) else 0

        return {
            "backend": "in-memory (fallback)",
            "client_id": client_id,
            "requests_last_1s": sec_count,
            "requests_last_60s": min_count,
            "is_banned": banned and remaining_ttl > 0,
            "ban_remaining_seconds": max(0, remaining_ttl),
        }


class RedisRateLimiter:
    """
    Distributed Redis-backed Rate Limiter & Ban Manager with TTL enforcement.
    
    Rules:
    - Rule 1: Max 5 req/sec -> If exceeded, client is banned for 30 minutes (1800s).
    - Rule 2: Max 250 req/min -> If exceeded, client is banned for 40 minutes (2400s).
    - When TTL expires in Redis, key is automatically evicted and client is unbanned.
    """

    def __init__(self, redis_url: Optional[str] = None):
        self.settings = get_settings()
        self.redis_url = redis_url or self.settings.get_redis_url()
        self._redis_client: Optional["redis.Redis"] = None
        self._last_connect_attempt: float = 0.0
        self._connect_retry_interval: float = 5.0
        self._fallback = InMemoryRateLimiter()
        self._connect_redis()

    def _connect_redis(self) -> bool:
        if not REDIS_AVAILABLE:
            return False
        now = time.time()
        if now - self._last_connect_attempt < self._connect_retry_interval:
            return False
        self._last_connect_attempt = now

        try:
            client = redis.from_url(
                self.redis_url,
                decode_responses=True,
                socket_timeout=0.2,
                socket_connect_timeout=0.2,
            )
            client.ping()
            self._redis_client = client
            logger.info(f"✅ Connected to Redis rate-limiting store at {self.redis_url}")
            return True
        except Exception as exc:
            logger.warning(f"⚠️ Redis unavailable at {self.redis_url} ({exc}). Using in-memory fallback rate limiter.")
            self._redis_client = None
            return False

    def is_connected(self) -> bool:
        if not self._redis_client:
            return self._connect_redis()
        return True

    def check_rate_limit(self, client_id: str, path: str = "") -> Tuple[bool, Optional[Dict[str, Any]]]:
        """
        Check if request from client_id is allowed.
        Supports endpoint-specific rate limiting (e.g. /eval/run: 1 req/sec -> 50 min ban).
        Returns:
            (is_allowed, ban_details)
        """
        if not self.settings.is_rate_limiting_enabled():
            return True, None

        is_eval = path in ("/eval/run", "/eval/run/") or path.startswith("/eval/run")

        if not self.is_connected():
            return self._fallback.record_and_check(
                client_id=client_id,
                limit_sec=self.settings.RATE_LIMIT_PER_SEC,
                ban_sec_duration=self.settings.BAN_DURATION_SEC_VIOLATION,
                limit_min=self.settings.RATE_LIMIT_PER_MIN,
                ban_min_duration=self.settings.BAN_DURATION_MIN_VIOLATION,
                is_eval_run=is_eval,
                eval_limit_sec=self.settings.RATE_LIMIT_EVAL_RUN_PER_SEC,
                eval_ban_duration=self.settings.BAN_DURATION_EVAL_RUN_VIOLATION,
            )

        r = self._redis_client
        ban_key = f"rate_limit:ban:{client_id}"

        try:
            # 1. Check if currently banned
            ttl = r.ttl(ban_key)
            if ttl > 0:
                raw_ban = r.get(ban_key)
                ban_meta = json.loads(raw_ban) if raw_ban else {}
                return False, {
                    "banned": True,
                    "reason": ban_meta.get("reason", "Rate limit exceeded"),
                    "retry_after_seconds": ttl,
                    "ban_duration_minutes": ban_meta.get("duration_minutes", 30),
                    "banned_until": ban_meta.get("banned_until_iso"),
                }

            now = time.time()

            # 2. Endpoint-Specific Check: /eval/run (1 req/sec -> 50 min ban)
            if is_eval:
                eval_sec_key = f"rate_limit:eval_run:sec:{client_id}"
                pipe = r.pipeline(transaction=True)
                pipe.zremrangebyscore(eval_sec_key, 0, now - 1.0)
                pipe.zadd(eval_sec_key, {f"{now}": now})
                pipe.zcard(eval_sec_key)
                pipe.expire(eval_sec_key, 3)
                _, _, eval_sec_count, _ = pipe.execute()

                if eval_sec_count > self.settings.RATE_LIMIT_EVAL_RUN_PER_SEC:
                    duration = self.settings.BAN_DURATION_EVAL_RUN_VIOLATION
                    reason = f"Exceeded rate limit of {self.settings.RATE_LIMIT_EVAL_RUN_PER_SEC} req/sec on /eval/run endpoint (blocked for {duration // 60} minutes)"
                    logger.warning(f"🚨 [REDIS RATE LIMIT] Banning {client_id} for {duration // 60} mins: {reason}")
                    ban_data = self._ban_in_redis(client_id, duration, reason)
                    return False, {
                        "banned": True,
                        "reason": reason,
                        "retry_after_seconds": duration,
                        "ban_duration_minutes": duration // 60,
                        "banned_until": ban_data["banned_until_iso"],
                    }

            # 3. General 1-second sliding window via Redis Sorted Set
            sec_key = f"rate_limit:sec:{client_id}"
            pipe = r.pipeline(transaction=True)
            pipe.zremrangebyscore(sec_key, 0, now - 1.0)
            pipe.zadd(sec_key, {f"{now}": now})
            pipe.zcard(sec_key)
            pipe.expire(sec_key, 3)
            _, _, sec_count, _ = pipe.execute()

            if sec_count > self.settings.RATE_LIMIT_PER_SEC:
                # Exceeded 5 req/sec -> Ban for 30 minutes (1800s)
                duration = self.settings.BAN_DURATION_SEC_VIOLATION
                reason = f"Exceeded rate limit of {self.settings.RATE_LIMIT_PER_SEC} req/sec (burst: {sec_count} req/sec)"
                logger.warning(f"🚨 [REDIS RATE LIMIT] Banning {client_id} for 30 mins: {reason}")
                ban_data = self._ban_in_redis(client_id, duration, reason)
                return False, {
                    "banned": True,
                    "reason": reason,
                    "retry_after_seconds": duration,
                    "ban_duration_minutes": duration // 60,
                    "banned_until": ban_data["banned_until_iso"],
                }

            # 4. General 60-second sliding window via Redis Sorted Set
            min_key = f"rate_limit:min:{client_id}"
            pipe = r.pipeline(transaction=True)
            pipe.zremrangebyscore(min_key, 0, now - 60.0)
            pipe.zadd(min_key, {f"{now}": now})
            pipe.zcard(min_key)
            pipe.expire(min_key, 70)
            _, _, min_count, _ = pipe.execute()

            if min_count > self.settings.RATE_LIMIT_PER_MIN:
                # Exceeded 250 req/min -> Ban for 40 minutes (2400s)
                duration = self.settings.BAN_DURATION_MIN_VIOLATION
                reason = f"Exceeded rate limit of {self.settings.RATE_LIMIT_PER_MIN} req/min (traffic: {min_count} req/min)"
                logger.warning(f"🚨 [REDIS RATE LIMIT] Banning {client_id} for 40 mins: {reason}")
                ban_data = self._ban_in_redis(client_id, duration, reason)
                return False, {
                    "banned": True,
                    "reason": reason,
                    "retry_after_seconds": duration,
                    "ban_duration_minutes": duration // 60,
                    "banned_until": ban_data["banned_until_iso"],
                }

            return True, None

        except Exception as exc:
            logger.warning(f"Redis rate limit check error ({exc}). Falling back to in-memory limiter.")
            return self._fallback.record_and_check(
                client_id=client_id,
                limit_sec=self.settings.RATE_LIMIT_PER_SEC,
                ban_sec_duration=self.settings.BAN_DURATION_SEC_VIOLATION,
                limit_min=self.settings.RATE_LIMIT_PER_MIN,
                ban_min_duration=self.settings.BAN_DURATION_MIN_VIOLATION,
                is_eval_run=is_eval,
                eval_limit_sec=self.settings.RATE_LIMIT_EVAL_RUN_PER_SEC,
                eval_ban_duration=self.settings.BAN_DURATION_EVAL_RUN_VIOLATION,
            )

    def _ban_in_redis(self, client_id: str, duration_seconds: int, reason: str) -> Dict[str, Any]:
        now = time.time()
        banned_until_ts = now + duration_seconds
        banned_until_iso = datetime.fromtimestamp(banned_until_ts, tz=timezone.utc).isoformat()
        duration_minutes = duration_seconds // 60

        ban_payload = {
            "client_id": client_id,
            "reason": reason,
            "duration_seconds": duration_seconds,
            "duration_minutes": duration_minutes,
            "banned_at_ts": now,
            "banned_until_ts": banned_until_ts,
            "banned_until_iso": banned_until_iso,
        }

        ban_key = f"rate_limit:ban:{client_id}"
        pipe = self._redis_client.pipeline(transaction=True)
        pipe.set(ban_key, json.dumps(ban_payload), ex=duration_seconds)
        pipe.delete(f"rate_limit:sec:{client_id}")
        pipe.delete(f"rate_limit:min:{client_id}")
        pipe.delete(f"rate_limit:eval_run:sec:{client_id}")
        pipe.execute()

        return ban_payload

    def unban(self, client_id: str) -> bool:
        if self.is_connected():
            pipe = self._redis_client.pipeline(transaction=True)
            pipe.delete(f"rate_limit:ban:{client_id}")
            pipe.delete(f"rate_limit:sec:{client_id}")
            pipe.delete(f"rate_limit:min:{client_id}")
            pipe.delete(f"rate_limit:eval_run:sec:{client_id}")
            results = pipe.execute()
            self._fallback.unban(client_id)
            return bool(results[0])
        return self._fallback.unban(client_id)

    def get_status(self, client_id: str) -> Dict[str, Any]:
        if not self.is_connected():
            stats = self._fallback.get_stats(client_id)
            stats["limits"] = {
                "rule_1_per_sec": self.settings.RATE_LIMIT_PER_SEC,
                "rule_1_ban_duration_mins": self.settings.BAN_DURATION_SEC_VIOLATION // 60,
                "rule_2_per_min": self.settings.RATE_LIMIT_PER_MIN,
                "rule_2_ban_duration_mins": self.settings.BAN_DURATION_MIN_VIOLATION // 60,
                "rule_eval_run_per_sec": self.settings.RATE_LIMIT_EVAL_RUN_PER_SEC,
                "rule_eval_run_ban_duration_mins": self.settings.BAN_DURATION_EVAL_RUN_VIOLATION // 60,
            }
            return stats

        try:
            r = self._redis_client
            now = time.time()
            ban_key = f"rate_limit:ban:{client_id}"
            ttl = r.ttl(ban_key)
            is_banned = ttl > 0

            sec_key = f"rate_limit:sec:{client_id}"
            sec_count = r.zcount(sec_key, now - 1.0, "+inf")

            min_key = f"rate_limit:min:{client_id}"
            min_count = r.zcount(min_key, now - 60.0, "+inf")

            return {
                "backend": "redis",
                "redis_url": self.redis_url,
                "client_id": client_id,
                "requests_last_1s": sec_count,
                "requests_last_60s": min_count,
                "is_banned": is_banned,
                "ban_remaining_seconds": max(0, ttl),
                "limits": {
                    "rule_1_per_sec": self.settings.RATE_LIMIT_PER_SEC,
                    "rule_1_ban_duration_mins": self.settings.BAN_DURATION_SEC_VIOLATION // 60,
                    "rule_2_per_min": self.settings.RATE_LIMIT_PER_MIN,
                    "rule_2_ban_duration_mins": self.settings.BAN_DURATION_MIN_VIOLATION // 60,
                    "rule_eval_run_per_sec": self.settings.RATE_LIMIT_EVAL_RUN_PER_SEC,
                    "rule_eval_run_ban_duration_mins": self.settings.BAN_DURATION_EVAL_RUN_VIOLATION // 60,
                },
            }
        except Exception:
            stats = self._fallback.get_stats(client_id)
            stats["limits"] = {
                "rule_1_per_sec": self.settings.RATE_LIMIT_PER_SEC,
                "rule_1_ban_duration_mins": self.settings.BAN_DURATION_SEC_VIOLATION // 60,
                "rule_2_per_min": self.settings.RATE_LIMIT_PER_MIN,
                "rule_2_ban_duration_mins": self.settings.BAN_DURATION_MIN_VIOLATION // 60,
                "rule_eval_run_per_sec": self.settings.RATE_LIMIT_EVAL_RUN_PER_SEC,
                "rule_eval_run_ban_duration_mins": self.settings.BAN_DURATION_EVAL_RUN_VIOLATION // 60,
            }
            return stats


_rate_limiter_instance: Optional[RedisRateLimiter] = None


def get_rate_limiter() -> RedisRateLimiter:
    """Singleton getter for the global Rate Limiter."""
    global _rate_limiter_instance
    if _rate_limiter_instance is None:
        _rate_limiter_instance = RedisRateLimiter()
    return _rate_limiter_instance
