import tempfile
import unittest
from aiohttp.test_utils import TestClient, TestServer
from server import application
from engine import DECK


async def receive(ws, predicate=lambda v: True):
    while True:
        state=await ws.receive_json(timeout=4)
        if predicate(state):
            return state


class Rooms(unittest.IsolatedAsyncioTestCase):
    async def test_full_table_and_restart(self):
        with tempfile.TemporaryDirectory() as directory:
            path=directory+"/test.db"
            async with TestClient(TestServer(application(path,0))) as client:
                sockets=[]
                tokens=[]
                code=""
                for i in range(4):
                    ws=await client.ws_connect('/ws')
                    await ws.send_json(dict(type="join" if i else "create", name=str(i),code=code))
                    info=await receive(ws)
                    code=info["code"]
                    tokens.append(info["token"])
                    sockets.append(ws)
                host=sockets[0]
                lobby=await receive(host,lambda v:len(v["names"])==4)
                await host.send_json(dict(type="start",rev=lobby["rev"]))
                views=[await receive(ws,lambda v:v["phase"]=="expose") for ws in sockets]
                self.assertEqual(sorted(sum([v["hand"] for v in views],[])),sorted(DECK))
                for ws,v in zip(sockets,views):
                    self.assertNotIn("keys",v)
                    self.assertNotIn("hands",v)
                    await ws.send_json(dict(type="expose",handNo=0,cards=[]))
                state=await receive(host,lambda v:v["phase"]=="play")
                for ws in sockets:
                    await ws.close()
            async with TestClient(TestServer(application(path,0))) as client:
                sockets=[]
                for token in tokens:
                    ws=await client.ws_connect('/ws')
                    await ws.send_json(dict(type="resume",token=token,code=code))
                    await receive(ws)
                    sockets.append(ws)
                for n in range(52):
                    i=state["turn"]
                    ws=sockets[i]
                    view=state if n and state["me"]==i else await receive(ws,lambda v:v["rev"]==state["rev"])
                    if not n:
                        self.assertEqual(view["hand"],views[i]["hand"])
                        await ws.send_json(dict(type="play",card="XX",rev=view["rev"]))
                        self.assertIn("error",await receive(ws,lambda v:"error" in v))
                    msg=dict(type="play",card=view["legal"][0],rev=view["rev"])
                    await ws.send_json(msg)
                    if n==0:
                        await ws.send_json(msg)
                    state=await receive(ws,lambda v:v.get("rev",-1)>view["rev"] and v["phase"]!="collect")
                    if n==0:
                        await receive(ws,lambda v:"error" in v)
                self.assertIn(state["phase"],["result","over"])
                self.assertEqual(len(state["history"][0]["tricks"]),13)
                for ws in sockets:
                    await ws.close()
