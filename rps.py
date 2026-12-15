"""RPS Kingmaker — 猜拳模組：兩人猜拳，平手就重猜，直到分出勝負。"""
import random

HANDS = ("石頭", "剪刀", "布")
# BEATS[x] = x 能打贏的手勢：石頭贏剪刀、剪刀贏布、布贏石頭
BEATS = {0: 1, 1: 2, 2: 0}


def play_match(a, b, rng: random.Random):
    """a、b 猜拳到分出勝負。回傳 (勝者, 敗者, 出拳次數)。"""
    throws = 0
    while True:
        ha, hb = rng.randrange(3), rng.randrange(3)
        throws += 1
        if ha == hb:          # 平手，再猜一次
            continue
        if BEATS[ha] == hb:
            return a, b, throws
        return b, a, throws
