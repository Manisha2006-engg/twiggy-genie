import asyncio
from google.genai import types
from backend.mcp_server import mcp

async def main():
    mcp_tools = await mcp.list_tools()

    declarations = []

    for tool in mcp_tools:
        declaration = types.FunctionDeclaration(
            name=tool.name,
            description=tool.description,
            parameters=tool.parameters
        )
        declarations.append(declaration)

    gemini_tool = types.Tool(
        function_declarations=declarations
    )

    print("Gemini function declarations created!")
    print("Total tools:", len(declarations))
    print("Tool names:")

    for item in declarations:
        print("-", item.name)

asyncio.run(main())