import asyncio
from fastmcp import Client
from backend.mcp_server import mcp

USER_ID = "0b004564-25b5-4d48-928f-3d24e52ff191"

async def main():
    async with Client(mcp) as client:
        try:
            result = await client.call_tool(
                "cancel_order",
                {
                    "order_id": 3,
                    "user_id": USER_ID
                }
            )

            print("\n===== CANCEL ORDER RESULT =====")
            print(result.structured_content or result)

        except Exception as error:
            print("\nCancellation correctly rejected:")
            print(error)

asyncio.run(main())

