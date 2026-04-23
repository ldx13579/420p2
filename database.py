# 数据库操作模块
import pyodbc
from datetime import datetime
from config import DB_CONFIG, BLACK, WHITE
from go_logic import GoBoard


class DatabaseManager:
    def __init__(self):
        self.connection = None
        self.connect()

    def connect(self):
        try:
            self.connection = pyodbc.connect(
                f'DRIVER={DB_CONFIG["driver"]};'
                f'SERVER={DB_CONFIG["server"]};'
                f'DATABASE={DB_CONFIG["database"]};'
                f'Trusted_Connection={DB_CONFIG["trusted_connection"]};'
            )
            print("数据库连接成功")
        except pyodbc.Error as e:
            print(f"数据库连接失败: {e}")
            self.connection = None

    def create_tables(self):
        if not self.connection:
            print("无法创建表：数据库未连接")
            return False
        
        try:
            cursor = self.connection.cursor()
            
            cursor.execute('''
                IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='Games' AND xtype='U')
                CREATE TABLE Games (
                    game_id INT PRIMARY KEY IDENTITY(1,1),
                    game_date DATETIME NOT NULL,
                    player_black NVARCHAR(50),
                    player_white NVARCHAR(50),
                    result NVARCHAR(20),
                    komi FLOAT DEFAULT 6.5,
                    total_moves INT DEFAULT 0,
                    created_at DATETIME DEFAULT GETDATE()
                )
            ''')
            
            cursor.execute('''
                IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='Moves' AND xtype='U')
                CREATE TABLE Moves (
                    move_id INT PRIMARY KEY IDENTITY(1,1),
                    game_id INT NOT NULL,
                    move_number INT NOT NULL,
                    row INT,
                    col INT,
                    color INT NOT NULL,
                    is_pass BIT DEFAULT 0,
                    FOREIGN KEY (game_id) REFERENCES Games(game_id)
                )
            ''')
            
            self.connection.commit()
            cursor.close()
            print("数据库表创建成功")
            return True
            
        except pyodbc.Error as e:
            print(f"创建表失败: {e}")
            return False

    def save_game(self, board: GoBoard, player_black='玩家', player_white='AI'):
        if not self.connection:
            print("无法保存游戏：数据库未连接")
            return None
        
        try:
            cursor = self.connection.cursor()
            
            winner, margin = board.get_winner()
            result = '黑胜' if winner == BLACK else '白胜'
            result += f' {margin}子'
            
            cursor.execute('''
                INSERT INTO Games (game_date, player_black, player_white, result, komi, total_moves)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (datetime.now(), player_black, player_white, result, 6.5, len(board.move_history)))
            
            cursor.execute('SELECT SCOPE_IDENTITY()')
            game_id = cursor.fetchone()[0]
            
            for move_num, move in enumerate(board.move_history, 1):
                row, col, color = move
                is_pass = (row == -1 and col == -1)
                
                cursor.execute('''
                    INSERT INTO Moves (game_id, move_number, row, col, color, is_pass)
                    VALUES (?, ?, ?, ?, ?, ?)
                ''', (game_id, move_num, row if not is_pass else None, col if not is_pass else None, color, is_pass))
            
            self.connection.commit()
            cursor.close()
            print(f"游戏已保存，ID: {game_id}")
            return game_id
            
        except pyodbc.Error as e:
            print(f"保存游戏失败: {e}")
            return None

    def update_game(self, game_id: int, board: GoBoard, player_black='玩家', player_white='AI'):
        if not self.connection:
            print("无法更新游戏：数据库未连接")
            return False
        
        try:
            cursor = self.connection.cursor()
            
            winner, margin = board.get_winner()
            result = '黑胜' if winner == BLACK else '白胜'
            result += f' {margin}子'
            
            cursor.execute('DELETE FROM Moves WHERE game_id = ?', (game_id,))
            
            cursor.execute('''
                UPDATE Games 
                SET game_date = ?, player_black = ?, player_white = ?, 
                    result = ?, total_moves = ?
                WHERE game_id = ?
            ''', (datetime.now(), player_black, player_white, result, len(board.move_history), game_id))
            
            for move_num, move in enumerate(board.move_history, 1):
                row, col, color = move
                is_pass = (row == -1 and col == -1)
                
                cursor.execute('''
                    INSERT INTO Moves (game_id, move_number, row, col, color, is_pass)
                    VALUES (?, ?, ?, ?, ?, ?)
                ''', (game_id, move_num, row if not is_pass else None, col if not is_pass else None, color, is_pass))
            
            self.connection.commit()
            cursor.close()
            print(f"游戏已更新，ID: {game_id}, 手数: {len(board.move_history)}")
            return True
            
        except pyodbc.Error as e:
            print(f"更新游戏失败: {e}")
            return False

    def load_game(self, game_id):
        if not self.connection:
            print("无法加载游戏：数据库未连接")
            return None
        
        try:
            cursor = self.connection.cursor()
            
            cursor.execute('''
                SELECT game_id, game_date, player_black, player_white, result, total_moves
                FROM Games WHERE game_id = ?
            ''', (game_id,))
            
            game_row = cursor.fetchone()
            if not game_row:
                print("找不到该游戏")
                return None
            
            cursor.execute('''
                SELECT row, col, color, is_pass, move_number
                FROM Moves WHERE game_id = ?
                ORDER BY move_number
            ''', (game_id,))
            
            moves = cursor.fetchall()
            
            board = GoBoard()
            for move in moves:
                row, col, color, is_pass, move_num = move
                if is_pass:
                    board.pass_move()
                else:
                    board.make_move(row, col)
            
            cursor.close()
            
            return {
                'game_id': game_row[0],
                'game_date': game_row[1],
                'player_black': game_row[2],
                'player_white': game_row[3],
                'result': game_row[4],
                'board': board
            }
            
        except pyodbc.Error as e:
            print(f"加载游戏失败: {e}")
            return None

    def get_all_games(self):
        if not self.connection:
            print("无法获取游戏列表：数据库未连接")
            return []
        
        try:
            cursor = self.connection.cursor()
            
            cursor.execute('''
                SELECT game_id, game_date, player_black, player_white, result, total_moves
                FROM Games ORDER BY game_date DESC
            ''')
            
            games = []
            for row in cursor.fetchall():
                games.append({
                    'game_id': row[0],
                    'game_date': row[1],
                    'player_black': row[2],
                    'player_white': row[3],
                    'result': row[4],
                    'total_moves': row[5]
                })
            
            cursor.close()
            return games
            
        except pyodbc.Error as e:
            print(f"获取游戏列表失败: {e}")
            return []

    def delete_game(self, game_id):
        if not self.connection:
            print("无法删除游戏：数据库未连接")
            return False
        
        try:
            cursor = self.connection.cursor()
            
            cursor.execute('DELETE FROM Moves WHERE game_id = ?', (game_id,))
            cursor.execute('DELETE FROM Games WHERE game_id = ?', (game_id,))
            
            self.connection.commit()
            cursor.close()
            print(f"游戏 {game_id} 已删除")
            return True
            
        except pyodbc.Error as e:
            print(f"删除游戏失败: {e}")
            return False

    def close(self):
        if self.connection:
            self.connection.close()
            print("数据库连接已关闭")


def create_database():
    try:
        conn = pyodbc.connect(
            f'DRIVER={DB_CONFIG["driver"]};'
            f'SERVER={DB_CONFIG["server"]};'
            f'Trusted_Connection=yes;'
            f'autocommit=True'
        )
        
        cursor = conn.cursor()
        cursor.execute(f'''
            IF NOT EXISTS (SELECT name FROM sys.databases WHERE name = 'GoGameDB')
            CREATE DATABASE GoGameDB
        ''')
        
        cursor.close()
        conn.close()
        print("数据库创建成功")
        return True
        
    except pyodbc.Error as e:
        print(f"创建数据库失败: {e}")
        return False
