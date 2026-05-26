"""
番茄钟计时器 (Pomodoro Timer)
=============================

一款基于 tkinter 开发的桌面应用，提供可视化的番茄工作法计时功能。

功能特性:
    - 三种模式: 专注(25分钟)、短休息(5分钟)、长休息(15分钟)
    - 循环机制: 每4个专注周期后自动进入长休息
    - 视觉反馈: 圆形进度条实时显示剩余时间
    - 桌面通知: 计时结束时发送系统通知 (需安装 plyer)
    - 可视化界面: 直观的按钮和设置面板

依赖:
    - tkinter (Python 标准库)
    - plyer (可选, 用于桌面通知): pip install plyer

作者: Claude Code
"""

import tkinter as tk
from tkinter import ttk
import time
import threading


# =============================================================================
# 配置常量
# =============================================================================

# 默认时间配置 (单位: 秒)
DEFAULT_WORK_DURATION = 25 * 60        # 专注时长: 25 分钟
DEFAULT_BREAK_DURATION = 5 * 60        # 短休息时长: 5 分钟
DEFAULT_LONG_BREAK_DURATION = 15 * 60  # 长休息时长: 15 分钟
SESSIONS_BEFORE_LONG_BREAK = 4         # 长休息前的专注周期数

# 界面颜色配置
COLOR_BG = "#f5f5f5"                   # 背景色
COLOR_PROGRESS_WORK = "#e74c3c"        # 专注模式进度条颜色 (红色)
COLOR_PROGRESS_BREAK = "#27ae60"       # 休息模式进度条颜色 (绿色)
COLOR_CIRCLE_OUTLINE = "#ddd"          # 圆圈边框颜色


# =============================================================================
# 番茄钟主类
# =============================================================================

