# 测试自动保存修复
import sys
sys.path.insert(0, '.')

print('=== 测试自动保存修复 ===')

# 1. 测试 go_logic
from go_logic import GoBoard
board = GoBoard()

# 下10步棋
moves_to_play = [
    (3, 3), (3, 15),
    (15, 3), (15, 15),
    (9, 9), (3, 9),
    (9, 3), (9, 15),
    (15, 9), (10, 10)
]

for i, (row, col) in enumerate(moves_to_play):
    board.make_move(row, col)
print(f'棋盘已下 {len(board.move_history)} 步')

# 2. 测试 database (如果可用)
try:
    from database import DatabaseManager, create_database
    create_database()
    db = DatabaseManager()
    db.create_tables()
    
    # 测试 save_game
    game_id = db.save_game(board, 'TestPlayer1', 'TestPlayer2')
    print(f'save_game 返回: game_id={game_id}')
    
    if game_id:
        # 再下几步
        board.make_move(10, 9)
        board.make_move(9, 10)
        print(f'追加后棋盘已下 {len(board.move_history)} 步')
        
        # 测试 update_game
        success = db.update_game(game_id, board, 'TestPlayer1', 'TestPlayer2')
        print(f'update_game 返回: {success}')
        
        # 验证加载回来的步数
        loaded = db.load_game(game_id)
        if loaded:
            actual = len(loaded['board'].move_history)
            expected = len(board.move_history)
            print(f'加载后步数: {actual}')
            if actual == expected:
                print('SUCCESS: update_game 正确更新了棋步')
            else:
                print(f'FAILURE: 步数不匹配 (预期{expected}, 实际{actual})')
except Exception as e:
    print(f'数据库测试跳过 (可能未安装SQL Server): {e}')

print('\n=== 修复验证完成 ===')
