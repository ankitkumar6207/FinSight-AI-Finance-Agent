import redis

from app.core.config import settings

LOCK_SECONDS = 15 * 60

redis_client = redis.Redis.from_url(settings.redis_url, socket_connect_timeout=2)


def start_sync(user_id):
    # nx=True means: save the note only if it is not there yet.
    # ex removes the note after 15 minutes, in case the program stops in the middle
    try:
        return bool(redis_client.set(f"sync:{user_id}", "running", nx=True, ex=LOCK_SECONDS))
    except redis.RedisError:
        # Without Redis there is no auto-sync, so Sync now can still work
        print("Redis is not reachable")
        return True


def finish_sync(user_id):
    try:
        redis_client.delete(f"sync:{user_id}")
    except redis.RedisError:
        print("Redis is not reachable")