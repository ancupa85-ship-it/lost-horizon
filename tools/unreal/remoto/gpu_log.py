# -*- coding: utf-8 -*-
"""Apunta cada 15 s cómo está la máquina: temperatura, uso, memoria y consumo de la tarjeta (nvidia-smi) y la memoria
libre del sistema, en C:\\LostHorizon\\registros\\gpu_log.csv. Vacía a disco cada línea: si el PC se reinicia solo,
queda escrito cómo estaba justo antes (el 04-12-2026 se reinició dos veces con el PIE en marcha).
uso: py gpu_log.py [horas]"""
import ctypes, os, subprocess, sys, time

HERE = os.path.join('C:' + os.sep, 'LostHorizon', 'registros')
os.makedirs(HERE, exist_ok=True)
horas = float(sys.argv[1]) if len(sys.argv) > 1 else 8.0


class MEM(ctypes.Structure):
    _fields_ = [('dwLength', ctypes.c_ulong), ('dwMemoryLoad', ctypes.c_ulong), ('ullTotalPhys', ctypes.c_ulonglong),
                ('ullAvailPhys', ctypes.c_ulonglong), ('ullTotalPageFile', ctypes.c_ulonglong), ('ullAvailPageFile', ctypes.c_ulonglong),
                ('ullTotalVirtual', ctypes.c_ulonglong), ('ullAvailVirtual', ctypes.c_ulonglong), ('ullAvailExtendedVirtual', ctypes.c_ulonglong)]


def ram_libre_gb():
    m = MEM(); m.dwLength = ctypes.sizeof(MEM)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
    return m.ullAvailPhys / 2.0 ** 30


t0 = time.time()
with open(os.path.join(HERE, 'gpu_log.csv'), 'a', encoding='utf-8') as fh:
    fh.write('# arranque %s (hora, grados, uso %%, VRAM MB, vatios, ventilador %%, RAM libre GB)\n' % time.strftime('%Y-%m-%d %H:%M:%S'))
    while time.time() - t0 < horas * 3600:
        try:
            out = subprocess.run(['nvidia-smi', '--query-gpu=temperature.gpu,utilization.gpu,memory.used,power.draw,fan.speed', '--format=csv,noheader,nounits'],
                                 capture_output=True, text=True, timeout=10, creationflags=0x08000000).stdout.strip()
        except Exception as e:
            out = 'error %s' % e
        fh.write('%s, %s, %.1f\n' % (time.strftime('%H:%M:%S'), out, ram_libre_gb()))
        fh.flush()
        os.fsync(fh.fileno())
        time.sleep(15)
