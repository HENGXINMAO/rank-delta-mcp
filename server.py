"""Run via stdio. The caller passes rankings, never a local filesystem path."""

from mcp.server.fastmcp import FastMCP
from rank_delta import compare

app = FastMCP("Rank Delta")
app.tool(name="compare_rankings")(compare)

if __name__ == "__main__":
    app.run(transport="stdio")
