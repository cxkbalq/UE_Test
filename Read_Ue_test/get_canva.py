import pymem
import pymem.process
import struct

PROCESS_NAME = "LyraGame-Win64-Shipping.exe"

# 基础偏移量
OFFSET_GWORLD = 0x6AF5B10

# 根据SDK的偏移量
UWorld_PersistentLevel = 0x30  # UWorld -> ULevel (PersistentLevel)
ULevel_Actors = 0x98  # ULevel -> TArray<AActor*> (Actors)
AActor_RootComponent = 0x190  # AActor -> USceneComponent (RootComponent)
USceneComponent_RelativeLocation = 0x138  # USceneComponent -> FVector (RelativeLocation)

# PlayerController 偏移
APlayerController_MyHUD = 0x328  # APlayerController -> AHUD (MyHUD)

# HUD 偏移
AHUD_PlayerOwner = 0x278  # AHUD -> APlayerController (PlayerOwner)
AHUD_Canvas = 0x2C8  # AHUD -> UCanvas (Canvas)
AHUD_DebugCanvas = 0x2D0  # AHUD -> UCanvas (DebugCanvas)

# Canvas 偏移
UCanvas_OrgX = 0x28  # UCanvas -> float (OrgX)
UCanvas_OrgY = 0x2C  # UCanvas -> float (OrgY)
UCanvas_ClipX = 0x30  # UCanvas -> float (ClipX)
UCanvas_ClipY = 0x34  # UCanvas -> float (ClipY)
UCanvas_DrawColor = 0x38  # UCanvas -> FColor (DrawColor)
UCanvas_SizeX = 0x40  # UCanvas -> int32 (SizeX)
UCanvas_SizeY = 0x44  # UCanvas -> int32 (SizeY)

# TArray结构偏移量
TARRAY_DATA_OFFSET = 0x0  # TArray.Data
TARRAY_COUNT_OFFSET = 0x8  # TArray.Count
TARRAY_MAX_OFFSET = 0xC  # TArray.ArrayMax


def read_pointer(pm, address):
    """读取8字节指针"""
    return pm.read_longlong(address)


def read_float(pm, address):
    """读取4字节浮点数"""
    return pm.read_float(address)


def read_int(pm, address):
    """读取4字节整数"""
    return pm.read_int(address)


def read_fvector(pm, address):
    """读取FVector (3个double，24字节)"""
    data = pm.read_bytes(address, 0x18)  # 3个double = 24字节
    x, y, z = struct.unpack("ddd", data)  # 使用"ddd"读取3个double
    return (x, y, z)


def read_fcolor(pm, address):
    """读取FColor (4字节)"""
    return pm.read_int(address)


def get_uworld(pm, module_base):
    """获取UWorld对象地址"""
    return read_pointer(pm, module_base + OFFSET_GWORLD)


def get_ulevel(pm, uworld_address):
    """从UWorld获取ULevel (PersistentLevel)地址"""
    return read_pointer(pm, uworld_address + UWorld_PersistentLevel)


def get_actors_in_level(pm, ulevel_address):
    """从ULevel的Actors TArray获取AActor指针列表"""
    actors_array_base = ulevel_address + ULevel_Actors

    data_ptr = read_pointer(pm, actors_array_base + TARRAY_DATA_OFFSET)
    count = read_int(pm, actors_array_base + TARRAY_COUNT_OFFSET)
    max_count = read_int(pm, actors_array_base + TARRAY_MAX_OFFSET)

    print(f"[+] Actors TArray Data Pointer: 0x{data_ptr:X}")
    print(f"[+] Actors TArray Count: {count}")
    print(f"[+] Actors TArray Max: {max_count}")

    actors = []
    for i in range(count):
        actor_ptr = read_pointer(pm, data_ptr + i * 0x8)  # 每个actor指针8字节
        if actor_ptr:  # 确保指针不为空
            actors.append(actor_ptr)
    return actors


def get_root_component(pm, actor_address):
    """从AActor获取USceneComponent (RootComponent)地址"""
    return read_pointer(pm, actor_address + AActor_RootComponent)


def get_relative_location(pm, scene_component_address):
    """从USceneComponent获取FVector (RelativeLocation)"""
    return read_fvector(pm, scene_component_address + USceneComponent_RelativeLocation)


def get_hud_from_player_controller(pm, player_controller_address):
    """从PlayerController获取HUD地址"""
    return read_pointer(pm, player_controller_address + APlayerController_MyHUD)


