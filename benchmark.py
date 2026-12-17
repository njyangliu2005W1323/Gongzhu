"""Play identical deals with rotated policies and report performance."""
import argparse
import random
from statistics import mean
from time import perf_counter
import bots
from engine import deal, public, expose, play, collect


def benchmark(count):
    levels = ["easy", "normal", "hard", "normal"]
    scores = {level: [] for level in levels}
    timings = {level: [] for level in levels}
    for seed in range(count):
        for rotation in range(4):
            rng = random.Random(seed)
            players = levels[rotation:] + levels[:rotation]
            g = dict(names=players, totals=[0]*4, history=[], rev=0, bots=[], level="")
            deal(g, rng)
            for i,hand in enumerate(g["hands"]):
                expose(g,i,bots.declare(hand,players[i],rng))
            for _ in range(13):
                for _ in range(4):
                    seat = g["turn"]
                    level = g["level"] = players[seat]
                    v = public(g,seat)
                    start = perf_counter()
                    card = bots.choose(v,rng)
                    timings[level].append(1000*(perf_counter()-start))
                    play(g,seat,card)
                collect(g)
            for level,total in zip(players,g["totals"]):
                scores[level].append(total)
    for level,points in scores.items():
        print(f"{level:8} {len(points):5} hands  mean score {mean(points):7.2f}  "
              f"mean decision {mean(timings[level]):7.3f} ms")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--deals",type=int,default=25)
    benchmark(parser.parse_args().deals)
