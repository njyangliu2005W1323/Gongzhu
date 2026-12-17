# Gongzhu · 拱猪

Play four-player Gong Zhu solo or in a private room. The Python server deals the cards, validates each move, runs bots and saves matches. The React client displays a separate view for each seat.

## Start locally

Use Python 3.12–3.14. The compiled client is included.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python server.py
```

Open http://127.0.0.1:8080. Select Solo to play three bots, or Host room to invite friends before dealing. Unfilled seats become bots. Players need distinct names. Use different browsers or profiles to test multiple seats. A second tab in the same profile takes over the same seat.

For friends on a trusted local network, run `HOST=0.0.0.0 .venv/bin/python server.py` and open the host computer's LAN address (e.g. http://192.168.1.12:8080) before copying the invite. A localhost link works only on that computer. Docker alternative: `docker compose up --build` publishes port 8080 and keeps games in a named volume.

## Play

- Select any highlighted special cards, then expose or pass. Choices stay private until everyone decides. Tap a legal card to play. Cards are ranked 2 through ace.
- The 2♠ holder leads any legal card. After the first hand the player who took Q♠ leads. Play counterclockwise. Follow suit if possible. Highest card of the led suit wins and leads next.
- Q♠ costs 100. J♦ gives 100. Hearts cost 50/40/30/20 for A/K/Q/J, 10 each for 5–10, zero for 2–4. All thirteen hearts give +200 and turn the pig positive.
- 10♣ doubles the subtotal, or gives 50 if no other scoring cards are captured. Even 2♥ counts as another scoring card. Exposing Q♠, J♦, A♥ or 10♣ doubles its effect (all hearts for A♥). An exposed card cannot be played on its suit's first lead unless it is your only card of that suit.
- A total of −1,000 or lower ends the match. See [Pagat](https://www.pagat.com/reverse/gongzhu.html) for the rules variant.
- Select Record to review tricks and scores. The room code opens seat status and captured scoring cards. Reopen the same URL in the same browser to recover your seat. If a player leaves, the first connected seat may permanently replace them with a bot. The game otherwise waits for them.

## Development

```sh
npm ci
npm run build
.venv/bin/python -m unittest -v
.venv/bin/python benchmark.py --deals 25
```

Use Node 22+ to rebuild after editing client.tsx. Commit static/app.js alongside UI changes. The benchmark rotates one random, two heuristic and one Monte Carlo bot through all seats per deal. Hard bots sample unseen hands consistent with known void suits and exposed ownership, then compare candidate moves using 12 sampled deals. This is a simulation heuristic, not optimal play.

- engine.py implements the rules, state machine and seat-specific public views.
- bots.py takes public views only. CPU-heavy moves run off the event loop.
- server.py uses aiohttp WebSockets and SQLite. State changes are serialized on a single event loop. Plays carry a revision to reject duplicates. Independent declarations are bound to a hand number. A saved snapshot includes the complete trick log.
- client.tsx handles room navigation, automatic reconnect and legal choices. static/ contains the local artwork, CSS and browser bundle.

## Hosting limits

Run one server process with persistent writable storage (GAME_DB defaults to games.sqlite3). HOST defaults to 127.0.0.1 and PORT defaults to 8080. The server removes rooms inactive for seven days on startup. The database contains private cards and seat credentials. Keep it private. Room links admit anyone with the code before the deal. Seat tokens live in browser local storage. Clearing it loses the seat.

Designed for friends and local play. For an internet deployment use HTTPS with WebSocket forwarding, preserve the Host header, restrict access and rate-limit room creation. No public matchmaking, account system or multi-worker coordination is included.
