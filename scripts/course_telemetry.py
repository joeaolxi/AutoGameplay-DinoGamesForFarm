"""Read positions from the installed Dino game build for gameplay timing."""

import ctypes as C
from ctypes import wintypes as W
import functools
import hashlib
from pathlib import Path
import struct

import psutil


EXE_NAME = "Dino_GamesForFarm-Win64-Shipping.exe"
EXE_SHA256 = "31363229a54a261305940495eef5d9bb5155859be4a10eb12625a6816d4b849a"
WORLD_RVA = 0x2E06530
NAMES_RVA = 0x2CFF5C8
kernel = C.WinDLL("kernel32", use_last_error=True)
psapi = C.WinDLL("psapi", use_last_error=True)


def bind(dll, name, args, returns):
    fn = getattr(dll, name)
    fn.argtypes = args
    fn.restype = returns
    return fn


open_game = bind(kernel, "OpenProcess", [W.DWORD, W.BOOL, W.DWORD], W.HANDLE)
close_game = bind(kernel, "CloseHandle", [W.HANDLE], W.BOOL)
read_memory = bind(kernel, "ReadProcessMemory", [
    W.HANDLE, C.c_void_p, C.c_void_p, C.c_size_t, C.POINTER(C.c_size_t),
], W.BOOL)
list_modules = bind(psapi, "EnumProcessModules", [
    W.HANDLE, C.POINTER(C.c_void_p), W.DWORD, C.POINTER(W.DWORD),
], W.BOOL)


class GameError(RuntimeError):
    """A game error with a fixed, shareable status code."""


class Course:
    def __init__(self):
        games = [p for p in psutil.process_iter(["name"]) if (p.info["name"] or "").casefold() == EXE_NAME.casefold()]
        if len(games) != 1:
            raise GameError("game_process_count")
        try:
            path = Path(games[0].exe())
            if path.name.casefold() != EXE_NAME.casefold():
                raise GameError("unsupported_game_build")
            with path.open("rb") as executable:
                if hashlib.file_digest(executable, "sha256").hexdigest() != EXE_SHA256:
                    raise GameError("unsupported_game_build")
        except (OSError, psutil.Error):
            raise GameError("game_access_failed") from None
        self.pid = games[0].pid
        self.handle = open_game(0x410, False, self.pid)
        if not self.handle:
            raise C.WinError(C.get_last_error())
        modules = (C.c_void_p * 2048)()
        count = W.DWORD()
        if not list_modules(self.handle, modules, C.sizeof(modules), C.byref(count)):
            raise C.WinError(C.get_last_error())
        self.base = modules[0]
        self.names = self.ptr(self.base + NAMES_RVA)

    def close(self):
        close_game(self.handle)

    def read(self, address, size):
        if not 0x10000 < address < 0x800000000000:
            return b""
        buffer = C.create_string_buffer(size)
        if read_memory(self.handle, address, buffer, size, None):
            return buffer.raw
        return b""

    def unpack(self, fmt, address):
        data = self.read(address, struct.calcsize(fmt))
        return struct.unpack(fmt, data) if data else None

    def ptr(self, address):
        item = self.unpack("<Q", address)
        return item[0] if item else 0

    @functools.lru_cache(maxsize=32768)
    def name(self, index):
        if not 0 <= index < 2**21:
            return ""
        chunk = self.ptr(self.names + (index >> 14) * 8)
        entry = self.ptr(chunk + (index & 0x3FFF) * 8)
        data = self.read(entry, 128)
        if not data:
            return ""
        if data[0] & 1:
            return data[16:].decode("utf-16le", "replace").split("\0")[0]
        return data[16:].split(b"\0", 1)[0].decode(errors="replace")

    def object(self, address, *, include_name=False):
        data = self.unpack("<QIIQIIQ", address)
        if not data:
            return "", "", 0
        _, _, _, cls, name, _, outer = data
        class_index = self.unpack("<I", cls + 0x18)
        object_name = self.name(name) if include_name else ""
        class_name = self.name(class_index[0]) if class_index else ""
        return object_name, class_name, outer

    def array(self, address, limit=3000):
        data = self.unpack("<Qii", address)
        if not data:
            return ()
        start, count, capacity = data
        if not 0 < count <= capacity <= limit:
            return ()
        return self.unpack(f"<{count}Q", start) or ()

    def level(self):
        return self.ptr(self.ptr(self.base + WORLD_RVA) + 0x30)

    def actors(self):
        return self.array(self.level() + 0xA0)

    def position(self, component):
        return self.unpack("<3f", component + 0x190)

    def components(self, actor, size=0x500):
        data = self.read(actor, size)
        if not data:
            return
        seen = set()
        for offset in range(0x100, len(data), 8):
            pointer, = struct.unpack_from("<Q", data, offset)
            if pointer in seen or not 0x10000 < pointer < 0x800000000000:
                continue
            seen.add(pointer)
            _, cls, owner = self.object(pointer)
            if owner == actor and cls.endswith("Component"):
                yield pointer, cls
