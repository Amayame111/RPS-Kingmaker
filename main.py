"""RPS Kingmaker 猜拳造王者：一場一場打，console 即時顯示目前最大連勝數。

用法：
    python main.py                       # 1 萬人、deep 策略、打到按 Ctrl+C
    python main.py -m 1000000            # 打 100 萬場就停
    python main.py -n 100000 -m 5000000  # 10 萬人、打 500 萬場
    python main.py -s wide               # 分批同時比賽
    python main.py -s random             # 隨機配對對照組
"""
import argparse
import math
import shutil
import sys
import time
import unicodedata

from scheduler import Tournament


def display_width(s: str) -> int:
    """中文字在終端機佔兩格。"""
    return sum(2 if unicodedata.east_asian_width(c) in "WF" else 1 for c in s)


def fit(s: str, width: int) -> str:
    """把字串截到不超過 width 格，再用空白補滿（蓋掉上一次留下的字）。"""
    out, w = "", 0
    for c in s:
        cw = display_width(c)
        if w + cw > width:
            break
        out, w = out + c, w + cw
    return out + " " * (width - w)


def term_width() -> int:
    return max(20, shutil.get_terminal_size((100, 20)).columns - 1)  # 留一格避免自動換行


def status_line(t: Tournament) -> str:
    # 理論上限：要有人 k 連勝至少需要 2^k - 1 場，所以 k <= log2(場數 + 1)；另外也不超過 n - 1
    bound = min(int(math.log2(t.matches + 1)), t.n - 1)
    return (f"第 {t.matches:,} 場 | 最大連勝 {t.max_streak}（#{t.max_holder}）"
            f" | 紀錄 {t.record} | 理論上限 {bound} | 出拳 {t.throws:,} 次")


def redraw(text: str):
    sys.stdout.write("\r" + fit(text, term_width()))
    sys.stdout.flush()


def main():
    p = argparse.ArgumentParser(prog="rps-kingmaker",
                                description="RPS Kingmaker 猜拳造王者：用賽程保證產生最長連勝")
    p.add_argument("-n", "--players", type=int, default=10_000, help="玩家人數（預設 10000）")
    p.add_argument("-m", "--matches", type=int, default=0, help="要打幾場，0 = 打到按 Ctrl+C")
    p.add_argument("-s", "--strategy", choices=Tournament.STRATEGIES, default="deep",
                   help="deep = 場數最省（預設）；wide = 分批同時比賽；random = 隨機配對")
    p.add_argument("--seed", type=int, default=None, help="亂數種子，方便重現結果")
    p.add_argument("--delay", type=float, default=0.0, help="每場之間暫停幾秒，想慢慢看可以設 0.01")
    args = p.parse_args()

    t = Tournament(args.players, args.strategy, args.seed)
    goal = f"{args.matches:,} 場" if args.matches else "按 Ctrl+C 結束"
    print("==============================================")
    print("  👑 RPS Kingmaker 猜拳造王者")
    print("  不靠運氣，靠賽程造出連勝之王")
    print("==============================================")
    print(f"玩家 {t.n:,} 人，策略：{t.strategy}，目標：{goal}。\n")

    start = time.time()
    last_draw = 0.0
    try:
        while args.matches == 0 or t.matches < args.matches:
            new_record = t.play_one()
            if t.finished:
                break
            if new_record:
                # 破紀錄時用一行永久紀錄蓋掉狀態列
                sys.stdout.write("\r" + fit(
                    f"★ 第 {t.matches:,} 場：玩家 #{t.max_holder} 達成 {t.record} 連勝"
                    f"（{time.time() - start:.1f} 秒）", term_width()) + "\n")
                last_draw = 0.0
            if args.delay:
                time.sleep(args.delay)
            if args.delay or new_record or t.matches % 256 == 0:
                now = time.time()
                if now - last_draw >= 0.05:      # 狀態列每 0.05 秒刷新一次
                    redraw(status_line(t))
                    last_draw = now
    except KeyboardInterrupt:
        pass

    redraw(status_line(t))
    print()
    if t.finished:
        print(f"\n每個連勝數都只剩一人，無法再提高：{t.n} 人的上限就是 {t.n - 1} 連勝。")
    print(f"\n結束：共 {t.matches:,} 場，歷史最高連勝 {t.record}。")
    if t.record:
        print(f"👑 本屆猜拳王：玩家 #{t.max_holder}（{t.max_streak} 連勝）" if t.max_streak == t.record
              else f"👑 紀錄 {t.record} 連勝；目前場上最強：玩家 #{t.max_holder}（{t.max_streak} 連勝）")


if __name__ == "__main__":
    main()
