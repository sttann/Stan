# 网格 & 速度
ROWS, COLS = 20, 20
CELL = 24

WALLS_SOLID = True  # True=撞墙死, False=穿墙

# 颜色
BG_COLOR = "#111417"
SNAKE_HEAD = "#4ade80"
SNAKE_BODY = "#22c55e"
FOOD_COLOR = "#f97316"
GRID_COLOR = "#1f2937"
TEXT_COLOR = "#e6edf3"

# 速度与提速策略
SPEED_MS = 140          # 初始速度（越小越快）
SPEED_BOOST_EVERY = 5   # 每吃 N 个食物提速一次
SPEED_DELTA = -6        # 每次提速调整的毫秒数（负数表示更快）
SPEED_MIN = 60          # 速度下限，避免太快

# 障碍
OBSTACLE_COUNT = 10          # 随机障碍数量，可按难度调整
OBSTACLE_COLOR = "#64748b"   # 障碍块颜色
OBSTACLE_BUFFER_RADIUS = 2  # 以蛇身为中心，切比雪夫距离<=2的一圈不放障碍