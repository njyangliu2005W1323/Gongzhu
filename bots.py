"""All policies use exactly the information a player receives."""
import random
from engine import DECK, RANKS, SPECIAL, legal, score, suits, winner


def declare(hand, level, rng=random):
    if level == "easy":
        return []
    return [c for c in hand if c in SPECIAL and
            ((c == "JD" and "AD" in hand) or
             (c == "QS" and sum(x[1]=="S" for x in hand) >= 5)
             or rng.random() < 0.12)]


def heuristic(options, trick, shown):
    rank = lambda c: RANKS.index(c[0])
    if not trick:
        return min(options, key=lambda c: rank(c) + 20*(c in SPECIAL))
    cards = [c for _,c in trick]
    suit = cards[0][1]
    high = max(rank(c) for c in cards if c[1] == suit)
    losing = [c for c in options if c[1] != suit or rank(c) < high]
    taking = [c for c in options if c not in losing]
    if taking and score(cards, shown) > 0:
        return max(taking, key=rank)
    if losing:
        return max(losing, key=lambda c: rank(c)-score([c],shown))
    return min(options, key=rank)


def sample(v, rng):
    """Assign unseen cards respecting revealed ownership, suit voids and counts."""
    seen = set(v["hand"] + sum(v["won"], []) + [c for _,c in v["trick"]])
    free = [c for c in DECK if c not in seen and c not in v["shown"]]
    available = [[c for c in d if c not in seen] for d in v["declarations"]]
    available[v["me"]] = v["hand"]
    for _ in range(10):
        hands = [h.copy() for h in available]
        rng.shuffle(free)
        free.sort(key=lambda c: -sum(c[1] in void for void in v["void"]))
        for card in free:
            slots = [i for i,h in enumerate(hands) if len(h)<v["counts"][i]
                     and card[1] not in v["void"][i]]
            if not slots:
                break
            hands[rng.choice(slots)].append(card)
        else:
            return hands
    return None


def rollout(v, hands, card, rng):
    me = turn = v["me"]
    hands = [h.copy() for h in hands]
    led, trick, shown = suits(v), v["trick"].copy(), v["shown"]
    won = v["won"][me].copy()
    while hands[turn]:
        hands[turn].remove(card)
        trick.append([turn, card])
        if len(trick) == 4:
            turn = winner(trick)
            if turn == me:
                won.extend(c for _,c in trick)
            led.add(trick[0][1][1])
            trick = []
        else:
            turn = (turn+1)%4
        if hands[turn]:
            options = legal(hands[turn], trick, led, shown)
            card = rng.choice(options) if rng.random()<.2 else heuristic(options,trick,shown)
    return score(won,shown)


def choose(v, rng=random):
    moves = v["legal"]
    if len(moves)==1 or v["level"]=="easy":
        return rng.choice(moves)
    base = heuristic(moves, v["trick"], v["shown"])
    if v["level"]=="normal":
        return base
    values = dict.fromkeys(moves,0)
    for _ in range(12):
        hands = sample(v,rng)
        if hands:
            for c in moves:
                values[c] += rollout(v,hands,c,rng)
    return max(moves,key=lambda c:(values[c], c==base))
