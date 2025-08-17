import asyncio
from central import CentralNode

async def main():
    node = CentralNode("ws://central_node:8765")
    await node.listen()

if __name__ == "__main__":
    asyncio.run(main())