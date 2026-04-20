# 围棋AI模块 - Minimax算法
import time
import threading
from config import BLACK, WHITE, EMPTY, BOARD_SIZE, AI_DEPTH
from go_logic import GoBoard


class GoAI:
    def __init__(self, color=WHITE, depth=AI_DEPTH):
        self.color = color
        self.depth = depth
        self.opening_moves = [
            (3, 3), (3, 9), (3, 15),
            (9, 3), (9, 9), (9, 15),
            (15, 3), (15, 9), (15, 15)
        ]
        self._cancelled = False
        self._lock = threading.Lock()

    def cancel(self):
        with self._lock:
            self._cancelled = True

    def is_cancelled(self):
        with self._lock:
            return self._cancelled

    def reset(self):
        with self._lock:
            self._cancelled = False

    def get_move(self, board: GoBoard):
        self.reset()
        move_count = len(board.move_history)
        
        if move_count < 5:
            return self.get_opening_move(board)
        
        best_move = self.minimax_search(board)
        return best_move

    def get_opening_move(self, board: GoBoard):
        for move in self.opening_moves:
            if self.is_cancelled():
                return None
            if board.is_valid_move(move[0], move[1], self.color):
                return move
        
        legal_moves = board.get_legal_moves()
        if legal_moves:
            return legal_moves[0]
        return None

    def minimax_search(self, board: GoBoard):
        if self.is_cancelled():
            return None
        
        best_score = float('-inf')
        best_move = None
        
        legal_moves = self.get_ordered_moves(board)
        
        if not legal_moves:
            return None
        
        for move in legal_moves[:30]:
            if self.is_cancelled():
                return None
            
            new_board = board.copy()
            new_board.make_move(move[0], move[1])
            
            score = self.minimax(
                new_board,
                self.depth - 1,
                float('-inf'),
                float('inf'),
                False
            )
            
            if score > best_score:
                best_score = score
                best_move = move
        
        return best_move

    def minimax(self, board: GoBoard, depth: int, alpha: float, beta: float, maximizing: bool):
        if self.is_cancelled():
            return 0
        
        if depth == 0:
            return self.evaluate(board)
        
        legal_moves = self.get_ordered_moves(board)
        
        if not legal_moves:
            return self.evaluate(board)
        
        if maximizing:
            max_eval = float('-inf')
            for move in legal_moves[:20]:
                if self.is_cancelled():
                    return 0
                
                new_board = board.copy()
                new_board.make_move(move[0], move[1])
                
                eval_score = self.minimax(new_board, depth - 1, alpha, beta, False)
                max_eval = max(max_eval, eval_score)
                
                alpha = max(alpha, eval_score)
                if beta <= alpha:
                    break
            return max_eval
        else:
            min_eval = float('inf')
            for move in legal_moves[:20]:
                if self.is_cancelled():
                    return 0
                
                new_board = board.copy()
                new_board.make_move(move[0], move[1])
                
                eval_score = self.minimax(new_board, depth - 1, alpha, beta, True)
                min_eval = min(min_eval, eval_score)
                
                beta = min(beta, eval_score)
                if beta <= alpha:
                    break
            return min_eval

    def get_ordered_moves(self, board: GoBoard):
        legal_moves = board.get_legal_moves()
        
        scored_moves = []
        for move in legal_moves:
            score = self.move_priority(board, move)
            scored_moves.append((move, score))
        
        scored_moves.sort(key=lambda x: x[1], reverse=True)
        return [move for move, _ in scored_moves]

    def move_priority(self, board: GoBoard, move):
        row, col = move
        priority = 0
        
        priority += self.capture_potential(board, row, col)
        priority += self.defense_priority(board, row, col)
        priority += self.eye_potential(board, row, col)
        priority += self.territory_priority(row, col)
        
        return priority

    def capture_potential(self, board: GoBoard, row, col):
        opponent = WHITE if self.color == BLACK else BLACK
        score = 0
        
        for neighbor in board.get_neighbors(row, col):
            n_color = board.get(*neighbor)
            if n_color == opponent:
                group = board.get_group(*neighbor)
                liberties = board.get_liberties(group)
                if liberties == 1:
                    score += 100
                elif liberties == 2:
                    score += 30
        
        return score

    def defense_priority(self, board: GoBoard, row, col):
        score = 0
        
        for neighbor in board.get_neighbors(row, col):
            n_color = board.get(*neighbor)
            if n_color == self.color:
                group = board.get_group(*neighbor)
                liberties = board.get_liberties(group)
                if liberties == 1:
                    score += 80
                elif liberties == 2:
                    score += 20
        
        return score

    def eye_potential(self, board: GoBoard, row, col):
        score = 0
        friendly_count = 0
        
        for neighbor in board.get_neighbors(row, col):
            if board.get(*neighbor) == self.color:
                friendly_count += 1
        
        if friendly_count >= 3:
            score += 25
        
        return score

    def territory_priority(self, row, col):
        center_dist = min(row, BOARD_SIZE - 1 - row, col, BOARD_SIZE - 1 - col)
        edge_penalty = max(0, 4 - center_dist) * 2
        return -edge_penalty

    def evaluate(self, board: GoBoard):
        if self.is_cancelled():
            return 0
        
        score = 0
        
        score += self.material_score(board)
        score += self.influence_score(board)
        score += self.liberty_score(board)
        score += self.territory_score(board)
        
        if self.color == WHITE:
            return score
        else:
            return -score

    def material_score(self, board: GoBoard):
        black_count = 0
        white_count = 0
        
        for r in range(BOARD_SIZE):
            for c in range(BOARD_SIZE):
                color = board.get(r, c)
                if color == BLACK:
                    black_count += 1
                elif color == WHITE:
                    white_count += 1
        
        black_count -= board.captured_stones[BLACK]
        white_count -= board.captured_stones[WHITE]
        
        return (white_count - black_count) * 10

    def influence_score(self, board: GoBoard):
        black_influence = 0
        white_influence = 0
        
        for r in range(BOARD_SIZE):
            for c in range(BOARD_SIZE):
                color = board.get(r, c)
                if color != EMPTY:
                    influence = self.calculate_influence(board, r, c, color)
                    if color == BLACK:
                        black_influence += influence
                    else:
                        white_influence += influence
        
        return (white_influence - black_influence) * 2

    def calculate_influence(self, board: GoBoard, row, col, color):
        influence = 0
        
        for dr in range(-3, 4):
            for dc in range(-3, 4):
                if dr == 0 and dc == 0:
                    continue
                
                r, c = row + dr, col + dc
                if 0 <= r < BOARD_SIZE and 0 <= c < BOARD_SIZE:
                    dist = max(abs(dr), abs(dc))
                    influence += 1.0 / (dist * dist)
        
        return influence

    def liberty_score(self, board: GoBoard):
        black_liberties = 0
        white_liberties = 0
        visited = set()
        
        for r in range(BOARD_SIZE):
            for c in range(BOARD_SIZE):
                color = board.get(r, c)
                if color != EMPTY and (r, c) not in visited:
                    group = board.get_group(r, c)
                    visited.update(group)
                    
                    liberties = board.get_liberties(group)
                    
                    if color == BLACK:
                        if liberties == 1:
                            black_liberties -= 50
                        elif liberties == 2:
                            black_liberties -= 10
                        else:
                            black_liberties += liberties
                    else:
                        if liberties == 1:
                            white_liberties -= 50
                        elif liberties == 2:
                            white_liberties -= 10
                        else:
                            white_liberties += liberties
        
        return (white_liberties - black_liberties)

    def territory_score(self, board: GoBoard):
        scores = board.count_territory()
        
        black_total = scores['black_total']
        white_total = scores['white_total']
        
        return (white_total - black_total) * 5
