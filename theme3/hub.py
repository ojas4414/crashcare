import asyncio
import hashlib
import os
import uuid

from theme3 import contracts

QUEUE_MAX = 100
HEARTBEAT_S = 10
SEND_TIMEOUT_S = 5


class Client:
    def __init__(self):
        self.queue = asyncio.Queue(maxsize=QUEUE_MAX)
        self.dead = False


class Hub:
    def __init__(self):
        self.seq = 0
        self.epoch = uuid.uuid4().hex[:8]
        self.clients = set()

    def envelope(self, type, payload):
        return {"type": type, "seq": self.seq, "ts": contracts.now(), "payload": payload}

    def publish(self, type, payload):
        self.seq += 1
        msg = self.envelope(type, payload)
        for client in list(self.clients):
            try:
                client.queue.put_nowait(msg)
            except asyncio.QueueFull:
                client.dead = True
                self.clients.discard(client)
                client.queue.get_nowait()
                client.queue.put_nowait(None)
        return msg

    async def serve(self, ws, snapshot, hello=None):
        await ws.accept()
        client = Client()
        self.clients.add(client)
        try:
            first = self.envelope("hello", dict(hello or {}, epoch=self.epoch))
            second = self.envelope("snapshot", dict(snapshot(), epoch=self.epoch))
            await self.send(ws, first)
            await self.send(ws, second)
            while not client.dead:
                try:
                    msg = await asyncio.wait_for(client.queue.get(), HEARTBEAT_S)
                except asyncio.TimeoutError:
                    msg = {"type": "hb", "seq": self.seq, "epoch": self.epoch}
                if msg is None:
                    break
                await self.send(ws, msg)
            if client.dead:
                await ws.close(code=1013)
        except Exception:
            pass
        finally:
            self.clients.discard(client)

    async def send(self, ws, msg):
        await asyncio.wait_for(ws.send_json(msg), SEND_TIMEOUT_S)


class Hubs:
    def __init__(self):
        self.operator = Hub()
        self.hospitals = {}

    def hospital(self, hospital_id):
        if hospital_id not in self.hospitals:
            self.hospitals[hospital_id] = Hub()
        return self.hospitals[hospital_id]

    def operator_clients(self):
        return len(self.operator.clients)


def hospital_token(hospital_id):
    salt = os.environ.get("HOSPITAL_TOKEN_SALT", "crashcare-demo-salt")
    return hashlib.sha256((salt + hospital_id).encode()).hexdigest()[:16]
