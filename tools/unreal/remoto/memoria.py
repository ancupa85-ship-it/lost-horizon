"""Apunta cada 5 s la memoria del PC: fisica usada, comprometida y su limite (MB). Para al aparecer <salida>.fin."""
import ctypes, os, sys, time


class MS(ctypes.Structure):
    _fields_ = [('dwLength', ctypes.c_ulong), ('dwMemoryLoad', ctypes.c_ulong), ('ullTotalPhys', ctypes.c_ulonglong), ('ullAvailPhys', ctypes.c_ulonglong),
                ('ullTotalPageFile', ctypes.c_ulonglong), ('ullAvailPageFile', ctypes.c_ulonglong), ('ullTotalVirtual', ctypes.c_ulonglong),
                ('ullAvailVirtual', ctypes.c_ulonglong), ('ullAvailExtendedVirtual', ctypes.c_ulonglong)]


def lee():
    m = MS()
    m.dwLength = ctypes.sizeof(MS)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
    mb = 1024 * 1024
    return m.ullTotalPhys // mb, (m.ullTotalPhys - m.ullAvailPhys) // mb, (m.ullTotalPageFile - m.ullAvailPageFile) // mb, m.ullTotalPageFile // mb


sal = sys.argv[1]
with open(sal, 'a') as f:
    if f.tell() == 0:
        f.write('hora,fisica_total_mb,fisica_usada_mb,comprometida_mb,limite_mb\n')
    while not os.path.exists(sal + '.fin'):
        f.write(time.strftime('%Y-%m-%d %H:%M:%S') + ',%d,%d,%d,%d\n' % lee())
        f.flush()
        time.sleep(5)
