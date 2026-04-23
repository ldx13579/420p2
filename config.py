# 围棋程序配置文件

# 棋盘配置
BOARD_SIZE = 19  # 19路棋盘

# 数据库配置
DB_CONFIG = {
    'driver': '{SQL Server}',
    'server': 'localhost\\SQLEXPRESS',
    'database': 'GoGameDB',
    'trusted_connection': 'yes'
}

# AI配置
AI_TIMEOUT = 5  # AI思考超时时间（秒）

# AI难度配置
AI_DIFFICULTY = {
    '简单': {'depth': 2, 'name': '简单'},
    '中等': {'depth': 3, 'name': '中等'},
    '困难': {'depth': 4, 'name': '困难'}
}

# 自动保存配置
AUTO_SAVE_INTERVAL = 10  # 每10步自动保存

# 棋子颜色常量
EMPTY = 0
BLACK = 1
WHITE = 2

# 游戏状态
GAME_PLAYING = 0
GAME_FINISHED = 1

# SGF导出配置
SGF_ENCODING = 'UTF-8'
