import tkinter as tk
from tkinter import ttk
import time
import threading
import math


class PomodoroTimer:
    def __init__(self, root):
        self.root = root
        self.root.title("番茄钟")
        self.root.geometry("400x500")
        self.root.resizable(False, False)

        # 默认配置
        self.work_duration = 25 * 60  # 25分钟
        self.break_duration = 5 * 60   # 5分钟
        self.long_break_duration = 15 * 60  # 15分钟
        self.sessions_before_long_break = 4

        self.is_running = False
        self.is_paused = False
        self.time_left = self.work_duration
        self.session_count = 0
        self.current_mode = "专注"  # 专注 / 短休息 / 长休息

        self.setup_ui()

    def setup_ui(self):
        # 标题
        title_label = tk.Label(self.root, text="番茄钟", font=("Arial", 24, "bold"))
        title_label.pack(pady=10)

        # 模式显示
        self.mode_label = tk.Label(self.root, text=self.current_mode, font=("Arial", 16))
        self.mode_label.pack()

        # 番茄圆圈
        self.canvas = tk.Canvas(self.root, width=300, height=300, bg="#f5f5f5", highlightthickness=0)
        self.canvas.pack(pady=20)

        self.draw_timer_circle()

        # 时间显示
        self.time_label = tk.Label(self.root, text=self.format_time(self.time_left),
                                    font=("Arial", 48, "bold"), bg="#f5f5f5")
        self.time_label.place(x=200, y=150, anchor="center")

        # 按钮框架
        btn_frame = ttk.Frame(self.root)
        btn_frame.pack(pady=20)

        self.start_btn = ttk.Button(btn_frame, text="开始", command=self.start_timer, width=12)
        self.start_btn.grid(row=0, column=0, padx=5)

        self.pause_btn = ttk.Button(btn_frame, text="暂停", command=self.pause_timer, width=12, state="disabled")
        self.pause_btn.grid(row=0, column=1, padx=5)

        self.reset_btn = ttk.Button(btn_frame, text="重置", command=self.reset_timer, width=12)
        self.reset_btn.grid(row=0, column=2, padx=5)

        # 跳过按钮
        self.skip_btn = ttk.Button(self.root, text="跳过", command=self.skip_session, width=12)
        self.skip_btn.pack(pady=5)

        # 番茄数量显示
        self.session_label = tk.Label(self.root, text=f"完成番茄数: {self.session_count}",
                                       font=("Arial", 12))
        self.session_label.pack(pady=10)

        # 设置面板
        settings_frame = ttk.LabelFrame(self.root, text="设置", padding=10)
        settings_frame.pack(pady=10, padx=20, fill="x")

        ttk.Label(settings_frame, text="专注(分钟):").grid(row=0, column=0, sticky="w")
        self.work_var = tk.StringVar(value="25")
        ttk.Entry(settings_frame, textvariable=self.work_var, width=8).grid(row=0, column=1, padx=5, pady=2)

        ttk.Label(settings_frame, text="短休息(分钟):").grid(row=1, column=0, sticky="w")
        self.break_var = tk.StringVar(value="5")
        ttk.Entry(settings_frame, textvariable=self.break_var, width=8).grid(row=1, column=1, padx=5, pady=2)

        ttk.Label(settings_frame, text="长休息(分钟):").grid(row=2, column=0, sticky="w")
        self.long_break_var = tk.StringVar(value="15")
        ttk.Entry(settings_frame, textvariable=self.long_break_var, width=8).grid(row=2, column=1, padx=5, pady=2)

        ttk.Button(settings_frame, text="应用", command=self.apply_settings).grid(row=3, column=0, columnspan=2, pady=5)

    def draw_timer_circle(self, progress=1.0):
        self.canvas.delete("all")
        center_x, center_y = 150, 150
        radius = 120

        # 背景圆
        self.canvas.create_oval(center_x - radius, center_y - radius,
                                center_x + radius, center_y + radius,
                                outline="#ddd", width=8)

        # 进度圆弧
        angle = 360 * progress
        start_angle = 90

        progress_color = "#e74c3c" if self.current_mode == "专注" else "#27ae60"

        self.canvas.create_arc(center_x - radius, center_y - radius,
                               center_x + radius, center_y + radius,
                               start=start_angle, extent=-angle,
                               outline=progress_color, width=8, style="arc")

    def format_time(self, seconds):
        mins = seconds // 60
        secs = seconds % 60
        return f"{mins:02d}:{secs:02d}"

    def update_display(self):
        self.time_label.config(text=self.format_time(self.time_left))
        self.mode_label.config(text=self.current_mode)

        total = self.work_duration if self.current_mode == "专注" else \
                self.break_duration if self.current_mode == "短休息" else self.long_break_duration
        progress = self.time_left / total if total > 0 else 0
        self.draw_timer_circle(progress)

        self.session_label.config(text=f"完成番茄数: {self.session_count}")

    def start_timer(self):
        if not self.is_running:
            self.is_running = True
            self.is_paused = False
            self.start_btn.config(state="disabled")
            self.pause_btn.config(state="normal")

            self.timer_thread = threading.Thread(target=self.timer_countdown, daemon=True)
            self.timer_thread.start()

    def timer_countdown(self):
        while self.time_left > 0 and self.is_running:
            if not self.is_paused:
                time.sleep(1)
                self.time_left -= 1
                self.root.after(0, self.update_display)

        if self.time_left == 0:
            self.root.after(0, self.on_timer_complete)

    def pause_timer(self):
        if self.is_paused:
            self.is_paused = False
            self.pause_btn.config(text="暂停")
        else:
            self.is_paused = True
            self.pause_btn.config(text="继续")

    def reset_timer(self):
        self.is_running = False
        self.is_paused = False
        self.time_left = self.work_duration
        self.current_mode = "专注"
        self.start_btn.config(state="normal")
        self.pause_btn.config(state="disabled")
        self.pause_btn.config(text="暂停")
        self.update_display()

    def skip_session(self):
        self.is_running = False
        self.on_timer_complete()

    def on_timer_complete(self):
        self.is_running = False
        self.start_btn.config(state="normal")
        self.pause_btn.config(state="disabled")
        self.pause_btn.config(text="暂停")

        if self.current_mode == "专注":
            self.session_count += 1
            self.show_notification("专注结束！", "该休息一会儿了")

            if self.session_count % self.sessions_before_long_break == 0:
                self.current_mode = "长休息"
                self.time_left = self.long_break_duration
            else:
                self.current_mode = "短休息"
                self.time_left = self.break_duration
        else:
            self.show_notification("休息结束！", "准备开始下一个番茄")
            self.current_mode = "专注"
            self.time_left = self.work_duration

        self.update_display()

    def show_notification(self, title, message):
        try:
            from plyer import notification
            notification.notify(title=title, message=message, timeout=10)
        except ImportError:
            pass

    def apply_settings(self):
        try:
            work = int(self.work_var.get())
            break_time = int(self.break_var.get())
            long_break = int(self.long_break_var.get())

            if work > 0 and break_time > 0 and long_break > 0:
                self.work_duration = work * 60
                self.break_duration = break_time * 60
                self.long_break_duration = long_break * 60

                if not self.is_running:
                    self.reset_timer()

                self.update_display()
        except ValueError:
            pass


if __name__ == "__main__":
    root = tk.Tk()
    app = PomodoroTimer(root)
    root.mainloop()
