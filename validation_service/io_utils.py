from __future__ import annotations

import contextlib
from typing import BinaryIO, Iterator

import fsspec
import httpx


@contextlib.contextmanager
def open_remote_file(url: str) -> Iterator[BinaryIO]:
    """Open a remote object via HTTP/S using fsspec (supports range reads for Parquet)."""
    with fsspec.open(url, "rb") as handle:
        yield handle


@contextlib.contextmanager
def fetch_remote_prefix(url: str, max_bytes: int) -> Iterator[bytes]:
    """Fetch only the first N bytes (e.g. CSV header sniffing)."""
    headers = {"Range": f"bytes=0-{max_bytes - 1}"}
    with httpx.Client(follow_redirects=True, timeout=60.0) as client:
        response = client.get(url, headers=headers)
        response.raise_for_status()
        yield response.content
