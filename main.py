# import asyncio
# import uvicorn
# from fastapi import FastAPI, WebSocket, WebSocketDisconnect
# from typing import Set

# # --- Server Configuration ---
# UDP_HOST = "0.0.0.0"
# UDP_PORT = 9999
# # --------------------------

# # Initialize the FastAPI application for the WebSocket part
# app = FastAPI()

# class ConnectionManager:
#     """Manages active WebSocket connections for the UI."""
#     def __init__(self):
#         self.active_connections: Set[WebSocket] = set()

#     async def connect(self, websocket: WebSocket):
#         await websocket.accept()
#         self.active_connections.add(websocket)
#         print(f"UI client connected: {websocket.client.host}:{websocket.client.port}")

#     def disconnect(self, websocket: WebSocket):
#         self.active_connections.discard(websocket)
#         print(f"UI client disconnected: {websocket.client.host}:{websocket.client.port}")

#     async def broadcast(self, message: str):
#         """Broadcasts a message to all connected UI clients."""
#         if self.active_connections:
#             # Use asyncio.gather for concurrent sending
#             await asyncio.gather(*[conn.send_text(message) for conn in self.active_connections])

# # Create a single instance of the manager
# manager = ConnectionManager()

# class UDPServerProtocol(asyncio.DatagramProtocol):
#     """Handles incoming UDP packets from the keylogger."""
#     def __init__(self, manager: ConnectionManager):
#         self.manager = manager

#     def connection_made(self, transport):
#         print("UDP server listening...")
#         self.transport = transport

#     def datagram_received(self, data, addr):
#         """
#         When a UDP packet is received, this method is called.
#         """
#         message = data.decode()
#         # print(f"UDP from {addr}: {message}") # Uncomment for debugging
        
#         # Immediately broadcast the message to all WebSocket clients.
#         # We must schedule this as a task on the running event loop.
#         asyncio.create_task(self.manager.broadcast(message))

# @app.websocket("/ws/ui")
# async def websocket_endpoint(websocket: WebSocket):
#     """WebSocket endpoint for the web UI to connect to."""
#     await manager.connect(websocket)
#     try:
#         # Keep the connection alive, waiting for messages that will never come from the UI
#         while True:
#             await websocket.receive_text()
#     except WebSocketDisconnect:
#         manager.disconnect(websocket)
#     except Exception as e:
#         manager.disconnect(websocket)

# async def main():
#     """
#     Main function to set up and run both the UDP server and the Uvicorn/FastAPI server.
#     """
#     loop = asyncio.get_running_loop()

#     # 1. Set up the UDP Server
#     print(f"Starting UDP server on {UDP_HOST}:{UDP_PORT}")
#     udp_transport, udp_protocol = await loop.create_datagram_endpoint(
#         lambda: UDPServerProtocol(manager),
#         local_addr=(UDP_HOST, UDP_PORT)
#     )

#     # 2. Set up the Uvicorn/FastAPI Server
#     config = uvicorn.Config(app, host="0.0.0.0", port=8000, log_level="info")
#     server = uvicorn.Server(config)

#     # Run both servers concurrently
#     try:
#         await server.serve()
#     finally:
#         udp_transport.close()

# if __name__ == "__main__":
#     # To run this server:
#     # 1. Make sure you are in the 'backend' directory.
#     # 2. Install dependencies: pip install fastapi uvicorn
#     # 3. Run the script directly: python main.py
#     # DO NOT use 'uvicorn main:app' as that will not start the UDP server.
#     try:
#         asyncio.run(main())
#     except KeyboardInterrupt:
#         print("Servers shutting down.")

import asyncio
import uvicorn
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from typing import Set

# --- Server Configuration ---
UDP_HOST = "0.0.0.0"
UDP_PORT = 9999
# --------------------------

# Initialize the FastAPI application
app = FastAPI()

class ConnectionManager:
    """Manages active WebSocket connections for the UI."""
    def __init__(self):
        self.active_connections: Set[WebSocket] = set()

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.add(websocket)
        print(f"UI client connected: {websocket.client.host}:{websocket.client.port}")

    def disconnect(self, websocket: WebSocket):
        self.active_connections.discard(websocket)
        print(f"UI client disconnected: {websocket.client.host}:{websocket.client.port}")

    async def broadcast(self, message: str):
        """Broadcasts a message to all connected UI clients."""
        if self.active_connections:
            await asyncio.gather(*[conn.send_text(message) for conn in self.active_connections])

# Create a single instance of the manager
manager = ConnectionManager()

class UDPServerProtocol(asyncio.DatagramProtocol):
    """Handles incoming UDP packets from the keylogger."""
    def __init__(self, manager: ConnectionManager):
        self.manager = manager

    def connection_made(self, transport):
        print(f"UDP server listening on port {UDP_PORT}...")
        self.transport = transport

    def datagram_received(self, data, addr):
        message = data.decode()
        asyncio.create_task(self.manager.broadcast(message))

# This is the new, important part!
# We register an event that runs once when the FastAPI application starts.
@app.on_event("startup")
async def startup_event():
    """
    This function will be called when the Uvicorn server starts.
    It creates the UDP server in the background.
    """
    loop = asyncio.get_running_loop()
    await loop.create_datagram_endpoint(
        lambda: UDPServerProtocol(manager),
        local_addr=(UDP_HOST, UDP_PORT)
    )

@app.websocket("/ws/ui")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket endpoint for the web UI to connect to."""
    await manager.connect(websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(websocket)