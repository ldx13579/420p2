# 围棋核心逻辑模块
from config import BOARD_SIZE, EMPTY, BLACK, WHITE


class GoBoard:
    def __init__(self, size=BOARD_SIZE):
        self.size = size
        self.board = [[EMPTY for _ in range(size)] for _ in range(size)]
        self.current_player = BLACK
        self.move_history = []  # 记录每一步棋 (row, col, color)
        self.captured_stones = {BLACK: 0, WHITE: 0}  # 记录被提吃的棋子数
        self.previous_board = None  # 用于劫争检测
        self.two_passes = False  # 是否连续两个pass
        self.history_stack = []  # 用于悔棋的状态栈

    def _save_state(self):
        state = {
            'board': [row[:] for row in self.board],
            'current_player': self.current_player,
            'captured_stones': self.captured_stones.copy(),
            'previous_board': [row[:] for row in self.previous_board] if self.previous_board else None,
            'two_passes': self.two_passes,
            'move_history': self.move_history.copy()
        }
        self.history_stack.append(state)

    def can_undo(self):
        return len(self.history_stack) > 0

    def undo(self):
        if not self.can_undo():
            return False
        
        state = self.history_stack.pop()
        self.board = state['board']
        self.current_player = state['current_player']
        self.captured_stones = state['captured_stones']
        self.previous_board = state['previous_board']
        self.two_passes = state['two_passes']
        self.move_history = state['move_history']
        return True

    def get(self, row, col):
        if 0 <= row < self.size and 0 <= col < self.size:
            return self.board[row][col]
        return None

    def set(self, row, col, color):
        if 0 <= row < self.size and 0 <= col < self.size:
            self.board[row][col] = color

    def get_neighbors(self, row, col):
        neighbors = []
        for dr, dc in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
            r, c = row + dr, col + dc
            if 0 <= r < self.size and 0 <= c < self.size:
                neighbors.append((r, c))
        return neighbors

    def get_group(self, row, col):
        color = self.get(row, col)
        if color == EMPTY:
            return set()
        
        group = set()
        stack = [(row, col)]
        
        while stack:
            r, c = stack.pop()
            if (r, c) in group:
                continue
            if self.get(r, c) == color:
                group.add((r, c))
                for neighbor in self.get_neighbors(r, c):
                    if neighbor not in group:
                        stack.append(neighbor)
        
        return group

    def get_liberties(self, group):
        liberties = set()
        for row, col in group:
            for neighbor in self.get_neighbors(row, col):
                if self.get(*neighbor) == EMPTY:
                    liberties.add(neighbor)
        return len(liberties)

    def remove_group(self, group):
        for row, col in group:
            color = self.get(row, col)
            self.set(row, col, EMPTY)
            if color != EMPTY:
                self.captured_stones[color] += 1

    def is_valid_move(self, row, col, color):
        if self.get(row, col) != EMPTY:
            return False
        
        test_board = [row[:] for row in self.board]
        self.set(row, col, color)
        
        opponent = WHITE if color == BLACK else BLACK
        
        for neighbor in self.get_neighbors(row, col):
            n_color = self.get(*neighbor)
            if n_color == opponent:
                group = self.get_group(*neighbor)
                if self.get_liberties(group) == 0:
                    self.remove_group(group)
        
        own_group = self.get_group(row, col)
        has_liberty = self.get_liberties(own_group) > 0
        
        is_ko = False
        if self.previous_board:
            is_ko = True
            for r in range(self.size):
                for c in range(self.size):
                    if self.board[r][c] != self.previous_board[r][c]:
                        is_ko = False
                        break
                if not is_ko:
                    break
        
        self.board = test_board
        
        return has_liberty and not is_ko

    def make_move(self, row, col):
        if not self.is_valid_move(row, col, self.current_player):
            return False
        
        self._save_state()
        self.previous_board = [row[:] for row in self.board]
        
        self.set(row, col, self.current_player)
        self.move_history.append((row, col, self.current_player))
        
        opponent = WHITE if self.current_player == BLACK else BLACK
        
        for neighbor in self.get_neighbors(row, col):
            n_color = self.get(*neighbor)
            if n_color == opponent:
                group = self.get_group(*neighbor)
                if self.get_liberties(group) == 0:
                    self.remove_group(group)
        
        self.current_player = opponent
        self.two_passes = False
        
        return True

    def pass_move(self):
        if self.two_passes:
            return False
        
        self._save_state()
        self.previous_board = [row[:] for row in self.board] if self.board else None
        
        self.move_history.append((-1, -1, self.current_player))
        self.current_player = WHITE if self.current_player == BLACK else BLACK
        
        if len(self.move_history) >= 2:
            last1 = self.move_history[-1]
            last2 = self.move_history[-2]
            if last1[0] == -1 and last2[0] == -1:
                self.two_passes = True
                return True
        
        return self.two_passes

    def is_game_over(self):
        return self.two_passes

    def count_territory(self):
        visited = [[False for _ in range(self.size)] for _ in range(self.size)]
        black_territory = 0
        white_territory = 0
        black_stones = 0
        white_stones = 0
        
        for r in range(self.size):
            for c in range(self.size):
                if self.board[r][c] == BLACK:
                    black_stones += 1
                elif self.board[r][c] == WHITE:
                    white_stones += 1
        
        for r in range(self.size):
            for c in range(self.size):
                if not visited[r][c] and self.board[r][c] == EMPTY:
                    territory, owner = self._flood_fill_territory(r, c, visited)
                    if owner == BLACK:
                        black_territory += territory
                    elif owner == WHITE:
                        white_territory += territory
        
        return {
            'black_stones': black_stones,
            'white_stones': white_stones,
            'black_territory': black_territory,
            'white_territory': white_territory,
            'black_total': black_stones + black_territory - self.captured_stones[BLACK],
            'white_total': white_stones + white_territory - self.captured_stones[WHITE] + 6.5
        }

    def _flood_fill_territory(self, start_r, start_c, visited):
        stack = [(start_r, start_c)]
        territory = 0
        borders_black = False
        borders_white = False
        
        while stack:
            r, c = stack.pop()
            if visited[r][c]:
                continue
            if self.board[r][c] != EMPTY:
                if self.board[r][c] == BLACK:
                    borders_black = True
                else:
                    borders_white = True
                continue
            
            visited[r][c] = True
            territory += 1
            
            for neighbor in self.get_neighbors(r, c):
                if not visited[neighbor[0]][neighbor[1]]:
                    stack.append(neighbor)
        
        if borders_black and not borders_white:
            return territory, BLACK
        elif borders_white and not borders_black:
            return territory, WHITE
        else:
            return 0, None

    def get_winner(self):
        scores = self.count_territory()
        if scores['black_total'] > scores['white_total']:
            return BLACK, scores['black_total'] - scores['white_total']
        else:
            return WHITE, scores['white_total'] - scores['black_total']

    def get_legal_moves(self):
        moves = []
        for r in range(self.size):
            for c in range(self.size):
                if self.is_valid_move(r, c, self.current_player):
                    moves.append((r, c))
        return moves

    def copy(self):
        new_board = GoBoard(self.size)
        new_board.board = [row[:] for row in self.board]
        new_board.current_player = self.current_player
        new_board.move_history = self.move_history.copy()
        new_board.captured_stones = self.captured_stones.copy()
        if self.previous_board:
            new_board.previous_board = [row[:] for row in self.previous_board]
        new_board.two_passes = self.two_passes
        new_board.history_stack = self.history_stack.copy()
        return new_board
