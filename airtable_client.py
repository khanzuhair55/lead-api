"""The one way to build an Airtable client in this repo: `make_api()`.

Do not construct `pyairtable.Api(...)` directly, and do not "simplify" this back to
`Api(token, timeout=...)`. pyairtable 3.4.0 accepts a `timeout` argument, stores it on
`self.timeout`, and then never uses it: `Api.request()` calls `self.session.request()`
without passing it on. Every request therefore runs with no timeout at all, and a
connection Airtable accepts and never answers blocks the process forever.

That is not hypothetical. The 2026-09-01 fix (FIXES.md) added `timeout=(10, 30)` to
exactly guard against this, and it was a no-op. On 2026-10-13 the 02:00 nightly sync
sat in an Awards `batch_upsert` for 8.5 hours waiting on a status line that never came.

`make_api()` wraps the session's `request` so every call carries the timeout unless the
caller passes its own. It wraps rather than mounting a new HTTPAdapter because
pyairtable's default session already mounts a retrying adapter (total=5, retries read
errors), and replacing it would silently drop the retries. With both in place a stalled
request times out, is retried a few times, and then raises loudly.
"""

from __future__ import annotations

from typing import Any

from pyairtable import Api

# (connect, read) seconds. Read is per socket read, not per request, so a slow but
# progressing response is unaffected; only a silent stall trips it.
DEFAULT_TIMEOUT = (10, 30)


def make_api(token: str, timeout: tuple[float, float] = DEFAULT_TIMEOUT, **kwargs: Any) -> Api:
    """A pyairtable `Api` whose requests actually honour `timeout`."""
    api = Api(token, timeout=timeout, **kwargs)
    original = api.session.request

    def request_with_timeout(*args: Any, **kw: Any):
        kw.setdefault("timeout", timeout)
        return original(*args, **kw)

    api.session.request = request_with_timeout  # type: ignore[method-assign]
    return api
