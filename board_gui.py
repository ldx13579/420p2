# 棋盘GUI绘制模块
import tkinter as tk
from tkinter import messagebox
from config import BOARD_SIZE, BLACK, WHITE, EMPTY
from go_logic import GoBoard


class BoardCanvas(tk.Canvas):
    def __init__(self, parent, board: GoBoard, **kwargs):
        super().__init__(parent, **kwargs)
        self.board = board
        self.cell_size = 30
        self.margin = 40
        self.hover_pos = None
        self.last_move = None
        
        self.configure(bg='#DEB887')
        self.bind('<Configure>', self.on_resize)
        self.bind('<Motion>', self.on_motion)
        self.bind('<Leave>', self.on_leave)
        self.bind('<Button-1>', self.on_click)
        
        self.draw_board()

    def calculate_cell_size(self):
        width = self.winfo_width()
        height = self.winfo_height()
        if width < 100 or height < 100:
            return 30
        
        available_width = width - 2 * self.margin
        available_height = height - 2 * self.margin
        cell_size = min(available_width // (BOARD_SIZE - 1), available_height // (BOARD_SIZE - 1))
        return max(15, cell_size)

    def get_board_coords(self, x, y):
        cell_size = self.calculate_cell_size()
        col = round((x - self.margin) / cell_size)
        row = round((y - self.margin) / cell_size)
        
        if 0 <= row < BOARD_SIZE and 0 <= col < BOARD_SIZE:
            return row, col
        return None

    def get_pixel_coords(self, row, col):
        cell_size = self.calculate_cell_size()
        x = self.margin + col * cell_size
        y = self.margin + row * cell_size
        return x, y

    def on_resize(self, event):
        self.draw_board()

    def on_motion(self, event):
        pos = self.get_board_coords(event.x, event.y)
        if pos != self.hover_pos:
            self.hover_pos = pos
            self.draw_board()

    def on_leave(self, event):
        self.hover_pos = None
        self.draw_board()

    def on_click(self, event):
        pos = self.get_board_coords(event.x, event.y)
        if pos:
            row, col = pos
            self.last_click_pos = (row, col)
            self.event_generate('<<BoardClick>>')

    def draw_board(self):
        self.delete('all')
        cell_size = self.calculate_cell_size()
        
        self.draw_grid_lines(cell_size)
        self.draw_star_points(cell_size)
        self.draw_coordinate_labels(cell_size)
        self.draw_stones(cell_size)
        self.draw_last_move_indicator(cell_size)
        self.draw_hover_indicator(cell_size)

    def draw_grid_lines(self, cell_size):
        for i in range(BOARD_SIZE):
            x1 = self.margin
            y1 = self.margin + i * cell_size
            x2 = self.margin + (BOARD_SIZE - 1) * cell_size
            y2 = y1
            self.create_line(x1, y1, x2, y2, fill='#000000', width=1)
            
            x1 = self.margin + i * cell_size
            y1 = self.margin
            x2 = x1
            y2 = self.margin + (BOARD_SIZE - 1) * cell_size
            self.create_line(x1, y1, x2, y2, fill='#000000', width=1)

    def draw_star_points(self, cell_size):
        star_points = []
        for i in [3, 9, 15]:
            for j in [3, 9, 15]:
                star_points.append((i, j))
        
        for row, col in star_points:
            x, y = self.get_pixel_coords(row, col)
            r = cell_size // 8
            self.create_oval(x - r, y - r, x + r, y + r, fill='#000000', outline='#000000')

    def draw_coordinate_labels(self, cell_size):
        labels_top = 'ABCDEFGHJKLMNOPQRST'
        labels_side = '19181716151413121110987654321'
        
        for i in range(BOARD_SIZE):
            x = self.margin + i * cell_size
            self.create_text(x, self.margin // 2, text=labels_top[i], font=('Arial', 8))
            self.create_text(x, self.margin + (BOARD_SIZE - 1) * cell_size + self.margin // 2, 
                           text=labels_top[i], font=('Arial', 8))
        
        for i in range(BOARD_SIZE):
            y = self.margin + i * cell_size
            label = labels_side[i*2:i*2+2] if i < 9 else labels_side[i+9]
            self.create_text(self.margin // 2, y, text=label, font=('Arial', 8))
            self.create_text(self.margin + (BOARD_SIZE - 1) * cell_size + self.margin // 2, y,
                           text=label, font=('Arial', 8))

    def draw_stones(self, cell_size):
        stone_radius = cell_size // 2 - 2
        
        for row in range(BOARD_SIZE):
            for col in range(BOARD_SIZE):
                color = self.board.get(row, col)
                if color != EMPTY:
                    x, y = self.get_pixel_coords(row, col)
                    self.draw_stone_with_shadow(x, y, stone_radius, color)

    def draw_stone_with_shadow(self, x, y, radius, color):
        shadow_offset = radius // 6
        self.create_oval(
            x - radius + shadow_offset,
            y - radius + shadow_offset,
            x + radius + shadow_offset,
            y + radius + shadow_offset,
            fill='#333333',
            outline='#222222',
            tags='shadow'
        )
        
        if color == BLACK:
            self.create_oval(
                x - radius, y - radius,
                x + radius, y + radius,
                fill='#000000',
                outline='#000000'
            )
            highlight_radius = radius // 3
            highlight_offset = radius // 4
            self.create_oval(
                x - highlight_radius - highlight_offset,
                y - highlight_radius - highlight_offset,
                x + highlight_radius - highlight_offset,
                y + highlight_radius - highlight_offset,
                fill='#444444',
                outline=''
            )
        else:
            self.create_oval(
                x - radius, y - radius,
                x + radius, y + radius,
                fill='#FFFFFF',
                outline='#CCCCCC'
            )
            highlight_radius = radius // 3
            highlight_offset = radius // 4
            self.create_oval(
                x - highlight_radius - highlight_offset,
                y - highlight_radius - highlight_offset,
                x + highlight_radius - highlight_offset,
                y + highlight_radius - highlight_offset,
                fill='#EEEEEE',
                outline=''
            )

    def draw_last_move_indicator(self, cell_size):
        if self.last_move:
            row, col = self.last_move
            x, y = self.get_pixel_coords(row, col)
            indicator_radius = cell_size // 6
            
            color = self.board.get(row, col)
            indicator_color = '#FFFFFF' if color == BLACK else '#000000'
            
            self.create_oval(
                x - indicator_radius, y - indicator_radius,
                x + indicator_radius, y + indicator_radius,
                fill=indicator_color,
                outline=indicator_color,
                tags='last_move'
            )

    def draw_hover_indicator(self, cell_size):
        if self.hover_pos:
            row, col = self.hover_pos
            if self.board.get(row, col) == EMPTY:
                x, y = self.get_pixel_coords(row, col)
                stone_radius = cell_size // 2 - 2
                
                color = '#000000' if self.board.current_player == BLACK else '#FFFFFF'
                
                self.create_oval(
                    x - stone_radius, y - stone_radius,
                    x + stone_radius, y + stone_radius,
                    fill=color,
                    outline=color,
                    stipple='gray50',
                    tags='hover'
                )

    def refresh(self):
        self.draw_board()

    def set_last_move(self, row, col):
        self.last_move = (row, col)
