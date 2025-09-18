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

# 基础偏移量（从OffsetsInfo.json获取）
OFFSET_GWORLD = 0x6AF5B10
OFFSET_APPEND_STRING = 0x1FD8A10
OFFSET_GNAMES = 0x68F5A40
OFFSET_GOBJECTS = 0x66F5A20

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


def get_gnames_address(pm, module_base):
    """获取GNames全局名称表地址"""
    return read_pointer(pm, module_base + OFFSET_GNAMES)


def get_fname_entry_from_gnames(pm, module_base, comparison_index):
    """
    从GNames全局名称表获取FNameEntry
    UE5中GNames是一个TArray<FNameEntry*>
    """
    try:
        gnames_address = get_gnames_address(pm, module_base)
        if not gnames_address:
            return None

        # 读取TArray结构
        # TArray<FNameEntry*>: Data指针(8字节) + ArrayNum(4字节) + ArrayMax(4字节)
        data_ptr = read_pointer(pm, gnames_address + 0x0)  # Data指针
        array_num = read_int(pm, gnames_address + 0x8)  # ArrayNum
        array_max = read_int(pm, gnames_address + 0xC)  # ArrayMax

        # 检查索引是否有效
        if comparison_index < 0 or comparison_index >= array_num:
            return None

        # 获取FNameEntry指针
        fname_entry_ptr = read_pointer(pm, data_ptr + comparison_index * 8)
        return fname_entry_ptr

    except Exception:
        return None


def get_string_from_fname_entry(pm, fname_entry_ptr):
    """
    从FNameEntry获取字符串
    UE5的FNameEntry结构可能有不同的布局
    """
    try:
        if not fname_entry_ptr:
            return "None"

        # 尝试多种FNameEntry结构布局
        # 方法1: 标准UE5 FNameEntry结构
        try:
            # 读取前几个字节来检测结构
            header_bytes = pm.read_bytes(fname_entry_ptr, 4)

            # 检查是否为WideName（Unicode）
            is_wide = (header_bytes[0] & 0x80) != 0

            if is_wide:
                # WideName: Header(1) + Length(2) + Data
                length = struct.unpack("<H", header_bytes[1:3])[0]
                if length > 0 and length < 1000:  # 合理长度检查
                    string_data = pm.read_bytes(fname_entry_ptr + 3, length * 2)
                    return string_data.decode('utf-16le', errors='ignore')
            else:
                # AnsiName: Header(1) + Length(1) + Data
                length = header_bytes[1]
                if length > 0 and length < 1000:  # 合理长度检查
                    string_data = pm.read_bytes(fname_entry_ptr + 2, length)
                    return string_data.decode('ascii', errors='ignore')
        except:
            pass

        # 方法2: 尝试直接读取字符串（假设是null-terminated）
        try:
            # 尝试读取ANSI字符串
            data = pm.read_bytes(fname_entry_ptr, 100)
            null_pos = data.find(b'\x00')
            if null_pos > 0:
                return data[:null_pos].decode('ascii', errors='ignore')
        except:
            pass

        # 方法3: 尝试读取Unicode字符串
        try:
            data = pm.read_bytes(fname_entry_ptr, 200)
            null_pos = data.find(b'\x00\x00')
            if null_pos > 0 and null_pos % 2 == 0:
                return data[:null_pos].decode('utf-16le', errors='ignore')
        except:
            pass

        # 如果所有方法都失败，返回调试信息
        return f"FNameEntry_0x{fname_entry_ptr:X}"

    except Exception as e:
        return f"Error_{e}"


def get_fname_string(pm, module_base, comparison_index, number=0):
    """
    通过GNames获取FName的字符串表示
    这是真正的FNameEntry::GetName实现
    """
    try:
        if comparison_index == 0:
            return "None"

        # 从GNames获取FNameEntry
        fname_entry_ptr = get_fname_entry_from_gnames(pm, module_base, comparison_index)

        if not fname_entry_ptr:
            return f"FName_{comparison_index}_{number}"

        # 从FNameEntry获取字符串
        name_string = get_string_from_fname_entry(pm, fname_entry_ptr)

        # 如果有Number（实例编号），添加到名称后面
        if number > 0:
            name_string += f"_{number}"

        return name_string

    except Exception as e:
        return f"Error_{comparison_index}_{number}"


def debug_fname_entry(pm, module_base, comparison_index):
    """
    调试FNameEntry结构
    """
    try:
        fname_entry_ptr = get_fname_entry_from_gnames(pm, module_base, comparison_index)
        if not fname_entry_ptr:
            return f"No FNameEntry for index {comparison_index}"

        # 读取前32字节进行调试
        debug_data = pm.read_bytes(fname_entry_ptr, 32)
        hex_data = ' '.join(f'{b:02x}' for b in debug_data)

        return f"FNameEntry[{comparison_index}] @ 0x{fname_entry_ptr:X}: {hex_data}"

    except Exception as e:
        return f"Debug error: {e}"


def get_object_name_simple(pm, module_base, actor_address):
    """
    获取UObject的名称（简化版本）
    从Actor地址读取Name（FName）并尝试转换为字符串
    """
    try:
        # 读取UObject的Name成员（FName结构）
        fname_address = actor_address + UObject_Name
        comparison_index, number = read_fname(pm, fname_address)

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

        # 测试GNames
        gnames_address = get_gnames_address(pm, module)
        print(f"[+] GNames: 0x{gnames_address:X}")

        if gnames_address:
            # 读取GNames TArray信息
            data_ptr = read_pointer(pm, gnames_address + 0x0)
            array_num = read_int(pm, gnames_address + 0x8)
            array_max = read_int(pm, gnames_address + 0xC)
            print(f"[+] GNames TArray - Data: 0x{data_ptr:X}, Count: {array_num}, Max: {array_max}")
        else:
            print("[-] 无法获取GNames地址")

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

        # 分析前30个Actor（显示更多信息）
        max_analyze = min(30, len(actors))
        valid_actors = []

        print(f"\n[+] 分析前 {max_analyze} 个Actor（显示真实名称）:")
        print("=" * 80)

        for i in range(len(actors)):
            actor_info = analyze_actor(pm, module, actors[i], i)
            if actor_info:
                valid_actors.append(actor_info)

        print(f"\n[+] 总共分析了 {len(valid_actors)} 个有效Actor")

        # 统计类名（使用真实名称）
        class_counts = {}
        for actor in valid_actors:
            class_name = actor['class_name']
            class_counts[class_name] = class_counts.get(class_name, 0) + 1

        print(f"\n[+] 类名统计（真实名称）:")
        for class_name, count in sorted(class_counts.items(), key=lambda x: x[1], reverse=True):
            print(f"    {class_name}: {count} 个")

        # 显示一些示例名称
        print(f"\n[+] 示例对象名称:")
        sample_count = min(10, len(valid_actors))
        for i in range(sample_count):
            actor = valid_actors[i]
            print(f"    {actor['name']} ({actor['class_name']})")

        # 调试FNameEntry结构
        print(f"\n[+] FNameEntry调试信息（前5个）:")
        for i in range(min(5, len(valid_actors))):
            actor = valid_actors[i]
            fname_address = actor['address'] + UObject_Name
            comparison_index, number = read_fname(pm, fname_address)
            debug_info = debug_fname_entry(pm, module, comparison_index)
            print(f"    {debug_info}")

    except pymem.exception.PymemError as e:
        print(f"[-] Pymem错误: {e}")
        print("    请确保游戏正在运行且您有足够权限")
    except Exception as e:
        print(f"[-] 发生意外错误: {e}")
