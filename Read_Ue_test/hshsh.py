import pymem
import pymem.process
import ctypes
from ctypes import wintypes
import struct

PROCESS_NAME = "AncientVersion-Win64-Shipping.exe"

# ---------------------------
# 获取模块基址
# ---------------------------
def get_module_base(pid, module_name: str):
    TH32CS_SNAPMODULE = 0x00000008
    TH32CS_SNAPMODULE32 = 0x00000010

    class MODULEENTRY32(ctypes.Structure):
        _fields_ = [
            ("dwSize", wintypes.DWORD),
            ("th32ModuleID", wintypes.DWORD),
            ("th32ProcessID", wintypes.DWORD),
            ("GlblcntUsage", wintypes.DWORD),
            ("ProccntUsage", wintypes.DWORD),
            ("modBaseAddr", ctypes.POINTER(ctypes.c_byte)),
            ("modBaseSize", wintypes.DWORD),
            ("hModule", wintypes.HMODULE),
            ("szModule", wintypes.WCHAR * 256),
            ("szExePath", wintypes.WCHAR * wintypes.MAX_PATH),
        ]

    CreateToolhelp32Snapshot = ctypes.windll.kernel32.CreateToolhelp32Snapshot
    Module32First = ctypes.windll.kernel32.Module32FirstW
    Module32Next = ctypes.windll.kernel32.Module32NextW

    h_snapshot = CreateToolhelp32Snapshot(TH32CS_SNAPMODULE | TH32CS_SNAPMODULE32, pid)
    me32 = MODULEENTRY32()
    me32.dwSize = ctypes.sizeof(MODULEENTRY32)

    if not Module32First(h_snapshot, ctypes.byref(me32)):
        return None

    while True:
        if me32.szModule == module_name:
            base_addr = ctypes.addressof(me32.modBaseAddr.contents)
            return base_addr
        if not Module32Next(h_snapshot, ctypes.byref(me32)):
            break
    return None


# ---------------------------
# 读取内存的封装
# ---------------------------
def read_long(pm, addr):
    return pm.read_longlong(addr)

def read_float(pm, addr):
    data = pm.read_bytes(addr, 4)
    return struct.unpack("f", data)[0]


# ---------------------------
# 主逻辑
# ---------------------------
def main():
    pm = pymem.Pymem(PROCESS_NAME)
    pid = pm.process_id
    print(f"[+] 进程 PID: {pid}")

    base = get_module_base(pid, PROCESS_NAME)
    if not base:
        print("[-] 获取模块基址失败")
        return
    print(f"[+] 模块基址: {hex(base)}")

    # 偏移 (示例，按你提供的为准)
    gworld_offset = 0x446d5e0
    gname_offset = 0x431bac0
    canvas_offset = 0x83ACA20

    GWorld = read_long(pm, base + gworld_offset)
    # GName = base + gname_offset
    # Canvas = read_long(pm, base + canvas_offset)

    print(f"[+] GWorld = {hex(GWorld)}")
    # print(f"[+] GName  = {hex(GName)}")
    # print(f"[+] Canvas = {hex(Canvas)}")

    if GWorld > 0xFFFFFFFF :
        OwningGameInstance = read_long(pm, GWorld + 0x180)
        print(f"[+] OwningGameInstance = {hex(OwningGameInstance)}")

        ULocalPlayer = read_long(pm, OwningGameInstance + 0x38)
        print(f"[+] 1ULocalPlayer = {hex(ULocalPlayer)}")

        # 这里你之前又重新覆盖了 ULocalPlayer = ReadLong(OwningGameInstance + 0x00)，如果确定需要可以加
        ULocalPlayer = read_long(pm, ULocalPlayer + 0x00)
        print(f"[+] 2ULocalPlayer = {hex(ULocalPlayer)}")
        PlayerController = read_long(pm, ULocalPlayer + 0x30)
        print(f"[+] PlayerController = {hex(PlayerController)}")

        Pawn = read_long(pm, PlayerController + 0x250)
        print(f"[+] Pawn = {hex(Pawn)}")

        RootComponent = read_long(pm, Pawn + 0x130)
        print(f"[+] RootComponent = {hex(RootComponent)}")

        # 读取位置
        x = read_float(pm, RootComponent + 0x11c + 0x0)
        y = read_float(pm, RootComponent + 0x11c + 0x4)
        z = read_float(pm, RootComponent + 0x11c + 0x8)
        print(f"[+] 坐标 = X:{x:.2f}, Y:{y:.2f}, Z:{z:.2f}")


if __name__ == "__main__":
    main()
