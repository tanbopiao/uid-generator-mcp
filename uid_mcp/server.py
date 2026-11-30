"""MCP server exposing unique-ID issuing tools (stdio transport).

Lineage: baidu/uid-generator (Apache-2.0) preserved by tanbopiao; this
server re-uses its snowflake ideas as a standalone Python service.
"""
from __future__ import annotations

import os

from mcp.server.fastmcp import FastMCP

from .snowflake import ClockRollbackError, IdGenerator, MAX_WORKER, decode_id

mcp = FastMCP("uid-generator-mcp")

_state_dir = os.environ.get("UID_MCP_STATE_DIR") or os.path.dirname(
    os.path.dirname(os.path.abspath(__file__))
)
_generator = IdGenerator(state_dir=_state_dir)


@mcp.tool()
def issue_id() -> dict:
    """Issue one globally unique 64-bit ID (snowflake layout)."""
    try:
        value = _generator.next_id()
    except ClockRollbackError as e:
        return {"error": str(e)}
    info = decode_id(value)
    return {"id": value, "worker_id": info["worker_id"], "iso_time": info["iso_time"]}


@mcp.tool()
def issue_batch(count: int = 10) -> dict:
    """Issue a batch of unique IDs (1-1000), strictly increasing in issue order."""
    try:
        values = _generator.next_ids(max(1, min(count, 1000)))
    except ClockRollbackError as e:
        return {"error": str(e)}
    return {"ids": values, "count": len(values)}


@mcp.tool()
def decode(id_value: int) -> dict:
    """Decode a 64-bit ID into timestamp, worker id and sequence fields."""
    try:
        return decode_id(id_value)
    except ValueError as e:
        return {"error": str(e)}


@mcp.tool()
def worker_info() -> dict:
    """Show the current worker id and bit layout of this generator."""
    return {
        "worker_id": _generator.worker_id,
        "max_worker_id": MAX_WORKER,
        "layout": "sign(1) | timestamp(41, ms since 2026-01-01) | worker(10) | sequence(12)",
        "throughput": "4096 IDs per ms per worker",
    }


def run() -> None:
    mcp.run()


if __name__ == "__main__":
    run()
