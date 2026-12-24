"""Send a left click only while the selected Dino window is in the foreground."""

import ctypes as C
from ctypes import wintypes as W
import time

from course_telemetry import GameError


user = C.WinDLL("user32", use_last_error=True)
kernel = C.WinDLL("kernel32", use_last_error=True)
create_mutex = kernel.CreateMutexW
create_mutex.argtypes = [C.c_void_p, W.BOOL, W.LPCWSTR]
create_mutex.restype = W.HANDLE
close_handle = kernel.CloseHandle
close_handle.argtypes = [W.HANDLE]
close_handle.restype = W.BOOL


def bind(name, args, result):
    function = getattr(user, name)
    function.argtypes = args
    function.restype = result
    return function


foreground = bind("GetForegroundWindow", [], W.HWND)
window_pid = bind("GetWindowThreadProcessId", [W.HWND, C.POINTER(W.DWORD)], W.DWORD)
window_visible = bind("IsWindowVisible", [W.HWND], W.BOOL)
activate = bind("SetForegroundWindow", [W.HWND], W.BOOL)
enumeration_callback = C.WINFUNCTYPE(W.BOOL, W.HWND, W.LPARAM)
enumerate_windows = bind("EnumWindows", [enumeration_callback, W.LPARAM], W.BOOL)
client_rect = bind("GetClientRect", [W.HWND, C.POINTER(W.RECT)], W.BOOL)
client_to_screen = bind("ClientToScreen", [W.HWND, C.POINTER(W.POINT)], W.BOOL)
set_cursor = bind("SetCursorPos", [C.c_int, C.c_int], W.BOOL)
get_cursor = bind("GetCursorPos", [C.POINTER(W.POINT)], W.BOOL)
key_state = bind("GetAsyncKeyState", [C.c_int], C.c_short)


class MouseInput(C.Structure):
    _fields_ = [("dx", W.LONG), ("dy", W.LONG), ("data", W.DWORD),
                ("flags", W.DWORD), ("time", W.DWORD), ("extra", C.c_size_t)]


class Input(C.Structure):
    _fields_ = [("type", W.DWORD), ("mouse", MouseInput)]


send_input = bind("SendInput", [W.UINT, C.POINTER(Input), C.c_int], W.UINT)


class GameInput:
    def __init__(self, pid):
        self.pid = pid
        self.target = None
        self.point = None
        self.mutex = create_mutex(None, False, "Local\\DinoGamesForFarmGameplayController")
        if not self.mutex:
            raise C.WinError(C.get_last_error())
        if C.get_last_error() == 183:
            self.close()
            raise GameError("controller_already_running")

    def close(self):
        close_handle(self.mutex)

    def check(self):
        if key_state(0x77) & 0x8001:
            raise GameError("stop_requested")
        window = foreground()
        pid = W.DWORD()
        window_pid(window, C.byref(pid))
        if pid.value != self.pid or (self.target and self.target != window):
            raise GameError("game_not_foreground")
        if self.point:
            pointer = W.POINT()
            if not get_cursor(C.byref(pointer)) or (pointer.x, pointer.y) != self.point:
                raise GameError("pointer_moved")
        return window

    def arm(self):
        candidates = []

        @enumeration_callback
        def find_game(window, _):
            pid = W.DWORD()
            window_pid(window, C.byref(pid))
            if pid.value == self.pid and window_visible(window):
                candidates.append(window)
            return True

        enumerate_windows(find_game, 0)
        if len(candidates) == 1 and foreground() != candidates[0]:
            activate(candidates[0])
            time.sleep(0.12)
        self.target = self.check()
        rect = W.RECT()
        if not client_rect(self.target, C.byref(rect)):
            raise C.WinError(C.get_last_error())
        point = W.POINT(round(rect.right * 0.34), round(rect.bottom * 0.11))
        if not client_to_screen(self.target, C.byref(point)) or not set_cursor(point.x, point.y):
            raise C.WinError(C.get_last_error())
        self.point = point.x, point.y

    @staticmethod
    def send(flags):
        event = Input(0, MouseInput(0, 0, 0, flags, 0, 0))
        if send_input(1, C.byref(event), C.sizeof(event)) != 1:
            raise C.WinError(C.get_last_error())

    def click(self):
        self.check()
        self.send(0x0002)
        try:
            time.sleep(0.028)
        finally:
            self.send(0x0004)
