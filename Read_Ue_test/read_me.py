# from os import times
# import pymem
# import pymem.process
# import struct
#
# PROCESS_NAME = "LyraGame-Win64-Shipping.exe"
#
# OFFSET_GWORLD       = 0x6AF5B10
# UWorld_GameInstance = 0x190
#
# UGameInstance_LocalPlayers = 0x38
# ULocalPlayer_PlayerController = 0x30
# APlayerController_LastSpectatorSyncLocation = 0x3A8
#
# def read_pointer(pm, address):
#     return pm.read_longlong(address)
#
# def read_fvector(pm, address):
#     data = pm.read_bytes(address, 0x18)  # FVector是3个double，总共24字节
#     x, y, z = struct.unpack("ddd", data)  # 使用"ddd"读取3个double
#     return (x, y, z)
#
# def read_int(pm, address):
#     return pm.read_int(address)
#
# def get_uworld(pm, module_base):
#     return read_pointer(pm, module_base + OFFSET_GWORLD)
#
# def get_gameinstance(pm, uworld):
#     return read_pointer(pm, uworld + UWorld_GameInstance)
#
# def get_localplayers(pm, gameinstance):
#     array_base = gameinstance + UGameInstance_LocalPlayers
#
#     data_ptr = read_pointer(pm, array_base)       # TArray.Data
#     count    = read_int(pm, array_base + 0x8)     # TArray.Count
#
#     print(f"[+] LocalPlayers Count: {count}")
#     for i in range(count):
#         lp = read_pointer(pm, data_ptr + i * 0x8)  # LocalPlayer*
#         print(f"    LocalPlayer[{i}] : 0x{lp:X}")
#
#         player_controller = read_pointer(pm, lp + ULocalPlayer_PlayerController)
#         print(f"    PlayerController : 0x{player_controller:X}")
#
#         # 读取 LastSpectatorSyncLocation
#         vec = read_fvector(pm, player_controller + APlayerController_LastSpectatorSyncLocation)
#         print(f"    LastSpectatorSyncLocation -> X:{vec[0]:.2f}, Y:{vec[1]:.2f}, Z:{vec[2]:.2f}")
#
# if __name__ == "__main__":
#     pm = pymem.Pymem(PROCESS_NAME)
#     module = pymem.process.module_from_name(pm.process_handle, PROCESS_NAME).lpBaseOfDll
#
#     uworld = get_uworld(pm, module)
#     gi = get_gameinstance(pm, uworld)
#     print(f"[+] GameInstance: 0x{gi:X}")
#     get_localplayers(pm, gi)
import time
from os import times
import pymem
import pymem.process
import struct

PROCESS_NAME = "LyraGame-Win64-Shipping.exe"

OFFSET_GWORLD = 0x6AF5B10
UWorld_GameInstance = 0x190

UGameInstance_LocalPlayers = 0x38
ULocalPlayer_PlayerController = 0x30

# PlayerController 偏移
APlayerController_AcknowledgedPawn = 0x318  # AcknowledgedPawn 指针

# AActor 偏移 (Pawn 继承自 AActor)
AActor_RootComponent = 0x190  # RootComponent 指针

# USceneComponent 偏移 (RootComponent 是 USceneComponent)
USceneComponent_RelativeLocation = 0x138  # RelativeLocation (FVector)


def read_pointer(pm, address):
    return pm.read_longlong(address)


def read_fvector(pm, address):
    data = pm.read_bytes(address, 0x18)  # FVector是3个double，总共24字节
    x, y, z = struct.unpack("ddd", data)  # 使用"ddd"读取3个double
    return (x, y, z)


def read_int(pm, address):
    return pm.read_int(address)


def get_uworld(pm, module_base):
    return read_pointer(pm, module_base + OFFSET_GWORLD)


def get_gameinstance(pm, uworld):
    return read_pointer(pm, uworld + UWorld_GameInstance)


def get_localplayers(pm, gameinstance):
    array_base = gameinstance + UGameInstance_LocalPlayers

    data_ptr = read_pointer(pm, array_base)  # TArray.Data
    count = read_int(pm, array_base + 0x8)  # TArray.Count

    print(f"[+] LocalPlayers Count: {count}")
    for i in range(count):
        lp = read_pointer(pm, data_ptr + i * 0x10)  # LocalPlayer*
        print(f"    LocalPlayer[{i}] : 0x{lp:X}")

        player_controller = read_pointer(pm, lp + ULocalPlayer_PlayerController)
        print(f"    PlayerController : 0x{player_controller:X}")

        # 获取 AcknowledgedPawn (玩家角色)
        pawn = read_pointer(pm, player_controller + APlayerController_AcknowledgedPawn)
        print(f"    AcknowledgedPawn : 0x{pawn:X}")

        if pawn != 0:
            # 获取 RootComponent
            root_component = read_pointer(pm, pawn + AActor_RootComponent)
            print(f"    RootComponent : 0x{root_component:X}")

            if root_component != 0:
                # 读取玩家位置
                while True:
                    time.sleep(0.5)
                    location = read_fvector(pm, root_component + USceneComponent_RelativeLocation)
                    print(f"    Player Location -> X:{location[0]:.2f}, Y:{location[1]:.2f}, Z:{location[2]:.2f}")



if __name__ == "__main__":
    pm = pymem.Pymem(PROCESS_NAME)
    module = pymem.process.module_from_name(pm.process_handle, PROCESS_NAME).lpBaseOfDll

    uworld = get_uworld(pm, module)
    gi = get_gameinstance(pm, uworld)
    print(f"[+] GameInstance: 0x{gi:X}")
    get_localplayers(pm, gi)