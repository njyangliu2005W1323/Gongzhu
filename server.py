import asyncio
import json
import os
import secrets
import sqlite3
from pathlib import Path
from urllib.parse import urlparse

from aiohttp import web, WSMsgType
import bots
from engine import check, collect, deal, expose, play, public

STATIC = Path(__file__).parent / "static"
ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"


def name_of(msg):
    name = msg.get("name")
    check(isinstance(name,str) and name.isprintable() and 0 < len(name.strip()) <= 16,
          "Enter a name of up to 16 characters")
    return name.strip()


class Tables:
    def __init__(self, path, pace):
        self.db = sqlite3.connect(path)
        self.db.execute("CREATE TABLE IF NOT EXISTS rooms(code TEXT PRIMARY KEY, state TEXT, updated INTEGER)")
        self.db.execute("DELETE FROM rooms WHERE updated < unixepoch()-604800")
        self.db.commit()
        self.live = {}
        self.tasks = {}
        self.pace = pace

    def read(self, code):
        row = self.db.execute("SELECT state FROM rooms WHERE code=?", (code,)).fetchone()
        return json.loads(row[0]) if row else None

    def save(self, code, g):
        g["rev"] += 1
        with self.db:
            self.db.execute("INSERT OR REPLACE INTO rooms VALUES(?,?,unixepoch())",
                            (code,json.dumps(g)))

    def enter(self, msg):
        code = msg.get("code","")
        check(isinstance(code,str) and len(code)<=6)
        token = msg.get("token")
        if msg["type"] == "create":
            level = msg.get("level","normal")
            check(level in ("easy","normal","hard"))
            while True:
                code = "".join(secrets.choice(ALPHABET) for _ in range(6))
                if not self.read(code):
                    break
            g = dict(phase="lobby", names=[], keys=[], bots=[], totals=[0]*4,
                     history=[], level=level, rev=0)
        else:
            g = self.read(code)
            check(g,"Room not found")
            if msg["type"] == "resume":
                check(token in g["keys"] and token, "Seat expired")
                return code,g["keys"].index(token),token
            check(g["phase"]=="lobby" and len(g["names"])<4,"Room full or started")
        name = name_of(msg)
        check(name not in g["names"],"Name already taken")
        seat = len(g["names"])
        token = secrets.token_urlsafe(24)
        g["names"].append(name)
        g["keys"].append(token)
        self.save(code,g)
        return code,seat,token

    def action(self, code, seat, msg):
        g = self.read(code)
        kind = msg["type"]
        if kind=="expose":
            # Simultaneous sealed choices are independent within the same deal.
            check(msg.get("handNo")==len(g["history"]))
            expose(g,seat,msg.get("cards"))
        else:
            check(msg.get("rev")==g["rev"],"Table changed, try again")
            if kind=="play":
                play(g,seat,msg.get("card"))
            elif kind=="start":
                check(seat==min(self.live[code]) and g["phase"]=="lobby")
                for i in range(len(g["names"]),4):
                    g["names"].append(f"Bot {i}")
                    g["bots"].append(i)
                deal(g)
            elif kind=="next":
                check(seat==min(self.live[code]) and g["phase"]=="result")
                deal(g)
            elif kind=="replace":
                target = msg.get("seat")
                check(isinstance(target,int) and 0<=target<len(g["keys"])
                      and target not in self.live[code] and target not in g["bots"])
                check(seat==min(self.live[code]), "Only the acting host can replace players")
                g["bots"].append(target)
                g["keys"][target] = None
                g["names"][target] = f"Bot {target}"
            else:
                raise ValueError("Unknown action")
        self.save(code,g)

    async def publish(self, code):
        g = self.read(code)
        peers = self.live.get(code,{})
        if not peers:
            return
        if code not in self.tasks:
            self.tasks[code] = asyncio.create_task(self.advance(code))
        snapshots = [(ws, dict(public(g,i), online=list(peers),code=code))
                     for i,ws in peers.items()]
        await asyncio.gather(*(ws.send_json(v) for ws,v in snapshots),return_exceptions=True)

    async def advance(self,code):
        try:
            while self.live.get(code):
                g = self.read(code)
                phase = g["phase"]
                if phase=="collect":
                    delay = 1.5
                    collect(g)
                elif phase=="expose" and any(g["declarations"][i] is None for i in g["bots"]):
                    delay = .3
                    for i in g["bots"]:
                        if g["declarations"][i] is None:
                            expose(g,i,bots.declare(g["hands"][i],g["level"]))
                elif phase=="play" and g["turn"] in g["bots"]:
                    delay = .65
                    i = g["turn"]
                    card = await asyncio.to_thread(bots.choose, public(g,i))
                    play(g,i,card)
                else:
                    return
                await asyncio.sleep(delay*self.pace)
                if self.read(code)["rev"] == g["rev"] and self.live.get(code):
                    self.save(code,g)
                    await self.publish(code)
        finally:
            self.tasks.pop(code,None)

    async def connect(self,request):
        origin = request.headers.get("Origin")
        if origin and urlparse(origin).netloc != request.host:
            raise web.HTTPForbidden()
        ws = web.WebSocketResponse(heartbeat=25,max_msg_size=4096)
        await ws.prepare(request)
        code = None
        try:
            async for packet in ws:
                if packet.type != WSMsgType.TEXT:
                    break
                try:
                    msg = json.loads(packet.data)
                    check(isinstance(msg,dict) and isinstance(msg.get("type"),str))
                    if code is None:
                        check(msg["type"] in ("create","join","resume"))
                        code,seat,token = self.enter(msg)
                        peers = self.live.setdefault(code,{})
                        old = peers.get(seat)
                        peers[seat] = ws
                        if old:
                            await old.close(code=4001,message=b"Seat opened elsewhere")
                        await ws.send_json(dict(token=token,code=code))
                    else:
                        check(self.live[code].get(seat) is ws)
                        self.action(code,seat,msg)
                    await self.publish(code)
                except (ValueError,RecursionError) as exc:
                    await ws.send_json({"error":str(exc)})
        finally:
            if code and self.live.get(code,{}).get(seat) is ws:
                del self.live[code][seat]
                await self.publish(code)
                if not self.live.get(code):
                    self.live.pop(code,None)
        return ws

    async def stop(self,app):
        for task in list(self.tasks.values()):
            task.cancel()
        await asyncio.gather(*list(self.tasks.values()),return_exceptions=True)
        await asyncio.gather(*(ws.close() for peers in list(self.live.values())
                              for ws in list(peers.values())))
        self.db.close()


def application(path="games.sqlite3",pace=1):
    app = web.Application()
    tables = Tables(path,pace)
    app.router.add_get("/ws",tables.connect)
    async def index(request):
        return web.FileResponse(STATIC/"index.html")
    app.router.add_get("/",index)
    app.router.add_static("/static/",STATIC)
    app.on_shutdown.append(tables.stop)
    return app


if __name__=="__main__":
    web.run_app(application(os.getenv("GAME_DB","games.sqlite3")),
                host=os.getenv("HOST","127.0.0.1"),port=int(os.getenv("PORT","8080")))
