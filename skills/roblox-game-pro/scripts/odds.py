"""Turns numbers of a game into hours, the only unit a player feels. "0.15 %" says nothing; "half of the players have it after 38 hours" does.

    python3 odds.py drop 0.15 --kills 12                one thing: chance in percent for each kill, kills an hour
    python3 odds.py drop 2 --kills 3 --share 4          a boss every 20 minutes and four people, each with a roll of their own
    python3 odds.py drop 2 --kills 3 --share 4 --one    the same, but one drop for all four
    python3 odds.py drop 2 --kills 3 --sure 60          with a promise: a shard for each kill, 60 shards are the thing
    python3 odds.py levels "100*n**1.9+20" --to 30 --exp "18+9*n" --kills 90
                                                        hours to every level. n is the level; exp is what one kill of that level gives
    python3 odds.py price 500 --per-hour 3000 --robux 80 --heads 1
                                                        a thing for gold and for Robux: hours of play it saves, Robux for each person who uses it

Non-stop hours. People take two to three times as long: they walk, talk, die and look at things."""
import argparse, math


def f(text, n):
    return float(eval(text, {"__builtins__": {}}, {"n": n, "max": max, "min": min, "sqrt": math.sqrt, "floor": math.floor}))


def when(share, p):
    """tries until this share of the players has it at least once"""
    return math.log(1 - share) / math.log(1 - p)


def hours(h):
    return f"{h * 60:.0f} min" if h < 1 else f"{h:.1f} h" if h < 10 else f"{h:.0f} h"


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = a.add_subparsers(dest="do", required=True)
    d = s.add_parser("drop")
    d.add_argument("percent", type=float)
    d.add_argument("--kills", type=float, default=60, help="kills an hour, as measured by playing, not as hoped")
    d.add_argument("--share", type=int, default=1, help="people who fight together, each with their own roll")
    d.add_argument("--one", action="store_true", help="only one of them gets it")
    d.add_argument("--sure", type=int, default=0, help="after so many kills one has it in any case")
    l = s.add_parser("levels")
    l.add_argument("need")
    l.add_argument("--exp", required=True)
    l.add_argument("--kills", type=float, default=90)
    l.add_argument("--to", type=int, default=30)
    p = s.add_parser("price")
    p.add_argument("gold", type=float)
    p.add_argument("--per-hour", type=float, required=True, help="gold a player of that level earns in an hour")
    p.add_argument("--robux", type=float, default=0)
    p.add_argument("--heads", type=int, default=1, help="people who use one purchase (a house for a guild)")
    q = a.parse_args()
    if q.do == "drop":
        c = q.percent / 100
        if not 0 < c < 1:
            raise SystemExit("a chance between 0 and 100 percent")
        mine = c / q.share if q.one else c
        for share, word in ((.5, "half of the players have it after"), (.9, "nine of ten after"), (.99, "the unlucky last hundredth waits longer than")):
            n = math.ceil(when(share, mine))
            cut = q.sure and n >= q.sure
            print(f"{word:46} {min(n, q.sure or n):8.0f} kills = {hours(min(n, q.sure or n) / q.kills)}{'  (by the promise)' if cut else ''}")
        n = (1 - (1 - mine) ** q.sure) / mine if q.sure else 1 / mine
        print(f"one in {n:.0f} kills on average = {hours(n / q.kills)}")
        if q.sure:
            print(f"{(1 - mine) ** (q.sure - 1) * 100:.0f} of 100 players only get it by the promise")
        if q.share > 1:
            n = 1 / c if q.one else 1 / (1 - (1 - c) ** q.share)
            print(f"the party of {q.share} sees one every {n:.0f} kills = {hours(n / q.kills)}: this is how fast it reaches the market")
    elif q.do == "levels":
        t = 0
        print("level   kills     this level    from the start")
        for n in range(1, q.to):
            k = f(q.need, n) / f(q.exp, n)
            t += k / q.kills
            print(f"{n:2d}->{n + 1:<3d}{k:7.0f}   {hours(k / q.kills):>12}   {hours(t):>14}")
    else:
        h = q.gold / q.per_hour
        print(f"{q.gold:.0f} gold = {hours(h)} of play")
        if q.robux:
            print(f"{q.robux:.0f} Robux for {q.heads} = {q.robux / q.heads:.0f} each; one hour saved costs {q.robux / q.heads / h:.0f} Robux")
            print("ask: is the version for gold still worth having, and does the rare drop still beat the one for Robux?")


if __name__ == "__main__":
    main()
