import asyncio
from nodes.CentralNode import CentralNode
from dashboard import launch_dashboard
import uvicorn
from threading import Thread

def run_dashboard(app):
    uvicorn.run(app, host="0.0.0.0", port=8000, log_level="info")

async def main():
    print("Starting Central Node server...")
    server = CentralNode()

    dashboard_app,shutdown_event = launch_dashboard(server)
    dashboard_thread = Thread(target=run_dashboard, args=(dashboard_app,), daemon=True)
    dashboard_thread.start()

    server_task = asyncio.create_task(server.start())
    await shutdown_event.wait()
    print("Shutdown requested from dashboard")

    server.stop()
    await server_task
    print("Shutdown complete")

if __name__ == "__main__":
    asyncio.run(main())
