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

# TArray结构偏移量 (UE5标准)
TARRAY_DATA_OFFSET = 0x0  # TArray.Data (8字节指针)
TARRAY_COUNT_OFFSET = 0x8  # TArray.ArrayNum (4字节整数)
TARRAY_MAX_OFFSET = 0xC  # TArray.ArrayMax (4字节整数)


def read_pointer(pm, address):
    """读取8字节指针"""
    return pm.read_longlong(address)


def read_fvector(pm, address):
    """读取FVector (3个double，24字节)"""
    data = pm.read_bytes(address, 0x18)  # 3个double = 24字节
    x, y, z = struct.unpack("ddd", data)  # 使用"ddd"读取3个double
    return (x, y, z)


def read_int(pm, address):
    """读取4字节整数"""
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


def is_enemy_actor(pm, actor_address):
    """简单的敌人检测逻辑 - 可以根据需要扩展"""
    try:
        # 这里可以添加更复杂的敌人检测逻辑（例如判断类名、ID等）
        return True  # 暂时认为所有Actor都是敌人
    except:
        return False


def is_valid_location(location):
    """检查坐标是否有效"""
    x, y, z = location
    # 过滤掉无效坐标，比如全是0或者绝对值特别大（UE里常见无效数是±1e10）
    if (x == 0 and y == 0 and z == 0):
        return False
    if abs(x) > 1e6 or abs(y) > 1e6 or abs(z) > 1e6:
        return False
    return True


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

        enemy_count = 0
        for i, actor_address in enumerate(actors):
            if is_enemy_actor(pm, actor_address):
                root_component = get_root_component(pm, actor_address)
                if not root_component:
                    continue

                location = get_relative_location(pm, root_component)
                if not is_valid_location(location):
                    continue  # 跳过无效坐标

                print(f"\n    敌人[{enemy_count}] AActor: 0x{actor_address:X}")
                print(f"        RootComponent: 0x{root_component:X}")
                print(f"        位置 -> X:{location[0]:.2f}, Y:{location[1]:.2f}, Z:{location[2]:.2f}")

                enemy_count += 1

        print(f"\n[+] 总共找到 {enemy_count} 个有效敌人")

    except pymem.exception.PymemError as e:
        print(f"[-] Pymem错误: {e}")
        print("    请确保游戏正在运行且您有足够权限")
    except Exception as e:
        print(f"[-] 发生意外错误: {e}")
