# 明日方舟：终末地 卡池参数配置
# Arknights: Endfield Gacha Parameters

# ============================================================
# 角色池（特许寻访）
# ============================================================

# 基础概率
CHAR_RATE_6STAR = 0.008       # 6★ 基础概率 0.8%
CHAR_RATE_5STAR = 0.08        # 5★ 基础概率 8.0%
CHAR_RATE_4STAR = 0.912       # 4★ 基础概率 91.2%

# 软保底
CHAR_SOFT_PITY_START = 65     # 连续65次未出6★后开始递增
CHAR_SOFT_PITY_INCREASE = 0.05  # 每抽增加5%

# 硬保底
CHAR_HARD_PITY = 80           # 80抽必出6★（跨池继承）

# UP概率
CHAR_UP_RATE = 0.50           # 6★中50%为UP角色（无大保底）

# 120抽硬保底
CHAR_UP_GUARANTEE = 120       # 前120抽必得UP角色（仅一次）

# 240抽信物
CHAR_TOKEN_MILESTONE = 240    # 每240抽获得1个UP信物

# 加急招募
CHAR_RUSH_TRIGGER = 30        # 累计30抽触发
CHAR_RUSH_PULLS = 10          # 10次免费抽（不计入保底/240计数）

# 10抽保底
CHAR_5STAR_PITY = 10          # 每10抽必出5★+

# 干员池大小
CHAR_POOL_6STAR = 8           # 6★干员总数（含1 UP）
CHAR_POOL_5STAR = 9           # 5★干员总数
CHAR_POOL_4STAR = 5           # 4★干员总数

# 满潜所需份数（首次获取+6潜能）
CHAR_MAX_POTENTIAL = 7        # 6★/5★满潜需7份
CHAR_4STAR_MAX_POTENTIAL = 7  # 4★满潜需7份

# ============================================================
# 武器池（武库申领）
# ============================================================

# 每次申领件数
WEAPON_CLAIM_SIZE = 10        # 每次申领10件武器

# 基础概率（每件武器）
WEAPON_RATE_6STAR = 0.04      # 6★ 基础概率 4%
WEAPON_RATE_5STAR = 0.15      # 5★ 基础概率 15%
WEAPON_RATE_4STAR = 0.81      # 4★ 基础概率 81%

# 6★硬保底（循环）
WEAPON_6STAR_PITY = 40        # 连续40件武器无6★则强制出（每4次申领）

# UP概率
WEAPON_UP_RATE = 0.25         # 6★中25%为UP武器

# UP硬保底（仅一次）
WEAPON_UP_GUARANTEE_CLAIMS = 8  # 连续8次申领无UP 6★武器则强制出

# 每次申领保底
WEAPON_5STAR_GUARANTEE = True  # 每次申领10件中必含5★+

# 里程碑UP武器
WEAPON_MILESTONE_FIRST = 18   # 第18次申领获得首个UP武器
WEAPON_MILESTONE_INTERVAL = 16  # 之后每16次申领获得1个UP武器（18, 34, 50, 66, 82...）

# ============================================================
# 资源产出
# ============================================================

# 角色池 → 武库配额
WUKU_FROM_6STAR = 2000
WUKU_FROM_5STAR = 200
WUKU_FROM_4STAR = 20

# 角色重复 → 保障配额
BAOZHANG_FROM_DUP_6STAR = 50
BAOZHANG_FROM_DUP_5STAR_PRE_MAX = 10   # 未满潜
BAOZHANG_FROM_DUP_5STAR_POST_MAX = 20  # 已满潜
BAOZHANG_FROM_DUP_4STAR_POST_MAX = 5   # 已满潜

# 武器池 → 集成配额
JICHENG_FROM_6STAR_WEAPON = 50
JICHENG_FROM_5STAR_WEAPON = 10

# ============================================================
# 配额兑换
# ============================================================

BAOZHANG_PER_TICKET = 25      # 25保障配额 = 1张角色抽卡券（无限量）
JICHENG_PER_UP_TICKET = 70    # 70集成配额 = 1张UP角色抽卡券
JICHENG_UP_TICKET_LIMIT = 5   # UP角色抽卡券限5张

# 武库配额 → 武器申领（独立池）
WUKU_PER_WEAPON_CLAIM = 1980  # 1980武库配额 = 1次武器申领

# ============================================================
# 模拟参数
# ============================================================

SIMULATION_COUNT = 200000     # 每个目标组合的模拟次数
