"""RPS Kingmaker — 賽程模組：決定誰跟誰猜拳，一次推進一場，並記錄每個人的連勝數。

策略
- deep（預設，場數最省）：每一場都挑「連勝數最高、且至少有兩人並列」的那一層，讓其中兩人對打。
  像二進位計數器一樣逐位進位：打完 M 場時，最大連勝一定等於 floor(log2(M+1))，
  剛好貼著理論上限（直到達到 n-1 的上限為止）。
- wide（時間最省）：一批一批打，同一批裡只讓連勝數相同的人對打，每人每批最多一場，
  可以想成所有人同時比賽。以場數計會比 deep 慢一些，但適合模擬「平行比賽」。
- random：每批完全隨機配對，當作對照組。
"""
import random
from collections import defaultdict, deque

from rps import play_match


class Tournament:
    STRATEGIES = ("deep", "wide", "random")

    def __init__(self, n_players: int, strategy: str = "deep", seed=None):
        if n_players < 2:
            raise ValueError("至少需要 2 位玩家")
        if strategy not in self.STRATEGIES:
            raise ValueError(f"未知策略：{strategy}")
        self.n = n_players
        self.strategy = strategy
        self.rng = random.Random(seed)
        self.streak = [0] * n_players      # 每個人目前的連勝數
        self.matches = 0                   # 已打場數
        self.throws = 0                    # 總出拳次數（含平手重猜）
        self.max_streak = 0                # 目前場上最大連勝
        self.max_holder = 0
        self.record = 0                    # 歷史最高連勝
        self.finished = False              # deep：已經沒有任何兩人連勝數相同，無法再提高
        # deep 用：每個連勝數有哪些人
        self.levels = defaultdict(list)
        self.levels[0] = list(range(n_players))
        self.rng.shuffle(self.levels[0])
        # wide / random 用：已排好、還沒打的對戰
        self.queue = deque()

    # ---- 排下一場 ----
    def _next_deep(self):
        for lv in range(self.max_streak, -1, -1):
            group = self.levels.get(lv)
            if group and len(group) >= 2:
                return group.pop(), group.pop()
        return None   # 每一層都只剩 0 或 1 人：最大連勝已是 n-1

    def _refill_wide(self):
        buckets = defaultdict(list)
        for pid, s in enumerate(self.streak):
            buckets[s].append(pid)
        pairs = []
        for group in buckets.values():
            self.rng.shuffle(group)
            pairs.extend(zip(group[0::2], group[1::2]))  # 奇數多出的那位先休息
        self.rng.shuffle(pairs)
        self.queue.extend(pairs)

    def _refill_random(self):
        ids = list(range(self.n))
        self.rng.shuffle(ids)
        self.queue.extend(zip(ids[0::2], ids[1::2]))

    def _next_pair(self):
        if self.strategy == "deep":
            return self._next_deep()
        if not self.queue:
            (self._refill_wide if self.strategy == "wide" else self._refill_random)()
        return self.queue.popleft()

    # ---- 打一場 ----
    def play_one(self):
        """打一場。回傳 True 表示這場打破了歷史紀錄。"""
        pair = self._next_pair()
        if pair is None:
            self.finished = True
            return False
        a, b = pair
        winner, loser, t = play_match(a, b, self.rng)
        self.streak[winner] += 1
        self.streak[loser] = 0
        if self.strategy == "deep":
            self.levels[self.streak[winner]].append(winner)
            self.levels[0].append(loser)
        self.throws += t
        self.matches += 1

        if self.streak[winner] >= self.max_streak:
            self.max_streak, self.max_holder = self.streak[winner], winner
        elif loser == self.max_holder:
            # 原本的最大連勝者輸了，重新找一次（只有 random 策略會發生）
            self.max_holder = max(range(self.n), key=self.streak.__getitem__)
            self.max_streak = self.streak[self.max_holder]

        if self.max_streak > self.record:
            self.record = self.max_streak
            return True
        return False
