"""Local assurance for the unit-test boundary. No network connection is needed."""
import asyncio
from unittest.mock import patch

import httpx
import pytest


def test_non_local_http_stops_before_transport():
    # .invalid is reserved. Mock the underlying pool so this test is safe even
    # if the higher-level test isolation fixture is accidentally removed.
    with httpx.Client(trust_env=False) as client:
        with patch("httpcore.ConnectionPool.handle_request") as send:
            with pytest.raises(httpx.ConnectError, match="Remote HTTP disabled"):
                client.get("https://unit-test.invalid/")
            send.assert_not_called()

    async def verify_async():
        async with httpx.AsyncClient(trust_env=False) as client:
            with patch("httpcore.AsyncConnectionPool.handle_async_request") as send:
                with pytest.raises(httpx.ConnectError, match="Remote HTTP disabled"):
                    await client.get("https://unit-test.invalid/")
                send.assert_not_called()

    asyncio.run(verify_async())
