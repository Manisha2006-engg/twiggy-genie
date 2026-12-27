import asyncio
from fastmcp import Client
from backend.mcp_server import mcp

async def main():
    async with Client(mcp) as client:
        result = await client.call_tool(
            "get_user_profile",
            {
                "user_id": "f3fa9621-0367-4fa2-bc50-5940efa0cc0d"
            }
        )

        print("\n===== USER PROFILE RESULT =====")
        print(result.structured_content)

asyncio.run(main())
