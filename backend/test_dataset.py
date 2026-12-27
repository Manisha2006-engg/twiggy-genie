
import asyncio
from fastmcp import Client
from backend.mcp_server import mcp

async def main():
    async with Client(mcp) as client:
        result = await client.call_tool(
            "add_to_cart",
            {
                "user_id": "f3fa9621-0367-4fa2-bc50-5940efa0cc0d",
                "dish_id": "D0126",
                "quantity": 1
            }
        )

        print("\n===== ADD TO CART RESULT =====")

        if result.structured_content:
            print(result.structured_content)
        else:
            print(result)

asyncio.run(main())