class PomodoroTimer:
    """
    番茄钟计时器主类。

    负责管理计时器状态、UI 交互和倒计时逻辑。
    使用独立线程执行倒计时，保证 GUI 响应流畅。
    """

    def __init__(self, root):
        """初始化计时器并创建 UI。"""
        self.root = root
        self.root.title("番茄钟")
        self.root.geometry("400x500")
        self.root.resizable(False, False)

        # 时间配置 (单位: 秒)
        self.work_duration = DEFAULT_WORK_DURATION
        self.break_duration = DEFAULT_BREAK_DURATION
        self.long_break_duration = DEFAULT_LONG_BREAK_DURATION

        # 状态标志
        self.is_running = False      # 计时器是否运行中
        self.is_paused = False      # 计时器是否暂停

        # 运行时状态
        self.time_left = self.work_duration   # 剩余时间 (秒)
        self.session_count = 0                  # 已完成的专注周期数
        self.current_mode = "专注"              # 当前模式: 专注 / 短休息 / 长休息

        self.setup_ui()

    # -------------------------------------------------------------------------
    # UI 初始化
    # -------------------------------------------------------------------------

    def setup_ui(self):
        """构建完整的用户界面。"""
        # 标题
        title_label = tk.Label(
            self.root,
            text="番茄钟",
            font=("Arial", 24, "bold")
        )
        title_label.pack(pady=10)

        # 当前模式显示
        self.mode_label = tk.Label(
            self.root,
            text=self.current_mode,
            font=("Arial", 16)
        )
        self.mode_label.pack()

        # 圆形进度画布
        self.canvas = tk.Canvas(
            self.root,
            width=300,
            height=300,
            bg=COLOR_BG,
            highlightthickness=0
        )
        self.canvas.pack(pady=20)
        self.draw_timer_circle()

        # 时间显示标签
        self.time_label = tk.Label(
            self.root,
            text=self.format_time(self.time_left),
            font=("Arial", 48, "bold"),
            bg=COLOR_BG
        )
        self.time_label.place(x=200, y=150, anchor="center")

        # 控制按钮组
        btn_frame = ttk.Frame(self.root)
        btn_frame.pack(pady=20)

        self.start_btn = ttk.Button(
            btn_frame,
            text="开始",
            command=self.start_timer,
            width=12
        )
        self.start_btn.grid(row=0, column=0, padx=5)

        self.pause_btn = ttk.Button(
            btn_frame,
            text="暂停",
            command=self.pause_timer,
            width=12,
            state="disabled"
        )
        self.pause_btn.grid(row=0, column=1, padx=5)

        self.reset_btn = ttk.Button(
            btn_frame,
            text="重置",
            command=self.reset_timer,
            width=12
        )
        self.reset_btn.grid(row=0, column=2, padx=5)

        # 跳过按钮
        self.skip_btn = ttk.Button(
            self.root,
            text="跳过",
            command=self.skip_session,
            width=12
        )
        self.skip_btn.pack(pady=5)

        # 完成周期计数显示
        self.session_label = tk.Label(
            self.root,
            text=f"完成番茄数: {self.session_count}",
            font=("Arial", 12)
        )
        self.session_label.pack(pady=10)

        # 设置面板
        self._setup_settings_panel()

    def _setup_settings_panel(self):
        """创建设置面板，包含时间配置输入框。"""
        settings_frame = ttk.LabelFrame(
            self.root,
            text="设置",
            padding=10
        )
        settings_frame.pack(pady=10, padx=20, fill="x")

        # 专注时长
        ttk.Label(settings_frame, text="专注(分钟):").grid(
            row=0, column=0, sticky="w"
        )
        self.work_var = tk.StringVar(value="25")
        ttk.Entry(
            settings_frame,
            textvariable=self.work_var,
            width=8
        ).grid(row=0, column=1, padx=5, pady=2)

        # 短休息时长
        ttk.Label(settings_frame, text="短休息(分钟):").grid(
            row=1, column=0, sticky="w"
        )
        self.break_var = tk.StringVar(value="5")
        ttk.Entry(
            settings_frame,
            textvariable=self.break_var,
            width=8
        ).grid(row=1, column=1, padx=5, pady=2)

        # 长休息时长
        ttk.Label(settings_frame, text="长休息(分钟):").grid(
            row=2, column=0, sticky="w"
        )
        self.long_break_var = tk.StringVar(value="15")
        ttk.Entry(
            settings_frame,
            textvariable=self.long_break_var,
            width=8
        ).grid(row=2, column=1, padx=5, pady=2)

        # 应用按钮
        ttk.Button(
            settings_frame,
            text="应用",
            command=self.apply_settings
        ).grid(row=3, column=0, columnspan=2, pady=5)

    # -------------------------------------------------------------------------
    # 绘图方法
    # -------------------------------------------------------------------------

    def draw_timer_circle(self, progress=1.0):
        """
        绘制圆形进度条。

        Args:
            progress: 进度值，范围 0.0 ~ 1.0
        """
        self.canvas.delete("all")

        center_x, center_y = 150, 150
        radius = 120

        # 背景圆圈
        self.canvas.create_oval(
            center_x - radius,
            center_y - radius,
            center_x + radius,
            center_y + radius,
            outline=COLOR_CIRCLE_OUTLINE,
            width=8
        )

        # 进度圆弧
        angle = 360 * progress
        start_angle = 90

        # 根据模式选择颜色: 专注=红色, 休息=绿色
        progress_color = (
            COLOR_PROGRESS_WORK
            if self.current_mode == "专注"
            else COLOR_PROGRESS_BREAK
        )

        self.canvas.create_arc(
            center_x - radius,
            center_y - radius,
            center_x + radius,
            center_y + radius,
            start=start_angle,
            extent=-angle,
            outline=progress_color,
            width=8,
            style="arc"
        )

    # -------------------------------------------------------------------------
    # 工具方法
    # -------------------------------------------------------------------------

    @staticmethod
    def format_time(seconds):
        """
        将秒数格式化为 MM:SS 字符串。

        Args:
            seconds: 秒数

        Returns:
            格式化后的时间字符串，如 "25:00"
        """
        mins = seconds // 60
        secs = seconds % 60
        return f"{mins:02d}:{secs:02d}"

    def update_display(self):
        """更新界面上所有动态显示的元素。"""
        # 更新时间标签
        self.time_label.config(text=self.format_time(self.time_left))

        # 更新模式标签
        self.mode_label.config(text=self.current_mode)

        # 计算并绘制进度
        total = (
            self.work_duration
            if self.current_mode == "专注"
            else self.break_duration
            if self.current_mode == "短休息"
            else self.long_break_duration
        )
        progress = self.time_left / total if total > 0 else 0
        self.draw_timer_circle(progress)

        # 更新番茄计数
        self.session_label.config(text=f"完成番茄数: {self.session_count}")

    # -------------------------------------------------------------------------
    # 计时器控制
    # -------------------------------------------------------------------------

    def start_timer(self):
        """启动或恢复计时器。"""
        if not self.is_running:
            self.is_running = True
            self.is_paused = False
            self.start_btn.config(state="disabled")
            self.pause_btn.config(state="normal")

            # 启动独立线程执行倒计时 (daemon=True 确保主程序退出时线程自动终止)
            self.timer_thread = threading.Thread(
                target=self.timer_countdown,
                daemon=True
            )
            self.timer_thread.start()

    def timer_countdown(self):
        """
        倒计时核心逻辑，在独立线程中运行。

        每秒递减剩余时间，并通过 root.after() 安全地更新 GUI。
        """
        while self.time_left > 0 and self.is_running:
            if not self.is_paused:
                time.sleep(1)
                self.time_left -= 1
                self.root.after(0, self.update_display)

        # 倒计时结束时触发完成处理
        if self.time_left == 0:
            self.root.after(0, self.on_timer_complete)

    def pause_timer(self):
        """切换暂停/继续状态。"""
        if self.is_paused:
            self.is_paused = False
            self.pause_btn.config(text="暂停")
        else:
            self.is_paused = True
            self.pause_btn.config(text="继续")

    def reset_timer(self):
        """重置计时器为初始状态。"""
        self.is_running = False
        self.is_paused = False
        self.time_left = self.work_duration
        self.current_mode = "专注"

        self.start_btn.config(state="normal")
        self.pause_btn.config(state="disabled")
        self.pause_btn.config(text="暂停")

        self.update_display()

    def skip_session(self):
        """跳过当前会话，直接进入下一个模式。"""
        self.is_running = False
        self.on_timer_complete()

    # -------------------------------------------------------------------------
    # 会话完成处理
    # -------------------------------------------------------------------------

    def on_timer_complete(self):
        """
        处理计时完成事件。

        根据当前模式决定下一个模式:
        - 专注结束 -> 增加番茄计数, 进入休息
        - 休息结束 -> 进入下一个专注周期
        - 每4个专注周期后给予长休息
        """
        self.is_running = False
        self.start_btn.config(state="normal")
        self.pause_btn.config(state="disabled")
        self.pause_btn.config(text="暂停")

        if self.current_mode == "专注":
            # 专注结束，增加计数并进入休息
            self.session_count += 1
            self.show_notification("专注结束！", "该休息一会儿了")

            # 判断是短休息还是长休息
            if self.session_count % SESSIONS_BEFORE_LONG_BREAK == 0:
                self.current_mode = "长休息"
                self.time_left = self.long_break_duration
            else:
                self.current_mode = "短休息"
                self.time_left = self.break_duration
        else:
            # 休息结束，开始下一个专注周期
            self.show_notification("休息结束！", "准备开始下一个番茄")
            self.current_mode = "专注"
            self.time_left = self.work_duration

        self.update_display()

    def show_notification(self, title, message):
        """
        发送桌面通知。

        Args:
            title: 通知标题
            message: 通知内容

        Note:
            需要安装 plyer 库: pip install plyer
            如果未安装则静默忽略。
        """
        try:
            from plyer import notification
            notification.notify(
                title=title,
                message=message,
                timeout=10
            )
        except ImportError:
            pass

    # -------------------------------------------------------------------------
    # 设置应用
    # -------------------------------------------------------------------------

    def apply_settings(self):
        """
        从设置面板读取用户输入的时间配置。

        验证输入有效性，无效时静默忽略。
        仅在计时器未运行时应用后自动重置。
        """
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


# =============================================================================
# 程序入口
# =============================================================================

if __name__ == "__main__":
    root = tk.Tk()
    app = PomodoroTimer(root)
    root.mainloop()
