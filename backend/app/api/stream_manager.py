import asyncio
import json
from typing import Dict, Any

class SSEStreamManager:
    def __init__(self):
        self.queues: Dict[str, asyncio.Queue] = {}

    def init_session(self, session_id: str):
        self.queues[session_id] = asyncio.Queue()

    async def publish(self, session_id: str, data: Dict[str, Any]):
        if session_id in self.queues:
            await self.queues[session_id].put(json.dumps(data))

    async def listen(self, session_id: str):
        if session_id not in self.queues:
            self.init_session(session_id)
        queue = self.queues[session_id]
        
        try:
            while True:
                msg = await queue.get()
                yield f"data: {msg}\n\n"
                
                # Check if it's the complete event to close stream
                msg_dict = json.loads(msg)
                if msg_dict.get("type") in ["complete", "error"]:
                    break
        except asyncio.CancelledError:
            pass
        finally:
            if session_id in self.queues:
                # Leave queue for a bit if multiple clients connect, or clean up
                pass

stream_manager = SSEStreamManager()
