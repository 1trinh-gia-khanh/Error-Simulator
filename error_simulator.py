import tkinter as tk
from tkinter import ttk
import ctypes
from ctypes import wintypes
import threading
import queue
import random
import os

if os.name != "nt":
    raise RuntimeError("Chương trình này chỉ chạy trên Windows.")

# Cấu hình
TOTAL = 250
DELAY = 650  # milliseconds
CHECKPOINTS = (45, 65, 120)

# Giới hạn an toàn; khi đạt giới hạn, chờ người dùng đóng bớt hộp thoại.
MAX_OPEN = 120

ERRORS = [
    "Application Error", "System Error", "Runtime Error",
    "File Not Found", "Access Denied", "Configuration Error",
    "Memory Error", "Network Error", "Connection Failed",
    "Unexpected Error", "Operation Failed", "Installation Error",
    "Loading Error", "Security Warning", "Invalid Parameter",
    "Process Error", "Database Error", "Permission Denied",
    "Unknown Error", "Critical Error", "Device Error",
    "Driver Error", "Update Failed", "Service Unavailable",
    "Resource Not Found"
]

# Windows API
user32 = ctypes.WinDLL("user32", use_last_error=True)

MB_OK = 0x00000000
MB_ICONERROR = 0x00000010
MB_YESNO = 0x00000004
MB_ICONQUESTION = 0x00000020
IDYES = 6
WM_CLOSE = 0x0010

MessageBoxW = user32.MessageBoxW
MessageBoxW.argtypes = [
    wintypes.HWND, wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.UINT
]
MessageBoxW.restype = ctypes.c_int

WNDENUMPROC = ctypes.WINFUNCTYPE(
    wintypes.BOOL, wintypes.HWND, wintypes.LPARAM
)

user32.EnumWindows.argtypes = [WNDENUMPROC, wintypes.LPARAM]
user32.EnumWindows.restype = wintypes.BOOL
user32.EnumChildWindows.argtypes = [
    wintypes.HWND, WNDENUMPROC, wintypes.LPARAM
]
user32.EnumChildWindows.restype = wintypes.BOOL
user32.GetWindowThreadProcessId.argtypes = [
    wintypes.HWND, ctypes.POINTER(wintypes.DWORD)
]
user32.GetClassNameW.argtypes = [
    wintypes.HWND, wintypes.LPWSTR, ctypes.c_int
]
user32.GetWindowTextLengthW.argtypes = [wintypes.HWND]
user32.GetWindowTextW.argtypes = [
    wintypes.HWND, wintypes.LPWSTR, ctypes.c_int
]
user32.PostMessageW.argtypes = [
    wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM
]


def get_window_text(hwnd):
    length = user32.GetWindowTextLengthW(hwnd)
    buffer = ctypes.create_unicode_buffer(length + 1)
    user32.GetWindowTextW(hwnd, buffer, length + 1)
    return buffer.value


def close_error_messageboxes():
    """Đóng các MessageBox lỗi của tiến trình hiện tại, không đóng hộp YES/NO."""
    current_pid = os.getpid()

    @WNDENUMPROC
    def enum_window(hwnd, _):
        pid = wintypes.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))

        if pid.value != current_pid:
            return True

        class_name = ctypes.create_unicode_buffer(256)
        user32.GetClassNameW(hwnd, class_name, 256)

        if class_name.value != "#32770" or get_window_text(hwnd) != "Error":
            return True

        child_texts = []

        @WNDENUMPROC
        def read_child(child, __):
            text = get_window_text(child)
            if text:
                child_texts.append(text)
            return True

        user32.EnumChildWindows(hwnd, read_child, 0)

        if any(text in ERRORS for text in child_texts):
            user32.PostMessageW(hwnd, WM_CLOSE, 0, 0)

        return True

    user32.EnumWindows(enum_window, 0)


