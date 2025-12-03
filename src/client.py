import asyncio

from fastmcp import Client

from src.mcp_server.mcp_server import mcp2rag_server

client = Client(mcp2rag_server)

async def main():
    async with client:
        result = await client.read_resource("resource://rag/Wer ist der Verfasser des Markus Evangeliums?ids=2,6,7,3,5,8,9,10,4,1,43,42,39,36,34,37,41,40,38,35")
        print(result)

    # Woraus bestehen die VELUX Fenster
    # Wo ist der Firmensitz des Fensterherstellers VELUX
    # Was zeigt die Brandmeldeanlage an, wenn eine Störung besteht?
    # Wieviele Personen kann der Aufzug tragen?

asyncio.run(main())