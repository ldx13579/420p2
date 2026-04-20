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
AI_DEPTH = 3  # Minimax搜索深度
AI_TIMEOUT = 5  # AI思考超时时间（秒）

# 棋子颜色常量
EMPTY = 0
BLACK = 1
WHITE = 2

# 游戏状态
GAME_PLAYING = 0
GAME_FINISHED = 1

# SGF导出配置
SGF_ENCODING = 'UTF-8'