class ErrorSimulator:
    def __init__(self, root):
        self.root = root
        self.root.title("Error Simulator")
        self.root.geometry("430x430")
        self.root.resizable(False, False)

        self.running = False
        self.waiting_checkpoint = False
        self.total_created = 0
        self.next_id = 1
        self.active_ids = set()
        self.triggered = set()
        self.after_id = None
        self.events = queue.Queue()

        self.build_ui()
        self.root.protocol("WM_DELETE_WINDOW", self.close_app)
        self.root.after(50, self.poll_events)

    def build_ui(self):
        main = ttk.Frame(self.root, padding=12)
        main.pack(fill="both", expand=True)

        ttk.Label(
            main, text="Error Simulator",
            font=("Segoe UI", 17, "bold")
        ).pack(pady=(5, 12))

        self.counter_var = tk.StringVar()
        self.status_var = tk.StringVar(value="Trạng thái: Sẵn sàng")

        ttk.Label(
            main, textvariable=self.counter_var,
            font=("Segoe UI", 11, "bold")
        ).pack(pady=5)

        ttk.Label(main, textvariable=self.status_var).pack(pady=5)

        buttons = ttk.Frame(main)
        buttons.pack(fill="x", pady=15)

        for column in range(3):
            buttons.columnconfigure(column, weight=1)

        ttk.Button(
            buttons, text="BẮT ĐẦU", command=self.start
        ).grid(row=0, column=0, padx=3, sticky="ew")

        ttk.Button(
            buttons, text="DỪNG NGAY", command=self.stop
        ).grid(row=0, column=1, padx=3, sticky="ew")

        ttk.Button(
            buttons, text="ĐÓNG TẤT CẢ", command=self.close_all
        ).grid(row=0, column=2, padx=3, sticky="ew")

        ttk.Separator(main, orient="horizontal").pack(fill="x", pady=12)

        ttk.Label(
            main, text="Các mốc xác nhận: 45 - 65 - 120",
            font=("Segoe UI", 10)
        ).pack(pady=5)

        ttk.Label(
            main,
            text="Thông báo lỗi được mở bằng hộp thoại Windows.",
            wraplength=360,
            justify="center"
        ).pack(pady=5)

        self.update_counter()

    def update_counter(self):
        self.counter_var.set(
            f"Đang mở: {len(self.active_ids)}   |   "
            f"Đã tạo: {self.total_created}/{TOTAL}"
        )

    def error_worker(self, notice_id, text):
        try:
            MessageBoxW(None, text, "Error", MB_OK | MB_ICONERROR)
        finally:
            self.events.put(("closed", notice_id))

    def create_notice(self):
        notice_id = self.next_id
        self.next_id += 1
        error_text = random.choice(ERRORS)

        # Đăng ký trước khi mở luồng để bộ đếm không bị trễ.
        self.active_ids.add(notice_id)
        self.total_created += 1
        self.update_counter()

        threading.Thread(
            target=self.error_worker,
            args=(notice_id, error_text),
            daemon=True
        ).start()

    def ask_checkpoint(self, checkpoint):
        self.waiting_checkpoint = True
        self.status_var.set(f"Đang chờ xác nhận mốc {checkpoint}...")

        def worker():
            result = MessageBoxW(
                None,
                "Bạn muốn tiếp tục không?",
                "Error",
                MB_YESNO | MB_ICONQUESTION
            )
            self.events.put(("checkpoint", result))

        threading.Thread(target=worker, daemon=True).start()

    def process_events(self):
        while True:
            try:
                event, value = self.events.get_nowait()
            except queue.Empty:
                break

            if event == "closed":
                self.active_ids.discard(value)
                self.update_counter()

            elif event == "checkpoint":
                self.waiting_checkpoint = False

                if value == IDYES and self.running:
                    self.status_var.set("Trạng thái: Đang chạy")
                elif value == IDYES:
                    self.status_var.set("Trạng thái: Đã dừng")
                else:
                    self.running = False
                    self.cancel_pending()
                    self.status_var.set("Trạng thái: Đã dừng theo lựa chọn NO")

    def poll_events(self):
        self.process_events()
        self.schedule_next()

        try:
            self.root.after(50, self.poll_events)
        except tk.TclError:
            pass

    def schedule_next(self):
        if not self.running or self.waiting_checkpoint:
            return
        if self.after_id is not None or self.total_created >= TOTAL:
            return
        if len(self.active_ids) >= MAX_OPEN:
            self.status_var.set("Đang chờ đóng bớt thông báo...")
            return

        self.after_id = self.root.after(DELAY, self.generate_one)

    def generate_one(self):
        self.after_id = None
        self.process_events()

        if not self.running or self.waiting_checkpoint:
            return
        if len(self.active_ids) >= MAX_OPEN:
            return
        if self.total_created >= TOTAL:
            self.running = False
            self.status_var.set("Trạng thái: Đã tạo đủ 250 thông báo")
            return

        self.create_notice()
        active_count = len(self.active_ids)

        if active_count in CHECKPOINTS and active_count not in self.triggered:
            self.triggered.add(active_count)
            self.cancel_pending()
            self.ask_checkpoint(active_count)
            return

        if self.total_created >= TOTAL:
            self.running = False
            self.status_var.set("Trạng thái: Đã tạo đủ 250 thông báo")
            return

        self.schedule_next()

    def start(self):
        if self.running or self.waiting_checkpoint:
            return
        if self.total_created >= TOTAL:
            self.status_var.set("Đã đạt giới hạn 250 thông báo.")
            return

        self.running = True
        self.status_var.set("Trạng thái: Đang chạy")
        self.schedule_next()

    def stop(self):
        self.running = False
        self.cancel_pending()
        self.status_var.set("Trạng thái: Đã dừng")

    def cancel_pending(self):
        if self.after_id is not None:
            try:
                self.root.after_cancel(self.after_id)
            except tk.TclError:
                pass
            self.after_id = None

    def close_all(self):
        self.stop()
        close_error_messageboxes()
        self.status_var.set("Đã gửi lệnh đóng các thông báo lỗi.")

    def close_app(self):
        self.running = False
        self.cancel_pending()
        close_error_messageboxes()
        self.root.destroy()


if __name__ == "__main__":
    root = tk.Tk()
    app = ErrorSimulator(root)
    root.mainloop()
