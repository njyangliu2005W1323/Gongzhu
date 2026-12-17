import random
import unittest

import bots
from engine import (DECK, SPECIAL, choices, collect, deal, expose, legal, play,
                    public, score, winner)


class Rules(unittest.TestCase):
    def test_score(self):
        hearts = [c for c in DECK if c[1]=='H']
        for cards, shown, value in [
            (["TC"], [], 50), (["TC"], ["TC"], 100),
            (["2H","TC"], [], 0), (["TC","JD","QS"], [], 0),
            (["TC","QS"], SPECIAL, -800), (hearts, [], 200),
            (hearts[1:], [], -200), (hearts+["QS","TC","JD"], SPECIAL, 3200),
            (["KH","JD","TH"],["AH"],0)
        ]:
            self.assertEqual(score(cards,shown),value)

    def test_suits(self):
        cards = ["QS","3S","JD"]
        self.assertEqual(legal(cards,[],[],SPECIAL),["3S","JD"])
        self.assertEqual(legal(cards,[[0,"2S"]],[],SPECIAL),["3S"])
        self.assertEqual(legal(cards,[[0,"2S"]],["S"],SPECIAL),cards[:2])
        self.assertEqual(legal(cards,[[0,"2H"]],[],SPECIAL),cards)
        self.assertEqual(winner([[2,"2H"],[3,"AS"],[0,"KH"],[1,"TD"]]),0)

    def test_match(self):
        rng = random.Random(142)
        for level in ("easy","normal","hard"):
            g = dict(level=level,totals=[0]*4,history=[],names=list("ABCD"),rev=0,bots=[])
            for n in range(100):
                deal(g,rng)
                if n:
                    self.assertEqual(g["turn"],pig)
                else:
                    self.assertIn("2S",g["hands"][g["turn"]])
                for i,h in enumerate(g["hands"]):
                    expose(g,i,bots.declare(h,level,rng))
                with self.assertRaises(ValueError):
                    play(g,(g["turn"]+1)%4,choices(g)[0])
                for _ in range(13):
                    for _ in range(4):
                        view=public(g,g["turn"])
                        self.assertNotIn("hands",view)
                        play(g,g["turn"],bots.choose(view,rng))
                    collect(g)
                self.assertEqual(sorted(sum(g["won"],[])),sorted(DECK))
                pig=next(i for i,w in enumerate(g["won"]) if "QS" in w)
                if g["phase"]=="over":
                    break
            self.assertLessEqual(min(g["totals"]),-1000)
