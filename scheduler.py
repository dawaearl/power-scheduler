import tkinter as tk
from tkinter import messagebox
import os
import subprocess
import platform
import logging

class PowerSchedulerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Power Scheduler")
        self.root.geometry("380x420")
        self.root.configure(padx=20, pady=20, bg="#f3f4f6")
        self.root.resizable(False, False)
        
        self.remaining_seconds = 0
        self.current_action = None
        self.timer_id = None
        self.paused = False

        # Logging setup
        logging.basicConfig(
            filename="scheduler.log",
            level=logging.INFO,
            format="%(asctime)s %(levelname)s: %(message)s",
            filemode="a",
        )
        self.logger = logging.getLogger(__name__)
        self.logger.info("PowerSchedulerApp started")

        self.create_widgets()

    def create_widgets(self):
        # Status Label
        self.status_label = tk.Label(self.root, text="Status: Idle", font=("Segoe UI", 12, "bold"), fg="#10b981", bg="#f3f4f6")
        self.status_label.pack(pady=(0, 5))

        # Live Countdown Timer
        self.countdown_label = tk.Label(self.root, text="00:00:00", font=("Consolas", 36, "bold"), fg="#1f2937", bg="#f3f4f6")
        self.countdown_label.pack(pady=(0, 20))

        # --- SLEEP SECTION ---
        sleep_frame = tk.LabelFrame(self.root, text=" Quick Sleep ", font=("Segoe UI", 10, "bold"), padx=15, pady=15, bg="#ffffff", relief="flat")
        sleep_frame.pack(fill="x", pady=(0, 15))

        sleep_btn_frame = tk.Frame(sleep_frame, bg="#ffffff")
        sleep_btn_frame.pack()

        intervals = [("15m", 15), ("30m", 30), ("45m", 45), ("1h", 60)]
        for text, mins in intervals:
            btn = tk.Button(sleep_btn_frame, text=text, width=6, font=("Segoe UI", 10),
                            bg="#3b82f6", fg="white", activebackground="#2563eb", activeforeground="white", relief="flat",
                            command=lambda m=mins: self.start_timer(m * 60, "Sleep"))
            btn.pack(side="left", padx=5)

        # --- SHUTDOWN SECTION ---
        shutdown_frame = tk.LabelFrame(self.root, text=" Custom Shutdown ", font=("Segoe UI", 10, "bold"), padx=15, pady=15, bg="#ffffff", relief="flat")
        shutdown_frame.pack(fill="x", pady=(0, 20))

        tk.Label(shutdown_frame, text="Minutes:", font=("Segoe UI", 10), bg="#ffffff").pack(side="left", padx=(0, 10))
        
        self.shutdown_entry = tk.Entry(shutdown_frame, width=10, font=("Segoe UI", 10), relief="solid")
        self.shutdown_entry.pack(side="left", padx=(0, 15))
        self.shutdown_entry.insert(0, "60")

        shutdown_btn = tk.Button(shutdown_frame, text="Set Shutdown", font=("Segoe UI", 10),
                                 bg="#ef4444", fg="white", activebackground="#dc2626", activeforeground="white", relief="flat",
                                 command=self.set_shutdown)
        shutdown_btn.pack(side="left")

        # --- PAUSE / CANCEL SECTION ---
        self.pause_btn = tk.Button(self.root, text="PAUSE", bg="#f59e0b", fg="white",
                   font=("Segoe UI", 10, "bold"), relief="flat", activebackground="#d97706",
                   activeforeground="white", command=self.toggle_pause, state="disabled", height=1)
        self.pause_btn.pack(fill="x", pady=(10, 6), ipady=3)

        cancel_btn = tk.Button(self.root, text="CANCEL ALL ACTIONS", bg="#4b5563", fg="white", 
                   font=("Segoe UI", 12, "bold"), relief="flat", activebackground="#374151", activeforeground="white",
                   command=self.cancel_timer, height=2)
        cancel_btn.pack(fill="x", pady=(0, 0), ipady=9)

    def set_shutdown(self):
        try:
            mins = int(self.shutdown_entry.get())
            if mins <= 0:
                raise ValueError
            self.start_timer(mins * 60, "Shutdown")
        except ValueError:
            messagebox.showerror("Invalid Input", "Please enter a valid positive number for minutes.")

    def start_timer(self, seconds, action):
        self.cancel_timer()  # Reset any existing timers safely
        self.remaining_seconds = seconds
        self.current_action = action
        self.paused = False
        
        self.pause_btn.config(state="normal", text="PAUSE")
        self.logger.info(f"Scheduled {action} for {seconds} seconds")

        color = "#3b82f6" if action == "Sleep" else "#ef4444"
        self.status_label.config(text=f"Status: {action} Scheduled", fg=color)
        self.tick()

    def tick(self):
        if self.remaining_seconds > 0:
            mins, secs = divmod(self.remaining_seconds, 60)
            hours, mins = divmod(mins, 60)
            time_str = f"{hours:02d}:{mins:02d}:{secs:02d}"
            self.countdown_label.config(text=time_str)
            
            self.remaining_seconds -= 1
            self.timer_id = self.root.after(1000, self.tick)
        else:
            self.countdown_label.config(text="00:00:00")
            self.execute_action()

    def execute_action(self):
        action = self.current_action
        self.current_action = None
        self.status_label.config(text="Status: Executing...", fg="#f59e0b")
        self.root.update()

        cmd = self._build_command(action)
        if not cmd:
            self.logger.warning(f"Unsupported action {action} on this OS")
            messagebox.showerror("Unsupported", f"{action} is not supported on this OS.")
            self._reset_ui()
            return

        try:
            self.logger.info(f"Running command for {action}: {cmd}")
            subprocess.run(cmd, check=True)
            self.logger.info(f"Action {action} executed successfully")
        except subprocess.CalledProcessError as e:
            self.logger.exception(f"Failed to execute {action}: {e}")
            messagebox.showerror("Error", f"Failed to execute {action}: {e}")
        except FileNotFoundError:
            self.logger.exception(f"Command not found: {cmd[0]}")
            messagebox.showerror("Error", f"Command not found: {cmd[0]}")

        self._reset_ui()

    def toggle_pause(self):
        if self.remaining_seconds <= 0 or self.current_action is None:
            return

        if not self.paused:
            if self.timer_id is not None:
                self.root.after_cancel(self.timer_id)
                self.timer_id = None
            
            self.paused = True
            self.pause_btn.config(text="RESUME")
            self.status_label.config(text=f"Status: {self.current_action} Paused", fg="#f59e0b")
            self.logger.info(f"Paused {self.current_action} with {self.remaining_seconds} seconds remaining")
        else:
            self.paused = False
            self.pause_btn.config(text="PAUSE")
            self.status_label.config(text=f"Status: {self.current_action} Scheduled", fg="#f59e0b")
            self.logger.info(f"Resumed {self.current_action} with {self.remaining_seconds} seconds remaining")
            self.tick()

    def _is_wsl(self):
        try:
            return "microsoft" in platform.uname().release.lower()
        except Exception:
            return False

    def _build_command(self, action):
        system = platform.system()
        is_wsl = self._is_wsl()

        if action == "Sleep":
            if system == "Windows":
                return ["rundll32.exe", "powrprof.dll,SetSuspendState", "0,1,0"]
            if is_wsl:
                return ["/mnt/c/Windows/System32/rundll32.exe", "powrprof.dll,SetSuspendState", "0,1,0"]
            if system == "Linux":
                return ["systemctl", "suspend"]
            if system == "Darwin":
                return ["pmset", "sleepnow"]
            return None

        if action == "Shutdown":
            if system == "Windows":
                return ["shutdown.exe", "/s", "/t", "0"]
            if is_wsl:
                return ["/mnt/c/Windows/System32/shutdown.exe", "/s", "/t", "0"]
            if system == "Linux":
                return ["systemctl", "poweroff"]
            if system == "Darwin":
                return ["sudo", "shutdown", "-h", "now"]
            return None

    def cancel_timer(self):
        if self.timer_id is not None:
            self.root.after_cancel(self.timer_id)
            self.timer_id = None
            
        system = platform.system()
        is_wsl = self._is_wsl()
        
        try:
            if system == "Windows":
                subprocess.run(["shutdown.exe", "/a"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            elif is_wsl:
                subprocess.run(["/mnt/c/Windows/System32/shutdown.exe", "/a"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except Exception:
            pass # Fails gracefully if no shutdown was actually pending

        self.logger.info("Cancelled all scheduled actions")
        self._reset_ui()

    def _reset_ui(self):
        self.remaining_seconds = 0
        self.current_action = None
        self.paused = False
        self.pause_btn.config(state="disabled", text="PAUSE")
        self.countdown_label.config(text="00:00:00")
        self.status_label.config(text="Status: Idle", fg="#10b981")

if __name__ == "__main__":
    root = tk.Tk()
    app = PowerSchedulerApp(root)
    root.mainloop()