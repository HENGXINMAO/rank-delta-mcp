"""Optional round trip with the actual Python MCP client."""

import asyncio
import json
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from rank_delta import compare


async def verify():
    root = Path(__file__).resolve().parent
    rows = json.loads((root / "demo.json").read_text(encoding="utf-8"))
    config = StdioServerParameters(
        command=sys.executable, args=[str(root / "server.py")]
    )
    async with stdio_client(config) as (rx, tx), ClientSession(rx, tx) as conn:
        await conn.initialize()
        result = await conn.call_tool("compare_rankings", {"rows": rows, "k": 2})
        assert not result.isError, result
        data = getattr(result, "structuredContent", None) or json.loads(
            result.content[0].text
        )
        assert data == compare(rows, 2)
        print("MCP matches local scores", data["metrics"]["ndcg"])


if __name__ == "__main__":
    asyncio.run(verify())
