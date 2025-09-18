"""
获取虚幻引擎5 Actor对象名称的Python脚本
基于Dumper-7生成的SDK结构
"""
import pymem
import pymem.process
import struct
import ctypes
from ctypes import wintypes

PROCESS_NAME = "LyraGame-Win64-Shipping.exe"

# 基础偏移量（从SDK获取）
OFFSET_GWORLD = 0x6AF5B10
OFFSET_APPEND_STRING = 0x01FC9C10

# 根据SDK的偏移量
UWorld_PersistentLevel = 0x30  # UWorld -> ULevel (PersistentLevel)
ULevel_Actors = 0x98  # ULevel -> TArray<AActor*> (Actors)
AActor_RootComponent = 0x190  # AActor -> USceneComponent (RootComponent)
USceneComponent_RelativeLocation = 0x138  # USceneComponent -> FVector (RelativeLocation)

# UObject结构偏移量（从SDK获取）
UObject_Name = 0x18  # UObject -> FName (Name)

# FName结构（8字节）
FNAME_COMPARISON_INDEX_OFFSET = 0x0  # ComparisonIndex（4字节）
FNAME_NUMBER_OFFSET = 0x4  # Number（4字节）

# TArray结构偏移量 (UE5标准)
TARRAY_DATA_OFFSET = 0x0  # TArray.Data (8字节指针)
TARRAY_COUNT_OFFSET = 0x8  # TArray.ArrayNum (4字节整数)
TARRAY_MAX_OFFSET = 0xC  # TArray.ArrayMax (4字节整数)


def read_pointer(pm, address):
    """读取8字节指针"""
    return pm.read_longlong(address)


def read_int(pm, address):
    """读取4字节整数"""
    return pm.read_int(address)


def read_fvector(pm, address):
    """读取FVector (3个double，24字节)"""
    data = pm.read_bytes(address, 0x18)  # 3个double = 24字节
    x, y, z = struct.unpack("ddd", data)  # 使用"ddd"读取3个double
    return (x, y, z)


def read_fname(pm, address):
    """
    读取FName结构
    返回：(ComparisonIndex, Number)
    """
    comparison_index = read_int(pm, address + FNAME_COMPARISON_INDEX_OFFSET)
    number = read_int(pm, address + FNAME_NUMBER_OFFSET)
    return (comparison_index, number)


def get_fname_string(pm, module_base, comparison_index, number=0):
    """
    使用AppendString函数获取FName的字符串表示
    这个方法模拟SDK中FName::ToString()的功能
    """
    try:
        # 构造FName结构（8字节）
        fname_data = struct.pack("<II", comparison_index, number)

        # 分配内存存储FName
        fname_address = pm.allocate(8)
        pm.write_bytes(fname_address, fname_data, 8)

        # 分配内存存储FString结果（简化处理）
        # UE中FString结构包含指针、长度等，这里简化处理
        buffer_size = 1024
        buffer_address = pm.allocate(buffer_size * 2)  # Unicode字符串，每字符2字节

        # 构造FString结构（简化版本）
        # FString通常包含: Data指针(8字节) + ArrayNum(4字节) + ArrayMax(4字节)
        fstring_address = pm.allocate(16)
        fstring_data = struct.pack("<QII", buffer_address, 0, buffer_size)
        pm.write_bytes(fstring_address, fstring_data, 16)

        # 调用AppendString函数
        append_string_address = module_base + OFFSET_APPEND_STRING

        # 这里需要使用Windows API调用约定
        # 由于直接调用游戏函数比较复杂，我们采用另一种方法
        # 即通过读取GNames来获取名称（如果可用）

        # 释放分配的内存
        pm.free(fname_address)
        pm.free(buffer_address)
        pm.free(fstring_address)

        # 返回一个占位符，实际实现需要更复杂的调用约定
        return f"FName_{comparison_index}_{number}"

    except Exception as e:
        return f"Error_{comparison_index}_{number}"


