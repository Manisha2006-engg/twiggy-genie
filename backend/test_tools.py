import asyncio
from fastmcp import Client
from backend.mcp_server import mcp

async def main():
    async with Client(mcp) as client:
        result = await client.call_tool(
            "search_restaurants",
            {
                "city": "Chennai",
                "cuisine": "",
                "veg_only": True
            }
        )

        print("\n===== MCP TOOL RESULT =====")
        print("Structured content:")
        print(result.structured_content)
        print("\nText content:")
        print(result.content)

asyncio.run(main())