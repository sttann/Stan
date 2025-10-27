import tkinter as tk
from .config import *
import random
import json
from pathlib import Path

HISTORY_PATH = Path("history.json")
TOP_K = 5

def _load_history() -> dict:
    try:
        if HISTORY_PATH.exists():
            return json.loads(HISTORY_PATH.read_text(encoding="utf-8"))
    except Exception:
        pass
    return {"sessions": []}

def _save_history(d: dict) -> None:
    HISTORY_PATH.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")

def _record_score(score: int) -> None:
    d = _load_history()
    d.setdefault("sessions", []).append({
        "time": __import__("time").strftime("%Y-%m-%d %H:%M:%S"),
        "score": int(score)
    })
    _save_history(d)


class SnakeApp:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Snake - Tkinter")
        self.root.configure(bg=BG_COLOR)
        self.speed_ms = SPEED_MS
        self.eaten = 0  # 吃到的食物计数

        # 顶部栏
        top = tk.Frame(self.root, bg=BG_COLOR)
        top.pack(fill="x", padx=8, pady=6)
        self.lbl_score = tk.Label(top, text="Score: 0", fg=TEXT_COLOR, bg=BG_COLOR, font=("Consolas", 14))
        self.lbl_score.pack(side="left")
        self.lbl_hint = tk.Label(top, text="Use Arrow Keys to move | R=Restart | P=Pause",
                                 fg=TEXT_COLOR, bg=BG_COLOR, font=("Consolas", 12))
        self.lbl_hint.pack(side="right")

        self.lbl_speed = tk.Label(top, text=f"Speed: {self.speed_ms}ms",
                                  fg=TEXT_COLOR, bg=BG_COLOR, font=("Consolas", 14))
        self.lbl_speed.pack(side="left", padx=20)
        # 顶部栏里，分数/速度标签旁边加一个 Start 按钮
        self.btn_start = tk.Button(top, text="Start", command=lambda: self.on_start_click(),
                                   bg="#4c6ef5", fg="white", relief="flat", font=("Consolas", 12))
        self.btn_start.pack(side="left", padx=10)

        # 画布
        w, h = COLS * CELL, ROWS * CELL
        self.canvas = tk.Canvas(self.root, width=w, height=h, bg=BG_COLOR, highlightthickness=0)
        self.canvas.pack(padx=8, pady=8)

        # 先画网格线（调试可见）
        self.draw_grid()

        # 中心占位提示
        self.canvas.create_text(COLS*CELL//2, ROWS*CELL//2,
                                text="Snake Game Skeleton Ready",
                                fill=TEXT_COLOR, font=("Consolas", 18))



        # === Snake state ===
        self.score = 0
        # 初始蛇：长度3，居中向右（头在列表末尾）
        r, c = ROWS // 2, COLS // 3
        self.snake = [(r, c), (r, c + 1), (r, c + 2)]
        self.dir = (0, 1)  # 当前方向（dr, dc）
        self.pending_dir = self.dir  # 预方向（键盘改变时先写这里）

        # === 食物 ===
        self.food = self.spawn_food()
        self.score = 0
        self.update_score()

        # 先把蛇画出来
        self.draw_all()

        # 键盘控制绑定
        self.root.bind("<Up>", lambda e: self.set_dir(-1, 0))
        self.root.bind("<Down>", lambda e: self.set_dir(1, 0))
        self.root.bind("<Left>", lambda e: self.set_dir(0, -1))
        self.root.bind("<Right>", lambda e: self.set_dir(0, 1))
        # 暂停 / 重启快捷键
        self.root.bind("<p>", lambda e: self.toggle_pause())
        self.root.bind("<P>", lambda e: self.toggle_pause())
        self.root.bind("<r>", lambda e: self.restart())
        self.root.bind("<R>", lambda e: self.restart())
        # 穿墙模式开关（W 键）
        self.root.bind("<w>", lambda e: self.toggle_wall_mode())
        self.root.bind("<W>", lambda e: self.toggle_wall_mode())
        # 排行榜
        self.root.bind("<l>", lambda e: self.show_leaderboard())
        self.root.bind("<L>", lambda e: self.show_leaderboard())
        # 回车开始
        self.root.bind("<Return>", lambda e: self.on_start_click())

        # 初始标题界面（不自动开跑）
        self.canvas.delete("overlay")
        self.canvas.create_rectangle(0, 0, COLS * CELL, ROWS * CELL,
                                     fill="#000000", stipple="gray25", tags="overlay")
        self.canvas.create_text(COLS * CELL // 2, ROWS * CELL // 2 - 60,
                                text="SNAKE", fill="#00ff88", font=("Consolas", 28), tags="overlay")
        self.canvas.create_text(COLS * CELL // 2, ROWS * CELL // 2 + 25,
                                text="      Press Start or Enter to play\nArrows Move | P Pause | R Restart | W Walls",
                                fill="#ffffff", font=("Consolas", 12), tags="overlay")

        # 将网格坐标画成一个方块
    def draw_cell(self, rc, color):
        r, c = rc
        x1, y1 = c * CELL + 1, r * CELL + 1
        x2, y2 = x1 + CELL - 2, y1 + CELL - 2
        self.canvas.create_rectangle(x1, y1, x2, y2, fill=color, outline="", tags="cells")

    def draw_grid(self):
        self.canvas.delete("grid")
        for r in range(ROWS + 1):
            y = r * CELL
            self.canvas.create_line(0, y, COLS * CELL, y, fill=GRID_COLOR, tags="grid")
        for c in range(COLS + 1):
            x = c * CELL
            self.canvas.create_line(x, 0, x, ROWS * CELL, fill=GRID_COLOR, tags="grid")

        # 绘制全部元素（此步仅画蛇）
    def draw_all(self):
        self.canvas.delete("cells")

        # 画食物
        if self.food:
            self.draw_cell(self.food, FOOD_COLOR)

        # 画蛇（身体+头）
        if self.snake:
            for rc in self.snake[:-1]:
                self.draw_cell(rc, SNAKE_BODY)
            self.draw_cell(self.snake[-1], SNAKE_HEAD)  # 头

    def spawn_food(self):
        """生成一个不在蛇身上也不和障碍物重合的随机位置"""
        all_cells = [(r, c) for r in range(ROWS) for c in range(COLS)]
        snake_and_buffer = set(self.snake) | self._buffered_cells(self.snake, OBSTACLE_BUFFER_RADIUS)
        forbidden = snake_and_buffer | set(getattr(self, "obstacles", set()))
        free = [cell for cell in all_cells if cell not in forbidden]
        return random.choice(free) if free else None

    def generate_obstacles(self, count=OBSTACLE_COUNT):
        """随机生成不与蛇重叠的障碍集合(set)，先不考虑食物；食物稍后再刷避开障碍"""
        all_cells = [(r, c) for r in range(ROWS) for c in range(COLS)]
        # 蛇身 + 蛇身缓冲区 作为禁放区
        forbidden = set(self.snake) | self._buffered_cells(self.snake, OBSTACLE_BUFFER_RADIUS)

        candidates = [cell for cell in all_cells if cell not in forbidden]
        k = min(count, len(candidates))
        return set(random.sample(candidates, k)) if k > 0 else set()

    # 画障碍
    def draw_obstacles(self):
        self.canvas.delete("obstacles")
        for (r, c) in getattr(self, "obstacles", set()):
            x1, y1 = c * CELL + 1, r * CELL + 1
            x2, y2 = x1 + CELL - 2, y1 + CELL - 2
            self.canvas.create_rectangle(x1, y1, x2, y2, fill=OBSTACLE_COLOR, outline="",
                                         tags="obstacles")

    # 设置方向（防止直接反向）
    def set_dir(self, dr, dc):
        cur_dr, cur_dc = self.dir
        if (dr, dc) == (-cur_dr, -cur_dc):  # 防止180°掉头
            return
        self.pending_dir = (dr, dc)

    def on_start_click(self):
        """Start 按钮：从标题界面进入游戏（调用现有 restart + 倒计时）"""
        # 如果当前是暂停/结束/初始，都统一走重开流程
        self.restart()  # restart() 里会清画布、重置状态、draw_grid()、draw_all()，并调用 start_countdown(3)

    def toggle_pause(self):
        # 游戏结束时不允许切换
        if getattr(self, "game_over_flag", False):
            return

        self.paused = not getattr(self, "paused", False)

        if self.paused:
            # 显示暂停提示
            self.canvas.create_text(
                COLS * CELL // 2, ROWS * CELL // 2,
                text="PAUSED", fill="yellow",
                font=("Consolas", 20), tags="pause"
            )
        else:
            # 清除暂停提示，并重启循环
            self.canvas.delete("pause")
            self.loop()  # ← 这行很重要：恢复时重新排一个 after 定时器

    # 主循环：定时调用 step()
    def loop(self):
        # 如果游戏结束或暂停，就不更新
        if getattr(self, "paused", False) or getattr(self, "game_over_flag", False):
            return
        self.step()
        self.root.after(self.speed_ms, self.loop)  # ← 使用运行时速度

    #更新速度
    def update_speed_label(self):
        self.lbl_speed.config(text=f"Speed: {self.speed_ms}ms")

    # 单步移动
    def step(self):
        # 更新方向
        self.dir = self.pending_dir
        dr, dc = self.dir
        head_r, head_c = self.snake[-1]
        new_head = (head_r + dr, head_c + dc)

        # 撞墙判断
        if WALLS_SOLID:
            if not (0 <= new_head[0] < ROWS and 0 <= new_head[1] < COLS):
                self.game_over()
                return
        else:
            # 穿墙模式
            new_head = (new_head[0] % ROWS, new_head[1] % COLS)

        # 撞自己判断
        if new_head in self.snake:
            self.game_over()
            return

        # 撞障碍判断
        if new_head in getattr(self, "obstacles", set()):
            self.game_over()
            return

        # 添加新头
        self.snake.append(new_head)

        # 检查是否吃到食物
        if new_head == self.food:
            self.score += 1
            self.eaten += 1

            # 每吃到 N 个食物提速一次
            if self.eaten % SPEED_BOOST_EVERY == 0:
                self.speed_ms = max(SPEED_MIN, self.speed_ms + SPEED_DELTA)
                self.update_speed_label()

            self.update_score()
            self.food = self.spawn_food()  # 生成新食物
            # 不删除尾巴 → 蛇变长
        else:
            # 没吃到 → 正常移动
            self.snake.pop(0)

        self.draw_all()

    def show_leaderboard(self):
        data = _load_history().get("sessions", [])
        if not data:
            msg = "No history yet."
            rows = []
        else:
            rows = sorted(data, key=lambda x: x.get("score", 0), reverse=True)[:TOP_K]
            msg = f"Top {len(rows)} Scores"

        win = tk.Toplevel(self.root)
        win.title("Leaderboard")
        win.configure(bg=BG_COLOR)
        tk.Label(win, text=msg, fg=TEXT_COLOR, bg=BG_COLOR, font=("Consolas", 14)).pack(padx=10, pady=8)

        if rows:
            for i, s in enumerate(rows, 1):
                line = f"{i}. {s['time']}  —  {s['score']}"
                tk.Label(win, text=line, fg=TEXT_COLOR, bg=BG_COLOR, font=("Consolas", 12)).pack(anchor="w", padx=14)
        else:
            tk.Label(win, text="Play a game to create history.", fg=TEXT_COLOR, bg=BG_COLOR,
                     font=("Consolas", 12)).pack(padx=14, pady=6)

        tk.Button(win, text="Close", command=win.destroy, bg="#4c6ef5", fg="white", relief="flat").pack(pady=10)
        win.transient(self.root)
        win.grab_set()

    # 游戏结束显示
    def game_over(self):
        self.game_over_flag = True
        _record_score(self.score)  # ← 新增：保存本局成绩
        # 半透明遮罩
        self.canvas.create_rectangle(0, 0, COLS * CELL, ROWS * CELL,
                                     fill="#000000", stipple="gray25", tags="overlay")
        self.canvas.create_text(COLS * CELL // 2, ROWS * CELL // 2 - 10,
                                text=f"GAME OVER", fill="red", font=("Consolas", 24), tags="overlay")
        self.canvas.create_text(COLS * CELL // 2, ROWS * CELL // 2 + 20,
                                text=f"Score: {self.score}  |  Press R to Restart",
                                fill="#ffffff", font=("Consolas", 14), tags="overlay")
        self.root.update()

    def restart(self):
        """重开游戏"""
        # 清空画布与状态
        self.canvas.delete("all")
        self.canvas.delete("overlay")  # Game Over/倒计时遮罩
        self.canvas.delete("pause")  # 暂停字样
        self.canvas.delete("mode_msg")  # 模式切换提示
        self.paused = False
        self.game_over_flag = False
        self.score = 0

        self.speed_ms = SPEED_MS
        self.eaten = 0
        self.update_speed_label()

        # 初始化蛇与方向
        r, c = ROWS // 2, COLS // 3
        self.snake = [(r, c), (r, c + 1), (r, c + 2)]
        self.dir = (0, 1)
        self.pending_dir = self.dir

        # 重生食物与分数
        self.food = self.spawn_food()
        self.update_score()

        # 重新绘制
        self.draw_grid()
        self.obstacles = self.generate_obstacles()
        self.draw_obstacles()
        self.food = self.spawn_food()
        self.draw_all()

        # ✅ 重新启动循环
        self.start_countdown(3)  # ← 倒计时 3 秒

    def start_countdown(self, n=3):
        """显示 3→2→1 倒计时，结束后启动 loop()"""
        # 清理旧的覆盖/暂停提示
        self.canvas.delete("overlay")
        self.canvas.delete("pause")
        if n <= 0:
            self.game_over_flag = False
            self.paused = False
            self.loop()
            return
        # 半透明黑底 + 数字
        self.canvas.create_rectangle(0, 0, COLS * CELL, ROWS * CELL,
                                     fill="#000000", stipple="gray25", tags="overlay")
        self.canvas.create_text(COLS * CELL // 2, ROWS * CELL // 2,
                                text=str(n), fill="#ffffff",
                                font=("Consolas", 36), tags="overlay")
        # 1 秒后递归
        self.root.after(1000, lambda: (self.canvas.delete("overlay"), self.start_countdown(n - 1)))

    def toggle_wall_mode(self):
        """在撞墙死亡 / 穿墙模式间切换"""
        global WALLS_SOLID
        WALLS_SOLID = not WALLS_SOLID
        mode = "Through Walls" if not WALLS_SOLID else "Solid Walls"
        self.canvas.delete("mode_msg")
        self.canvas.create_text(COLS * CELL // 2, ROWS * CELL // 2,
                                text=f"{mode} Mode",
                                fill="#00ffff", font=("Consolas", 16),
                                tags="mode_msg")
        # 提示文字 1 秒后自动消失
        self.root.after(1000, lambda: self.canvas.delete("mode_msg"))

    def _buffered_cells(self, cells, radius=OBSTACLE_BUFFER_RADIUS):
        """返回 cells 周围(含自身)切比雪夫距离<=radius的格子集合，自动裁剪到边界内"""
        buf = set()
        for (r, c) in cells:
            for dr in range(-radius, radius + 1):
                for dc in range(-radius, radius + 1):
                    rr, cc = r + dr, c + dc
                    if 0 <= rr < ROWS and 0 <= cc < COLS:
                        buf.add((rr, cc))
        return buf

    def run(self):
        self.root.mainloop()

    def update_score(self):
        self.lbl_score.config(text=f"Score: {self.score}")


