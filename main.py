# 围棋对弈程序 - 主程序
import tkinter as tk
from tkinter import messagebox, filedialog, simpledialog, ttk
from threading import Thread
from config import BLACK, WHITE, BOARD_SIZE, AI_DIFFICULTY, AUTO_SAVE_INTERVAL
from go_logic import GoBoard
from board_gui import BoardCanvas
from go_ai import GoAI
from database import DatabaseManager, create_database
from sgf_export import SGFExporter


class GoGameApp:
    def __init__(self, root):
        self.root = root
        self.root.title("围棋对弈程序")
        self.root.geometry("1000x750")
        self.root.minsize(800, 600)
        
        self.board = None
        self.board_canvas = None
        self.ai = None
        self.db_manager = None
        self.game_mode = 'pvp'
        self.ai_color = WHITE
        self.ai_difficulty = '中等'
        self.is_ai_thinking = False
        self.is_game_over = False
        self.game_generation = 0
        self.ai_thread = None
        self.auto_save_game_id = None
        self.last_auto_save_move = 0
        
        self.create_menu()
        self.create_main_layout()
        self.init_database()
        self.new_game()

    def create_menu(self):
        menubar = tk.Menu(self.root)
        
        game_menu = tk.Menu(menubar, tearoff=0)
        game_menu.add_command(label="新游戏 (玩家vs玩家)", command=lambda: self.new_game(mode='pvp'))
        game_menu.add_separator()
        
        ai_menu = tk.Menu(game_menu, tearoff=0)
        ai_menu.add_radiobutton(label="简单 (深度2)", variable=lambda: self.ai_difficulty, value='简单', 
                                 command=lambda: self.set_difficulty('简单'))
        ai_menu.add_radiobutton(label="中等 (深度3)", variable=lambda: self.ai_difficulty, value='中等',
                                 command=lambda: self.set_difficulty('中等'))
        ai_menu.add_radiobutton(label="困难 (深度4)", variable=lambda: self.ai_difficulty, value='困难',
                                 command=lambda: self.set_difficulty('困难'))
        game_menu.add_cascade(label="AI难度选择", menu=ai_menu)
        
        game_menu.add_command(label="新游戏 (玩家执黑vsAI)", 
                              command=lambda: self.new_game(mode='ai', ai_color=WHITE))
        game_menu.add_command(label="新游戏 (玩家执白vsAI)", 
                              command=lambda: self.new_game(mode='ai', ai_color=BLACK))
        game_menu.add_separator()
        game_menu.add_command(label="悔棋", command=self.undo_move)
        game_menu.add_command(label="Pass一手", command=self.pass_move)
        game_menu.add_command(label="认输", command=self.resign_game)
        game_menu.add_separator()
        game_menu.add_command(label="退出", command=self.root.quit)
        menubar.add_cascade(label="游戏", menu=game_menu)
        
        file_menu = tk.Menu(menubar, tearoff=0)
        file_menu.add_command(label="导出SGF棋谱", command=self.export_sgf)
        file_menu.add_command(label="导入SGF棋谱", command=self.import_sgf)
        file_menu.add_separator()
        file_menu.add_command(label="保存到数据库", command=self.save_to_database)
        file_menu.add_command(label="从数据库加载", command=self.load_from_database)
        menubar.add_cascade(label="文件", menu=file_menu)
        
        help_menu = tk.Menu(menubar, tearoff=0)
        help_menu.add_command(label="关于", command=self.show_about)
        help_menu.add_command(label="规则说明", command=self.show_rules)
        menubar.add_cascade(label="帮助", menu=help_menu)
        
        self.root.config(menu=menubar)

    def create_main_layout(self):
        main_frame = tk.Frame(self.root)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        left_frame = tk.Frame(main_frame)
        left_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        self.board_canvas = BoardCanvas(left_frame, GoBoard())
        self.board_canvas.pack(fill=tk.BOTH, expand=True)
        self.board_canvas.bind('<<BoardClick>>', self.on_board_click)
        
        right_frame = tk.Frame(main_frame, width=230)
        right_frame.pack(side=tk.RIGHT, fill=tk.Y, padx=(5, 0))
        right_frame.pack_propagate(False)
        
        status_frame = tk.LabelFrame(right_frame, text="游戏状态", padx=5, pady=5)
        status_frame.pack(fill=tk.X, pady=5)
        
        tk.Label(status_frame, text="当前玩家:").grid(row=0, column=0, sticky=tk.W)
        self.current_player_label = tk.Label(status_frame, text="黑方", font=('Arial', 10, 'bold'))
        self.current_player_label.grid(row=0, column=1, sticky=tk.W)
        
        tk.Label(status_frame, text="手数:").grid(row=1, column=0, sticky=tk.W)
        self.move_count_label = tk.Label(status_frame, text="0")
        self.move_count_label.grid(row=1, column=1, sticky=tk.W)
        
        tk.Label(status_frame, text="AI难度:").grid(row=2, column=0, sticky=tk.W)
        self.difficulty_label = tk.Label(status_frame, text="中等")
        self.difficulty_label.grid(row=2, column=1, sticky=tk.W)
        
        tk.Label(status_frame, text="黑方被提:").grid(row=3, column=0, sticky=tk.W)
        self.black_captured_label = tk.Label(status_frame, text="0")
        self.black_captured_label.grid(row=3, column=1, sticky=tk.W)
        
        tk.Label(status_frame, text="白方被提:").grid(row=4, column=0, sticky=tk.W)
        self.white_captured_label = tk.Label(status_frame, text="0")
        self.white_captured_label.grid(row=4, column=1, sticky=tk.W)
        
        analysis_frame = tk.LabelFrame(right_frame, text="形势判断", padx=5, pady=5)
        analysis_frame.pack(fill=tk.BOTH, expand=True, pady=5)
        
        tk.Label(analysis_frame, text="黑方估算:").grid(row=0, column=0, sticky=tk.W)
        self.black_territory_label = tk.Label(analysis_frame, text="计算中...", fg='black')
        self.black_territory_label.grid(row=0, column=1, sticky=tk.W)
        
        tk.Label(analysis_frame, text="白方估算:").grid(row=1, column=0, sticky=tk.W)
        self.white_territory_label = tk.Label(analysis_frame, text="计算中...", fg='white', bg='gray')
        self.white_territory_label.grid(row=1, column=1, sticky=tk.W)
        
        tk.Label(analysis_frame, text="当前领先:").grid(row=2, column=0, sticky=tk.W)
        self.lead_label = tk.Label(analysis_frame, text="-")
        self.lead_label.grid(row=2, column=1, sticky=tk.W)
        
        tk.Label(analysis_frame, text="胜率估算:").grid(row=3, column=0, sticky=tk.W)
        self.winrate_label = tk.Label(analysis_frame, text="-")
        self.winrate_label.grid(row=3, column=1, sticky=tk.W)
        
        control_frame = tk.LabelFrame(right_frame, text="操作", padx=5, pady=5)
        control_frame.pack(fill=tk.X, pady=5)
        
        tk.Button(control_frame, text="悔棋", command=self.undo_move, width=15).pack(pady=2)
        tk.Button(control_frame, text="Pass一手", command=self.pass_move, width=15).pack(pady=2)
        tk.Button(control_frame, text="认输", command=self.resign_game, width=15).pack(pady=2)
        tk.Button(control_frame, text="计算胜负", command=self.calculate_score, width=15).pack(pady=2)
        
        info_frame = tk.LabelFrame(right_frame, text="信息", padx=5, pady=5)
        info_frame.pack(fill=tk.BOTH, expand=True, pady=5)
        
        self.info_text = tk.Text(info_frame, wrap=tk.WORD, state=tk.DISABLED, width=28, height=8)
        self.info_text.pack(fill=tk.BOTH, expand=True)

    def init_database(self):
        try:
            create_database()
            self.db_manager = DatabaseManager()
            self.db_manager.create_tables()
            self.log_info("数据库初始化成功")
        except Exception as e:
            self.log_info(f"数据库初始化失败: {e}")
            messagebox.showwarning("数据库警告", f"数据库连接失败:\n{e}\n\n程序仍可运行，但无法保存/加载棋谱。")

    def set_difficulty(self, difficulty):
        self.ai_difficulty = difficulty
        self.difficulty_label.config(text=difficulty)
        self.log_info(f"AI难度已设置为: {difficulty}")

    def _stop_ai_thread(self):
        if self.ai is not None and hasattr(self.ai, 'cancel') and self.is_ai_thinking:
            try:
                self.log_info("正在取消AI思考...")
                self.ai.cancel()
            except Exception as e:
                self.log_info(f"取消AI时出错: {e}")
        
        if self.ai_thread is not None and self.ai_thread.is_alive():
            self.log_info("等待旧AI线程结束...")
            try:
                self.ai_thread.join(timeout=5.0)
                if self.ai_thread.is_alive():
                    self.log_info("警告：AI线程未及时结束，将依赖版本号机制保护")
            except Exception as e:
                self.log_info(f"等待AI线程时出错: {e}")
        
        self.ai_thread = None
        self.is_ai_thinking = False

    def new_game(self, mode='pvp', ai_color=WHITE):
        self._stop_ai_thread()
        
        self.game_generation += 1
        
        self.is_game_over = False
        self.auto_save_game_id = None
        self.last_auto_save_move = 0
        
        self.board = GoBoard()
        self.game_mode = mode
        self.ai_color = ai_color
        
        if mode == 'ai':
            depth = AI_DIFFICULTY[self.ai_difficulty]['depth']
            self.ai = GoAI(color=ai_color, depth=depth)
            self.log_info(f"新游戏开始 - 人机对战模式 (AI难度: {self.ai_difficulty}, 深度: {depth})")
            if ai_color == BLACK:
                self.log_info("AI执黑，AI先行...")
                self.schedule_ai_move()
            else:
                self.log_info("玩家执黑，玩家先行")
        else:
            self.ai = None
            self.log_info("新游戏开始 - 双人对战模式")
        
        self.board_canvas.board = self.board
        self.board_canvas.set_last_move(None, None)
        self.update_status()
        self.board_canvas.refresh()
        self.update_analysis()

    def on_board_click(self, event):
        if self.is_game_over:
            self.log_info("游戏已结束，请开始新游戏")
            return
        
        if self.is_ai_thinking:
            self.log_info("AI正在思考，请稍候...")
            return
        
        if self.game_mode == 'ai' and self.board.current_player == self.ai_color:
            self.log_info("当前是AI的回合，请等待...")
            return
        
        if not hasattr(self.board_canvas, 'last_click_pos') or self.board_canvas.last_click_pos is None:
            return
        
        row, col = self.board_canvas.last_click_pos
        
        if self.board.is_valid_move(row, col, self.board.current_player):
            self.board.make_move(row, col)
            self.board_canvas.set_last_move(row, col)
            self.update_status()
            self.board_canvas.refresh()
            self.update_analysis()
            self.auto_save()
            
            move_letter = chr(ord('A') + col)
            if move_letter >= 'I':
                move_letter = chr(ord('A') + col + 1)
            move_number = BOARD_SIZE - row
            self.log_info(f"{self.get_color_name(self.board.current_player == BLACK and WHITE or BLACK)} 落子: {move_letter}{move_number}")
            
            if self.game_mode == 'ai' and not self.board.is_game_over():
                self.schedule_ai_move()
        else:
            self.log_info("无效的落子位置")

    def schedule_ai_move(self):
        if self.board.current_player != self.ai_color:
            return
        
        self.is_ai_thinking = True
        self.log_info("AI正在思考...")
        
        current_generation = self.game_generation
        
        def ai_thread():
            try:
                move = self.ai.get_move(self.board)
                self.root.after(0, lambda: self.finish_ai_move(move, current_generation))
            except Exception as e:
                self.root.after(0, lambda: self._handle_ai_error(current_generation, str(e)))
        
        self.ai_thread = Thread(target=ai_thread, daemon=True)
        self.ai_thread.start()

    def finish_ai_move(self, move, generation):
        if generation != self.game_generation:
            self.log_info("AI思考已过期，丢弃结果")
            self.is_ai_thinking = False
            return
        
        if move is None:
            self.log_info("AI选择Pass")
            self.board.pass_move()
        else:
            row, col = move
            self.board.make_move(row, col)
            self.board_canvas.set_last_move(row, col)
            
            move_letter = chr(ord('A') + col)
            if move_letter >= 'I':
                move_letter = chr(ord('A') + col + 1)
            move_number = BOARD_SIZE - row
            self.log_info(f"AI 落子: {move_letter}{move_number}")
        
        self.is_ai_thinking = False
        self.update_status()
        self.board_canvas.refresh()
        self.update_analysis()
        self.auto_save()
        
        if self.board.is_game_over():
            self.game_over()

    def _handle_ai_error(self, generation, error_msg):
        if generation == self.game_generation:
            self.log_info(f"AI出错: {error_msg}")
            self.is_ai_thinking = False

    def set_ai_not_thinking(self):
        self.is_ai_thinking = False

    def undo_move(self):
        if self.is_game_over:
            self.log_info("游戏已结束，无法悔棋")
            return
        
        if self.is_ai_thinking:
            self.log_info("AI正在思考，无法悔棋")
            return
        
        if not self.board.can_undo():
            self.log_info("没有可悔的棋")
            return
        
        if self.game_mode == 'ai':
            if len(self.board.history_stack) < 1:
                self.log_info("没有可悔的棋")
                return
            
            if self.board.current_player != self.ai_color:
                self.board.undo()
                self.log_info("已悔棋一步")
            else:
                if len(self.board.history_stack) >= 2:
                    self.board.undo()
                    self.board.undo()
                    self.log_info("已悔棋两步（包含AI的一步）")
                else:
                    self.log_info("没有足够的棋可悔")
        else:
            self.board.undo()
            self.log_info("已悔棋一步")
        
        self.board_canvas.board = self.board
        self.board_canvas.set_last_move(None, None)
        self.update_status()
        self.board_canvas.refresh()
        self.update_analysis()

    def pass_move(self):
        if self.is_game_over:
            self.log_info("游戏已结束，请开始新游戏")
            return
        
        if self.is_ai_thinking:
            self.log_info("AI正在思考，请稍候...")
            return
        
        color_name = self.get_color_name(self.board.current_player)
        self.board.pass_move()
        self.log_info(f"{color_name} Pass一手")
        self.update_status()
        self.board_canvas.refresh()
        self.update_analysis()
        self.auto_save()
        
        if self.board.is_game_over():
            self.game_over()
        else:
            if self.game_mode == 'ai' and self.board.current_player == self.ai_color:
                self.schedule_ai_move()

    def resign_game(self):
        if self.is_game_over:
            self.log_info("游戏已结束，请开始新游戏")
            return
        
        if self.is_ai_thinking:
            self.log_info("AI正在思考，请稍候...")
            return
        
        color_name = self.get_color_name(self.board.current_player)
        if messagebox.askyesno("确认认输", f"{color_name}确认认输吗？"):
            self.is_game_over = True
            winner = WHITE if self.board.current_player == BLACK else BLACK
            winner_name = self.get_color_name(winner)
            self.log_info(f"{color_name} 认输，{winner_name}获胜！")
            messagebox.showinfo("游戏结束", f"{color_name} 认输\n\n{winner_name}获胜！")

    def game_over(self):
        self.is_game_over = True
        self.log_info("游戏结束！")
        
        scores = self.board.count_territory()
        
        if scores['black_total'] > scores['white_total']:
            winner = BLACK
            margin = scores['black_total'] - scores['white_total']
        else:
            winner = WHITE
            margin = scores['white_total'] - scores['black_total']
        
        winner_name = self.get_color_name(winner)
        
        result_msg = f"游戏结束！\n\n"
        result_msg += f"黑方: {scores['black_total']:.1f} 子\n"
        result_msg += f"白方: {scores['white_total']:.1f} 子 (含贴目6.5)\n\n"
        result_msg += f"{winner_name} 胜 {margin:.1f} 子"
        
        self.log_info(result_msg.replace('\n', ' '))
        messagebox.showinfo("游戏结束", result_msg)

    def calculate_score(self):
        scores = self.board.count_territory()
        
        score_msg = f"当前盘面:\n\n"
        score_msg += f"黑方棋子数: {scores['black_stones']}\n"
        score_msg += f"白方棋子数: {scores['white_stones']}\n"
        score_msg += f"黑方领地: {scores['black_territory']}\n"
        score_msg += f"白方领地: {scores['white_territory']}\n"
        score_msg += f"黑方被提子: {self.board.captured_stones[BLACK]}\n"
        score_msg += f"白方被提子: {self.board.captured_stones[WHITE]}\n\n"
        score_msg += f"黑方总计: {scores['black_total']:.1f}\n"
        score_msg += f"白方总计: {scores['white_total']:.1f} (含贴目6.5)\n"
        
        if scores['black_total'] > scores['white_total']:
            score_msg += f"\n当前黑方领先"
        else:
            score_msg += f"\n当前白方领先"
        
        messagebox.showinfo("盘面计算", score_msg)

    def update_analysis(self):
        try:
            scores = self.board.count_territory()
            
            black_total = scores['black_total']
            white_total = scores['white_total']
            
            self.black_territory_label.config(text=f"{scores['black_stones']}子 + {scores['black_territory']}地")
            self.white_territory_label.config(text=f"{scores['white_stones']}子 + {scores['white_territory']}地")
            
            if black_total > white_total:
                lead = black_total - white_total
                self.lead_label.config(text=f"黑方领先 {lead:.1f} 子", fg='black')
                
                winrate = min(95, 50 + lead * 5)
                self.winrate_label.config(text=f"黑方 {winrate:.0f}%", fg='black')
            elif white_total > black_total:
                lead = white_total - black_total
                self.lead_label.config(text=f"白方领先 {lead:.1f} 子", fg='blue')
                
                winrate = min(95, 50 + lead * 5)
                self.winrate_label.config(text=f"白方 {winrate:.0f}%", fg='blue')
            else:
                self.lead_label.config(text="势均力敌")
                self.winrate_label.config(text="各 50%")
        except Exception as e:
            self.log_info(f"形势判断出错: {e}")

    def auto_save(self):
        if self.db_manager is None:
            return
        
        current_moves = len(self.board.move_history)
        if current_moves < AUTO_SAVE_INTERVAL:
            return
        
        if current_moves - self.last_auto_save_move < AUTO_SAVE_INTERVAL:
            return
        
        try:
            player_black = "玩家" if self.ai_color == WHITE else "AI"
            player_white = "AI" if self.ai_color == WHITE else "玩家"
            
            if self.auto_save_game_id is None:
                self.auto_save_game_id = self.db_manager.save_game(self.board, player_black, player_white)
                if self.auto_save_game_id:
                    self.log_info(f"自动保存: 已创建记录 ID={self.auto_save_game_id} (第{current_moves}步)")
                    self.last_auto_save_move = current_moves
            else:
                if self.db_manager.update_game(self.auto_save_game_id, self.board, player_black, player_white):
                    self.log_info(f"自动保存: 已更新记录 ID={self.auto_save_game_id} (第{current_moves}步)")
                    self.last_auto_save_move = current_moves
                else:
                    self.log_info("自动保存: 更新失败")
        except Exception as e:
            self.log_info(f"自动保存失败: {e}")

    def update_status(self):
        color_name = self.get_color_name(self.board.current_player)
        self.current_player_label.config(
            text=color_name,
            fg='black' if self.board.current_player == BLACK else 'white',
            bg='white' if self.board.current_player == BLACK else 'black'
        )
        self.move_count_label.config(text=str(len(self.board.move_history)))
        self.black_captured_label.config(text=str(self.board.captured_stones[BLACK]))
        self.white_captured_label.config(text=str(self.board.captured_stones[WHITE]))

    def get_color_name(self, color):
        return "黑方" if color == BLACK else "白方"

    def log_info(self, message):
        self.info_text.config(state=tk.NORMAL)
        self.info_text.insert(tk.END, message + "\n")
        self.info_text.see(tk.END)
        self.info_text.config(state=tk.DISABLED)

    def export_sgf(self):
        if len(self.board.move_history) == 0:
            messagebox.showwarning("警告", "当前没有可导出的棋谱")
            return
        
        filepath = filedialog.asksaveasfilename(
            defaultextension=".sgf",
            filetypes=[("SGF棋谱文件", "*.sgf"), ("所有文件", "*.*")],
            title="导出SGF棋谱"
        )
        
        if filepath:
            player_black = "玩家" if self.ai_color == WHITE else "AI"
            player_white = "AI" if self.ai_color == WHITE else "玩家"
            
            if SGFExporter.export(self.board, filepath, player_black, player_white):
                messagebox.showinfo("成功", f"SGF棋谱已导出到:\n{filepath}")
            else:
                messagebox.showerror("错误", "SGF导出失败")

    def import_sgf(self):
        self._stop_ai_thread()
        
        filepath = filedialog.askopenfilename(
            filetypes=[("SGF棋谱文件", "*.sgf"), ("所有文件", "*.*")],
            title="导入SGF棋谱"
        )
        
        if filepath:
            result = SGFExporter.import_sgf(filepath)
            if result:
                self.game_generation += 1
                
                self.is_game_over = False
                self.board = result['board']
                self.game_mode = 'pvp'
                self.ai = None
                self.auto_save_game_id = None
                self.last_auto_save_move = 0
                
                self.board_canvas.board = self.board
                if self.board.move_history:
                    last_move = self.board.move_history[-1]
                    if last_move[0] != -1:
                        self.board_canvas.set_last_move(last_move[0], last_move[1])
                
                self.update_status()
                self.board_canvas.refresh()
                self.update_analysis()
                self.log_info(f"SGF棋谱已导入: {result['player_black']} vs {result['player_white']}")
                messagebox.showinfo("成功", "SGF棋谱已导入")
            else:
                messagebox.showerror("错误", "SGF导入失败")

    def save_to_database(self):
        if self.db_manager is None:
            messagebox.showerror("错误", "数据库未连接")
            return
        
        if len(self.board.move_history) == 0:
            messagebox.showwarning("警告", "当前没有可保存的棋谱")
            return
        
        player_black = "玩家" if self.ai_color == WHITE else "AI"
        player_white = "AI" if self.ai_color == WHITE else "玩家"
        
        game_id = self.db_manager.save_game(self.board, player_black, player_white)
        if game_id:
            self.auto_save_game_id = game_id
            messagebox.showinfo("成功", f"棋谱已保存到数据库，ID: {game_id}")
        else:
            messagebox.showerror("错误", "保存到数据库失败")

    def load_from_database(self):
        self._stop_ai_thread()
        
        if self.db_manager is None:
            messagebox.showerror("错误", "数据库未连接")
            return
        
        games = self.db_manager.get_all_games()
        if not games:
            messagebox.showinfo("提示", "数据库中没有保存的游戏")
            return
        
        dialog = tk.Toplevel(self.root)
        dialog.title("选择游戏")
        dialog.geometry("600x400")
        dialog.transient(self.root)
        dialog.grab_set()
        
        columns = ('ID', '日期', '黑方', '白方', '结果', '手数')
        tree = ttk.Treeview(dialog, columns=columns, show='headings')
        
        for col in columns:
            tree.heading(col, text=col)
            tree.column(col, width=80)
        
        tree.column('日期', width=150)
        tree.column('黑方', width=60)
        tree.column('白方', width=60)
        tree.column('结果', width=100)
        
        for game in games:
            tree.insert('', tk.END, values=(
                game['game_id'],
                game['game_date'],
                game['player_black'],
                game['player_white'],
                game['result'],
                game['total_moves']
            ))
        
        tree.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        selected_game = [None]
        
        def on_select():
            selection = tree.selection()
            if selection:
                item = tree.item(selection[0])
                selected_game[0] = item['values'][0]
                dialog.destroy()
        
        btn_frame = tk.Frame(dialog)
        btn_frame.pack(fill=tk.X, pady=5)
        tk.Button(btn_frame, text="加载", command=on_select, width=15).pack(side=tk.LEFT, padx=5)
        tk.Button(btn_frame, text="取消", command=dialog.destroy, width=15).pack(side=tk.LEFT, padx=5)
        
        self.root.wait_window(dialog)
        
        if selected_game[0] is not None:
            game_data = self.db_manager.load_game(int(selected_game[0]))
            if game_data:
                self.game_generation += 1
                
                self.is_game_over = False
                self.board = game_data['board']
                self.game_mode = 'pvp'
                self.ai = None
                self.auto_save_game_id = None
                self.last_auto_save_move = 0
                
                self.board_canvas.board = self.board
                if self.board.move_history:
                    last_move = self.board.move_history[-1]
                    if last_move[0] != -1:
                        self.board_canvas.set_last_move(last_move[0], last_move[1])
                
                self.update_status()
                self.board_canvas.refresh()
                self.update_analysis()
                self.log_info(f"已加载游戏 ID: {game_data['game_id']}")
                messagebox.showinfo("成功", f"已加载游戏 ID: {game_data['game_id']}\n{game_data['player_black']} vs {game_data['player_white']}")

    def show_about(self):
        about_msg = "围棋对弈程序 v2.0\n\n"
        about_msg += "功能特性:\n"
        about_msg += "- 19路标准围棋棋盘\n"
        about_msg += "- 人机对战 (Minimax算法)\n"
        about_msg += "- 悔棋功能\n"
        about_msg += "- AI难度选择 (简单/中等/困难)\n"
        about_msg += "- 自动保存对局\n"
        about_msg += "- 形势判断面板\n"
        about_msg += "- 数据库存储棋谱\n"
        about_msg += "- SGF棋谱导入导出\n"
        about_msg += "- 数子法胜负判定\n\n"
        about_msg += "技术: Python + Tkinter + SQL Server"
        
        messagebox.showinfo("关于", about_msg)

    def show_rules(self):
        rules_msg = "围棋规则说明\n\n"
        rules_msg += "1. 棋盘: 19x19路交叉点，黑方先行\n"
        rules_msg += "2. 落子: 棋子放在交叉点上，落子后不能移动\n"
        rules_msg += "3. 气: 棋子周围的空白交叉点称为气\n"
        rules_msg += "4. 提子: 无气的棋子被提走\n"
        rules_msg += "5. 禁入点: 不能下在让自己无气的位置(除非能提子)\n"
        rules_msg += "6. 劫争: 不能立即提回刚被提走的子\n"
        rules_msg += "7. 终局: 双方连续Pass后终局\n"
        rules_msg += "8. 胜负: 数子法，黑方贴6.5目\n\n"
        rules_msg += "操作:\n"
        rules_msg += "- 点击交叉点落子\n"
        rules_msg += "- 鼠标悬停显示预览\n"
        rules_msg += "- 悔棋可撤销最后一步\n"
        rules_msg += "- 自动保存: 每10步自动保存到数据库"
        
        messagebox.showinfo("规则说明", rules_msg)


def main():
    root = tk.Tk()
    app = GoGameApp(root)
    root.mainloop()


if __name__ == '__main__':
    main()
