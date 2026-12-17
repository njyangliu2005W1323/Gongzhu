"""Four-seat individual Gong Zhu. Seats increase counterclockwise."""
import random

RANKS = "23456789TJQKA"
DECK = [r+s for s in "SHDC" for r in RANKS]
SPECIAL = ("QS", "JD", "TC", "AH")
HEARTS = dict(zip(RANKS, (0,0,0,10,10,10,10,10,10,20,30,40,50)))


def check(ok, reason="Illegal action"):
    if not ok:
        raise ValueError(reason)


def score(cards, shown):
    hearts = [c for c in cards if c[1] == "H"]
    sweep = len(hearts) == 13
    value = 200 if sweep else -sum(HEARTS[c[0]] for c in hearts)
    if "AH" in shown:
        value *= 2
    if "QS" in cards:
        value += (100 if sweep else -100) * (2 if "QS" in shown else 1)
    if "JD" in cards:
        value += 200 if "JD" in shown else 100
    if "TC" in cards:
        alone = not hearts and "QS" not in cards and "JD" not in cards
        value = (50 if alone else 2*value) * (2 if "TC" in shown else 1)
    return value


def deal(g, rng=random):
    deck = DECK.copy()
    rng.shuffle(deck)
    hands = [sorted(deck[i::4], key=DECK.index) for i in range(4)]
    if g.get("won"):
        first = next(i for i,w in enumerate(g["won"]) if "QS" in w)
    else:
        first = next(i for i,h in enumerate(hands) if "2S" in h)
    g.update(hands=hands, turn=first, trick=[], tricks=[], won=[[] for _ in hands],
             declarations=[None]*4, shown=[], phase="expose", void=[[] for _ in hands])


def expose(g, seat, cards):
    check(g["phase"] == "expose" and g["declarations"][seat] is None)
    check(isinstance(cards, list) and len(cards) <= 4 and
          all(c in SPECIAL and c in g["hands"][seat] for c in cards)
          and len(set(cards)) == len(cards))
    g["declarations"][seat] = cards
    if None not in g["declarations"]:
        g["shown"] = sum(g["declarations"], [])
        g["phase"] = "play"


def legal(hand, trick, led, shown):
    suit = trick[0][1][1] if trick else None
    follow = [c for c in hand if c[1] == suit]
    if suit and not follow:
        return hand.copy()
    return [c for c in (follow or hand) if c not in shown or c[1] in led
            or not any(x != c and x[1] == c[1] for x in hand)]


def suits(g):
    return {t[0][1][1] for t in g["tricks"]}


def choices(g):
    return legal(g["hands"][g["turn"]], g["trick"], suits(g), g["shown"])


def winner(trick):
    suit = trick[0][1][1]
    return max((p for p in trick if p[1][1] == suit),
               key=lambda p: RANKS.index(p[1][0]))[0]


def play(g, seat, card):
    check(g["phase"] == "play" and seat == g["turn"], "Not your turn")
    check(card in choices(g), "Illegal card")
    trick = g["trick"]
    if trick and card[1] != trick[0][1][1]:
        suit = trick[0][1][1]
        if suit not in g["void"][seat]:
            g["void"][seat].append(suit)
    g["hands"][seat].remove(card)
    trick.append([seat, card])
    g["turn"] = (seat+1) % 4
    if len(trick) == 4:
        g["turn"] = winner(trick)
        g["phase"] = "collect"


def collect(g):
    check(g["phase"] == "collect")
    g["won"][g["turn"]].extend(c for _,c in g["trick"])
    g["tricks"].append(g["trick"])
    g["trick"] = []
    g["phase"] = "play"
    if len(g["tricks"]) == 13:
        delta = [score(w, g["shown"]) for w in g["won"]]
        g["totals"] = [v+d for v,d in zip(g["totals"], delta)]
        g["history"].append(dict(scores=delta, tricks=g["tricks"], shown=g["shown"]))
        g["phase"] = "over" if min(g["totals"]) <= -1000 else "result"


def public(g, seat):
    """Whitelist fields. Even the bot interface must not see opponent hands."""
    view = {k:g[k] for k in ("phase","names","bots","level","totals","rev","history")}
    view["me"] = seat
    if g["phase"] != "lobby":
        view.update({k:g[k] for k in ("turn","trick","tricks","won","void","shown")})
        view["live"] = [score(w,g["shown"]) for w in g["won"]]
        view["counts"] = list(map(len,g["hands"]))
        view["hand"] = g["hands"][seat]
        view["ready"] = [d is not None for d in g["declarations"]]
        view["declarations"] = g["declarations"] if g["phase"] != "expose" else [[]]*4
        view["legal"] = choices(g) if g["phase"] == "play" and g["turn"] == seat else []
    return view
