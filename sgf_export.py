# SGF格式棋谱导出模块
from datetime import datetime
from config import BLACK, WHITE, BOARD_SIZE, SGF_ENCODING
from go_logic import GoBoard


class SGFExporter:
    @staticmethod
    def export(board: GoBoard, filepath, player_black='玩家', player_white='AI'):
        try:
            with open(filepath, 'w', encoding=SGF_ENCODING) as f:
                f.write(SGFExporter._generate_sgf_content(board, player_black, player_white))
            print(f"SGF文件已导出: {filepath}")
            return True
        except Exception as e:
            print(f"SGF导出失败: {e}")
            return False

    @staticmethod
    def _generate_sgf_content(board: GoBoard, player_black, player_white):
        lines = []
        
        lines.append('(')
        
        game_info = []
        game_info.append('GM[1]')
        game_info.append('FF[4]')
        game_info.append(f'SZ[{BOARD_SIZE}]')
        game_info.append(f'CA[{SGF_ENCODING}]')
        game_info.append(f'PB[{player_black}]')
        game_info.append(f'PW[{player_white}]')
        game_info.append(f'KM[6.5]')
        game_info.append(f'DT[{datetime.now().strftime("%Y-%m-%d")}]')
        
        if board.is_game_over():
            winner, margin = board.get_winner()
            if winner == BLACK:
                game_info.append(f'RE[B+{margin:.1f}]')
            else:
                game_info.append(f'RE[W+{margin:.1f}]')
        
        lines.append(';' + ''.join(game_info))
        
        for move_num, move in enumerate(board.move_history, 1):
            row, col, color = move
            
            if row == -1 and col == -1:
                if color == BLACK:
                    lines.append(';B[]')
                else:
                    lines.append(';W[]')
            else:
                sgf_col = SGFExporter._coord_to_sgf(col)
                sgf_row = SGFExporter._coord_to_sgf(row)
                
                if color == BLACK:
                    lines.append(f';B[{sgf_col}{sgf_row}]')
                else:
                    lines.append(f';W[{sgf_col}{sgf_row}]')
        
        lines.append(')')
        
        return '\n'.join(lines)

    @staticmethod
    def _coord_to_sgf(coord):
        if coord < 26:
            return chr(ord('a') + coord)
        else:
            return chr(ord('A') + coord - 26)

    @staticmethod
    def import_sgf(filepath):
        try:
            with open(filepath, 'r', encoding=SGF_ENCODING) as f:
                content = f.read()
            
            return SGFExporter._parse_sgf_content(content)
        except Exception as e:
            print(f"SGF导入失败: {e}")
            return None

    @staticmethod
    def _parse_sgf_content(content):
        content = content.strip()
        if not content.startswith('(') or not content.endswith(')'):
            return None
        
        content = content[1:-1].strip()
        
        board = GoBoard()
        player_black = '黑方'
        player_white = '白方'
        
        tokens = SGFExporter._tokenize(content)
        
        for token in tokens:
            if token.startswith('PB['):
                player_black = SGFExporter._extract_value(token)
            elif token.startswith('PW['):
                player_white = SGFExporter._extract_value(token)
            elif token.startswith('B['):
                move_str = SGFExporter._extract_value(token)
                if move_str:
                    col = SGFExporter._sgf_to_coord(move_str[0])
                    row = SGFExporter._sgf_to_coord(move_str[1])
                    if board.make_move(row, col):
                        pass
            elif token.startswith('W['):
                move_str = SGFExporter._extract_value(token)
                if move_str:
                    col = SGFExporter._sgf_to_coord(move_str[0])
                    row = SGFExporter._sgf_to_coord(move_str[1])
                    if board.make_move(row, col):
                        pass
        
        return {
            'board': board,
            'player_black': player_black,
            'player_white': player_white
        }

    @staticmethod
    def _tokenize(content):
        tokens = []
        current = ''
        bracket_depth = 0
        
        for char in content:
            if char == '[':
                bracket_depth += 1
                current += char
            elif char == ']':
                bracket_depth -= 1
                current += char
                if bracket_depth == 0:
                    if current:
                        tokens.append(current)
                    current = ''
            elif bracket_depth > 0:
                current += char
            elif char == ';':
                if current:
                    tokens.append(current)
                current = ''
            else:
                if char not in '\n\r\t ':
                    current += char
        
        if current:
            tokens.append(current)
        
        return tokens

    @staticmethod
    def _extract_value(token):
        start = token.find('[')
        end = token.rfind(']')
        if start != -1 and end != -1:
            return token[start+1:end]
        return ''

    @staticmethod
    def _sgf_to_coord(char):
        if 'a' <= char <= 'z':
            return ord(char) - ord('a')
        elif 'A' <= char <= 'Z':
            return ord(char) - ord('A') + 26
        return 0
