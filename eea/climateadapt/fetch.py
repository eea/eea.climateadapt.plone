"""Outbound HTTP with a mandatory timeout, a TTL cache and stale-if-error.

Every external call in this package should go through here. The default timeout
is the reason this module exists: the code it replaced called
``urllib.request.urlopen()`` and ``requests.get()`` with **no timeout at all**,
so one slow upstream parked waitress worker threads indefinitely. The task queue
filled up (``WARNING [waitress.queue] Task queue depth is 22``), the
application-level ``/ok`` probe started timing out behind it, and kubelet
SIGKILLed otherwise healthy pods.

The cache is the second reason. ``@missionsignatoryprofile`` fetched **17**
discodata reports per request, each ``SELECT TOP 10000 *``, on every single
page view. Those reports are template text that changes a few times a year.

Environment knobs (all seconds):

``HTTP_TIMEOUT``        connect+read timeout, default 10
``HTTP_CACHE_TTL``      how long a cached body is served without revalidating,
                        default 300; pass ``cache_ttl=0`` to always revalidate
``HTTP_STALE_TTL``      how long a stale body may be served when the upstream
                        fails, default 86400; pass ``stale_ttl=0`` to disable
"""

import json
import logging
import os
import threading
import time
import urllib.error
import urllib.request

logger = logging.getLogger("eea.climateadapt")

DEFAULT_TIMEOUT = int(os.environ.get("HTTP_TIMEOUT", "10"))
DEFAULT_CACHE_TTL = int(os.environ.get("HTTP_CACHE_TTL", "300"))
DEFAULT_STALE_TTL = int(os.environ.get("HTTP_STALE_TTL", "86400"))

# url -> (fetched_at, body)
_cache = {}
# url -> lock, so N concurrent misses fetch once instead of N times
_locks = {}
_guard = threading.Lock()


def _lock_for(url):
    with _guard:
        lock = _locks.get(url)
        if lock is None:
            lock = threading.Lock()
            _locks[url] = lock
        return lock


def _cached(url, max_age):
    entry = _cache.get(url)
    if entry is None:
        return None
    fetched_at, body = entry
    if time.time() - fetched_at <= max_age:
        return body
    return None


def clear_cache():
    """Drop every cached body. Used by tests and by the admin reload views."""
    with _guard:
        _cache.clear()


def fetch(
    url,
    timeout=None,
    cache_ttl=None,
    stale_ttl=None,
    context=None,
    headers=None,
):
    """Return the response body as bytes, or None if it could not be fetched.

    A cached body inside ``cache_ttl`` is returned without touching the network.
    On failure the last good body is returned if it is younger than
    ``stale_ttl`` - degraded content beats an empty page and a parked thread.
    """

    timeout = DEFAULT_TIMEOUT if timeout is None else timeout
    cache_ttl = DEFAULT_CACHE_TTL if cache_ttl is None else cache_ttl
    stale_ttl = DEFAULT_STALE_TTL if stale_ttl is None else stale_ttl

    body = _cached(url, cache_ttl)
    if body is not None:
        return body

    with _lock_for(url):
        # Another thread may have filled the cache while we waited.
        body = _cached(url, cache_ttl)
        if body is not None:
            return body

        request = urllib.request.Request(url, headers=headers or {})
        try:
            with urllib.request.urlopen(request, timeout=timeout, context=context) as r:
                body = r.read()
        except Exception as e:
            stale = _cached(url, stale_ttl)
            if stale is not None:
                age = int(time.time() - _cache[url][0])
                logger.warning(
                    "[HTTP] %s failed (%s); serving %s bytes cached %ss ago",
                    url,
                    e,
                    len(stale),
                    age,
                )
                return stale
            logger.error("[HTTP] %s failed and nothing cached to serve: %s", url, e)
            return None

        _cache[url] = (time.time(), body)
        return body


def fetch_json(
    url,
    timeout=None,
    cache_ttl=None,
    stale_ttl=None,
    context=None,
    headers=None,
    object_pairs_hook=None,
):
    """``fetch`` + ``json.loads``. Returns None when there is nothing to serve."""

    body = fetch(
        url,
        timeout=timeout,
        cache_ttl=cache_ttl,
        stale_ttl=stale_ttl,
        context=context,
        headers=headers,
    )
    if body is None:
        return None
    try:
        return json.loads(body, object_pairs_hook=object_pairs_hook)
    except ValueError as e:
        logger.error("[HTTP] %s returned body that is not JSON: %s", url, e)
        return None
