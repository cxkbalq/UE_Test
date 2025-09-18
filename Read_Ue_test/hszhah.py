"""
调试GNames的简单脚本
用于分析FNameEntry结构
"""
import pymem
import pymem.process
import struct

PROCESS_NAME = "LyraGame-Win64-Shipping.exe"

# 偏移量
OFFSET_GNAMES = 0x68F5A40


def read_pointer(pm, address):
    """读取8字节指针"""
    return pm.read_longlong(address)


def read_int(pm, address):
    """读取4字节整数"""
    return pm.read_int(address)


def get_gnames_address(pm, module_base):
    """获取GNames全局名称表地址"""
    return read_pointer(pm, module_base + OFFSET_GNAMES)


def debug_gnames_structure(pm, module_base):
    """调试GNames结构"""
    try:
        gnames_address = get_gnames_address(pm, module_base)
        print(f"[+] GNames地址: 0x{gnames_address:X}")

        if not gnames_address:
            print("[-] 无法获取GNames地址")
            return

        # 读取TArray结构
        data_ptr = read_pointer(pm, gnames_address + 0x0)
        array_num = read_int(pm, gnames_address + 0x8)
        array_max = read_int(pm, gnames_address + 0xC)

        print(f"[+] GNames TArray:")
        print(f"    Data指针: 0x{data_ptr:X}")
        print(f"    ArrayNum: {array_num}")
        print(f"    ArrayMax: {array_max}")

        # 检查前几个FNameEntry
        print(f"\n[+] 前10个FNameEntry:")
        for i in range(min(10, array_num)):
            fname_entry_ptr = read_pointer(pm, data_ptr + i * 8)
            if fname_entry_ptr:
                # 读取前16字节
                data = pm.read_bytes(fname_entry_ptr, 16)
                hex_data = ' '.join(f'{b:02x}' for b in data)

                # 尝试解析为字符串
                try:
                    # 尝试ANSI
                    null_pos = data.find(b'\x00')
                    if null_pos > 0:
                        ascii_str = data[:null_pos].decode('ascii', errors='ignore')
                        print(f"    [{i:2d}] 0x{fname_entry_ptr:X}: {hex_data} -> '{ascii_str}'")
                    else:
                        print(f"    [{i:2d}] 0x{fname_entry_ptr:X}: {hex_data}")
                except:
                    print(f"    [{i:2d}] 0x{fname_entry_ptr:X}: {hex_data}")
            else:
                print(f"    [{i:2d}] NULL")

    except Exception as e:
        print(f"[-] 错误: {e}")


if __name__ == "__main__":
    try:
        pm = pymem.Pymem(PROCESS_NAME)
        module = pymem.process.module_from_name(pm.process_handle, PROCESS_NAME).lpBaseOfDll
        print(f"[+] 进程找到: {PROCESS_NAME}")
        print(f"[+] 模块基址: 0x{module:X}")

        debug_gnames_structure(pm, module)

    except pymem.exception.PymemError as e:
        print(f"[-] Pymem错误: {e}")
    except Exception as e:
        print(f"[-] 发生错误: {e}")