def get_canvas_from_hud(pm, hud_address):
    """从HUD获取Canvas地址"""
    return read_pointer(pm, hud_address + AHUD_Canvas)


def get_debug_canvas_from_hud(pm, hud_address):
    """从HUD获取DebugCanvas地址"""
    return read_pointer(pm, hud_address + AHUD_DebugCanvas)


def get_canvas_info(pm, canvas_address):
    """获取Canvas信息"""
    if not canvas_address:
        return None

    org_x = read_float(pm, canvas_address + UCanvas_OrgX)
    org_y = read_float(pm, canvas_address + UCanvas_OrgY)
    clip_x = read_float(pm, canvas_address + UCanvas_ClipX)
    clip_y = read_float(pm, canvas_address + UCanvas_ClipY)
    draw_color = read_fcolor(pm, canvas_address + UCanvas_DrawColor)
    size_x = read_int(pm, canvas_address + UCanvas_SizeX)
    size_y = read_int(pm, canvas_address + UCanvas_SizeY)

    return {
        'org_x': org_x,
        'org_y': org_y,
        'clip_x': clip_x,
        'clip_y': clip_y,
        'draw_color': draw_color,
        'size_x': size_x,
        'size_y': size_y
    }


def is_player_controller(pm, actor_address):
    """简单的PlayerController检测"""
    try:
        # 这里可以添加更复杂的检测逻辑
        # 比如检查Actor的类名等
        return True  # 暂时返回所有Actor
    except:
        return False


if __name__ == "__main__":
    try:
        pm = pymem.Pymem(PROCESS_NAME)
        module = pymem.process.module_from_name(pm.process_handle, PROCESS_NAME).lpBaseOfDll
        print(f"[+] 进程找到: {PROCESS_NAME}")
        print(f"[+] 模块基址: 0x{module:X}")

        uworld = get_uworld(pm, module)
        print(f"[+] UWorld: 0x{uworld:X}")

        if not uworld:
            print("[-] 无法获取UWorld地址，退出")
            exit()

        ulevel = get_ulevel(pm, uworld)
        print(f"[+] ULevel (PersistentLevel): 0x{ulevel:X}")

        if not ulevel:
            print("[-] 无法获取ULevel地址，退出")
            exit()

        actors = get_actors_in_level(pm, ulevel)
        print(f"[+] 在ULevel中找到 {len(actors)} 个AActor")

        # 查找PlayerController并获取Canvas
        for i, actor_address in enumerate(actors):
            if is_player_controller(pm, actor_address):
                print(f"\n    PlayerController[{i}] AActor: 0x{actor_address:X}")

                # 获取HUD
                hud = get_hud_from_player_controller(pm, actor_address)
                if hud:
                    print(f"        HUD: 0x{hud:X}")

                    # 获取Canvas
                    canvas = get_canvas_from_hud(pm, hud)
                    if canvas:
                        print(f"        Canvas: 0x{canvas:X}")
                        canvas_info = get_canvas_info(pm, canvas)
                        if canvas_info:
                            print(f"        Canvas信息:")
                            print(f"            OrgX: {canvas_info['org_x']:.2f}")
                            print(f"            OrgY: {canvas_info['org_y']:.2f}")
                            print(f"            ClipX: {canvas_info['clip_x']:.2f}")
                            print(f"            ClipY: {canvas_info['clip_y']:.2f}")
                            print(f"            SizeX: {canvas_info['size_x']}")
                            print(f"            SizeY: {canvas_info['size_y']}")
                            print(f"            DrawColor: 0x{canvas_info['draw_color']:08X}")

                    # 获取DebugCanvas
                    debug_canvas = get_debug_canvas_from_hud(pm, hud)
                    if debug_canvas:
                        print(f"        DebugCanvas: 0x{debug_canvas:X}")
                        debug_canvas_info = get_canvas_info(pm, debug_canvas)
                        if debug_canvas_info:
                            print(f"        DebugCanvas信息:")
                            print(f"            SizeX: {debug_canvas_info['size_x']}")
                            print(f"            SizeY: {debug_canvas_info['size_y']}")

    except pymem.exception.PymemError as e:
        print(f"[-] Pymem错误: {e}")
        print("    请确保游戏正在运行且您有足够权限")
    except Exception as e:
        print(f"[-] 发生意外错误: {e}")