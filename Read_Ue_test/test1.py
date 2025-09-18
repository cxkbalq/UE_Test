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

# AActor 偏移
AActor_Class = 0x10  # AActor -> UClass* (Class)

# TArray结构偏移量 (UE5标准)
TARRAY_DATA_OFFSET = 0x0  # TArray.Data (8字节指针)
TARRAY_COUNT_OFFSET = 0x8  # TArray.ArrayNum (4字节整数)
TARRAY_MAX_OFFSET = 0xC  # TArray.ArrayMax (4字节整数)

# 敌人相关的类名（根据SDK中的类）
ENEMY_CLASS_NAMES = [
    "LyraCharacter",
    "LyraCharacterWithAbilities",
    "LyraPawn",
    "Character",
    "Pawn",
]

# 需要排除的类名（非敌人）
EXCLUDE_CLASS_NAMES = [
    "PlayerController",
    "SpectatorPawn",
    "PlayerState",
    "HUD",
    "CameraActor",
    "Light",
    "StaticMeshActor",
    "Trigger",
    "Volume",
    "Brush",
    "DecalActor",
    "ParticleSystemActor",
    "AudioComponent",
    "AmbientSound",
    "DirectionalLight",
    "PointLight",
    "SpotLight",
    "SkyLight",
    "PostProcessVolume",
    "CineCameraActor",
    "CameraRig_Crane",
    "CameraRig_Rail",
    "FoliageActor",
    "Landscape",
    "LandscapeProxy",
    "LandscapeStreamingProxy",
    "SplineActor",
    "SplineMeshActor",
    "InstancedStaticMeshActor",
    "HierarchicalInstancedStaticMeshActor",
    "Blueprint",
    "Actor",
    "Object",
    "SceneComponent",
    "PrimitiveComponent",
    "StaticMeshComponent",
    "SkeletalMeshComponent",
    "CapsuleComponent",
    "SphereComponent",
    "BoxComponent",
    "CylinderComponent",
    "ArrowComponent",
    "BillboardComponent",
    "TextRenderComponent",
    "WidgetComponent",
    "AudioComponent",
    "ParticleSystemComponent",
    "LightComponent",
    "DirectionalLightComponent",
    "PointLightComponent",
    "SpotLightComponent",
    "SkyLightComponent",
    "PostProcessComponent",
    "CameraComponent",
    "SpringArmComponent",
    "PawnMovementComponent",
    "CharacterMovementComponent",
    "FloatingPawnMovement",
    "SpectatorPawnMovement",
    "ProjectileMovementComponent",
    "RotatingMovementComponent",
    "InterpToMovementComponent",
    "SplineComponent",
    "SplineMeshComponent",
    "InstancedStaticMeshComponent",
    "HierarchicalInstancedStaticMeshComponent",
    "DestructibleComponent",
    "RadialForceComponent",
    "RadialImpulseComponent",
    "ForceFieldComponent",
    "ForceFieldShapeComponent",
    "ForceFieldShapeBoxComponent",
    "ForceFieldShapeCapsuleComponent",
    "ForceFieldShapeSphereComponent",
    "ForceFieldShapeCylinderComponent",
    "ForceFieldShapeConeComponent",
    "ForceFieldShapeTorusComponent",
]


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


def read_string(pm, address, max_length=256):
    """读取字符串"""
    try:
        data = pm.read_bytes(address, max_length)
        # 找到第一个null终止符
        null_pos = data.find(b'\x00')
        if null_pos != -1:
            data = data[:null_pos]
        return data.decode('utf-8', errors='ignore')
    except:
        return ""


def get_actor_class_name(pm, actor_address):
    """获取Actor的类名"""
    try:
        # 获取UClass指针
        class_ptr = read_pointer(pm, actor_address + AActor_Class)
        if not class_ptr:
            return ""

        # 在UClass中，类名通常在Name字段中
        # 这里简化处理，实际可能需要更复杂的偏移计算
        # 暂时返回一个标识，表示这是一个有效的Actor
        return "Actor"
    except:
        return ""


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
    """敌人检测逻辑"""
    try:
        # 获取类名
        class_name = get_actor_class_name(pm, actor_address)
        print(class_name)
        # 检查是否在排除列表中
        for exclude_name in EXCLUDE_CLASS_NAMES:
            if exclude_name.lower() in class_name.lower():
                return False

        # 检查是否有RootComponent（有RootComponent的通常是可移动的Actor）
        root_component = get_root_component(pm, actor_address)
        if not root_component:
            return False

        # 检查位置是否有效
        location = get_relative_location(pm, root_component)
        if not is_valid_location(location):
            return False

        # 如果通过了所有检查，认为是敌人
        return True

    except:
        return False


def is_valid_location(location):
    """检查坐标是否有效"""
    x, y, z = location
    # 过滤掉无效坐标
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
        print(f"[+] UWor·ld: 0x{uworld:X}")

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
        total_checked = 0

        for i, actor_address in enumerate(actors):
            total_checked += 1

            if is_enemy_actor(pm, actor_address):
                root_component = get_root_component(pm, actor_address)
                location = get_relative_location(pm, root_component)

                print(f"\n    敌人[{enemy_count}] AActor: 0x{actor_address:X}")
                print(f"        RootComponent: 0x{root_component:X}")
                print(f"        位置 -> X:{location[0]:.2f}, Y:{location[1]:.2f}, Z:{location[2]:.2f}")

                enemy_count += 1

        print(f"\n[+] 检查了 {total_checked} 个Actor")
        print(f"[+] 找到 {enemy_count} 个有效敌人")

    except pymem.exception.PymemError as e:
        print(f"[-] Pymem错误: {e}")
        print("    请确保游戏正在运行且您有足够权限")
    except Exception as e:
        print(f"[-] 发生意外错误: {e}")