def get_object_name_simple(pm, module_base, actor_address):
    """
    获取UObject的名称（简化版本）
    从Actor地址读取Name（FName）并尝试转换为字符串
    """
    try:
        # 读取UObject的Name成员（FName结构）
        fname_address = actor_address + UObject_Name
        comparison_index, number = read_fname(pm, fname_address)
        print(comparison_index, number)
        # 如果ComparisonIndex为0，表示没有名称
        if comparison_index == 0:
            return "None"

        # 尝试获取名称字符串
        name = get_fname_string(pm, module_base, comparison_index, number)
        return name

    except Exception as e:
        return f"ErrorReading_{hex(actor_address)}"


def get_object_class_name(pm, actor_address):
    """
    获取对象的类名
    通过读取UObject->Class->Name来获取
    """
    try:
        # UObject结构：Class在偏移量0x10
        class_address = read_pointer(pm, actor_address + 0x10)
        if not class_address:
            return "UnknownClass"

        # 读取UClass的Name（继承自UObject，所以也在0x18偏移）
        class_fname_address = class_address + UObject_Name
        comparison_index, number = read_fname(pm, class_fname_address)

        if comparison_index == 0:
            return "UnknownClass"

        return f"Class_{comparison_index}_{number}"

    except Exception as e:
        return "ErrorClass"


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


def is_valid_location(location):
    """检查坐标是否有效"""
    x, y, z = location
    # 过滤掉无效坐标，比如全是0或者绝对值特别大（UE里常见无效数是±1e10）
    if (x == 0 and y == 0 and z == 0):
        return False
    if abs(x) > 1e6 or abs(y) > 1e6 or abs(z) > 1e6:
        return False
    return True


def analyze_actor(pm, module_base, actor_address, index):
    """
    分析单个Actor并获取其信息
    """
    try:
        # 获取对象名称
        object_name = get_object_name_simple(pm, module_base, actor_address)

        # 获取类名
        class_name = get_object_class_name(pm, actor_address)

        # 获取根组件和位置
        root_component = get_root_component(pm, actor_address)
        location = None
        if root_component:
            location = get_relative_location(pm, root_component)

        # 显示信息
        print(f"\n[{index}] Actor: 0x{actor_address:X}")
        print(f"    对象名称: {object_name}")
        print(f"    类名: {class_name}")
        print(f"    根组件: 0x{root_component:X}" if root_component else "    根组件: None")

        if location and is_valid_location(location):
            print(f"    位置: X:{location[0]:.2f}, Y:{location[1]:.2f}, Z:{location[2]:.2f}")
        else:
            print(f"    位置: 无效或未找到")

        return {
            'address': actor_address,
            'name': object_name,
            'class_name': class_name,
            'root_component': root_component,
            'location': location
        }

    except Exception as e:
        print(f"\n[{index}] Actor: 0x{actor_address:X} - 分析失败: {e}")
        return None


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

        # 分析前20个Actor（避免输出过多）
        max_analyze = min(20, len(actors))
        valid_actors = []

        print(f"\n[+] 分析前 {max_analyze} 个Actor:")
        print("=" * 60)

        for i in range(len(actors)):
            actor_info = analyze_actor(pm, module, actors[i], i)
            if actor_info:
                valid_actors.append(actor_info)

        print(f"\n[+] 总共分析了 {len(valid_actors)} 个有效Actor")

        # 统计类名
        class_counts = {}
        for actor in valid_actors:
            class_name = actor['class_name']
            class_counts[class_name] = class_counts.get(class_name, 0) + 1

        print(f"\n[+] 类名统计:")
        for class_name, count in sorted(class_counts.items(), key=lambda x: x[1], reverse=True):
            print(f"    {class_name}: {count} 个")

    except pymem.exception.PymemError as e:
        print(f"[-] Pymem错误: {e}")
        print("    请确保游戏正在运行且您有足够权限")
    except Exception as e:
        print(f"[-] 发生意外错误: {e}")
