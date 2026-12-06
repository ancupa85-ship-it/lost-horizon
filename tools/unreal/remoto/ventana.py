"""La ventana del editor, fuera de la barra de tareas.

Por qué: con todas sus ventanas minimizadas el editor de Unreal se frena a 3 fotogramas por segundo
(UEditorEngine::ShouldThrottleCPUUsage -> AreAllWindowsHidden -> GetMaxTickRate devuelve 3; no hay opción que lo quite:
«Usar menos CPU en segundo plano» ya está desmarcada y da igual). A 3 fps las pruebas miden mal (un bajón de luz de 50 ms
no cae en ningún fotograma, un «hasta» de 6 s son 18 miradas) y las capturas tardan diez veces más. El 06-12-2026 costó
seis fallos de pruebas que no eran del juego.

Qué hace: si la ventana principal del editor está minimizada, la restaura SIN traerla al frente ni quitarle el foco a lo
que se esté usando en el PC, y la deja debajo de todas las demás ventanas. Si ya está a la vista, no toca nada.

uso: py ventana.py                        (dice lo que ha hecho)
     from ventana import asegurar         asegurar() -> 'restaurada' | 'a la vista' | 'sin editor'"""
import ctypes
import ctypes.wintypes as wt
import os

user32 = ctypes.windll.user32
kernel32 = ctypes.windll.kernel32

SW_SHOWNOACTIVATE = 4
HWND_BOTTOM = 1
SWP_NOSIZE, SWP_NOMOVE, SWP_NOACTIVATE = 0x0001, 0x0002, 0x0010
GW_OWNER = 4
PROCESS_QUERY_LIMITED_INFORMATION = 0x1000

user32.GetWindow.restype = wt.HWND
user32.GetWindow.argtypes = [wt.HWND, wt.UINT]
user32.IsIconic.argtypes = [wt.HWND]
user32.IsWindowVisible.argtypes = [wt.HWND]
user32.ShowWindow.argtypes = [wt.HWND, ctypes.c_int]
user32.SetWindowPos.argtypes = [wt.HWND, wt.HWND, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, wt.UINT]
user32.GetWindowTextLengthW.argtypes = [wt.HWND]
user32.GetWindowThreadProcessId.argtypes = [wt.HWND, ctypes.POINTER(wt.DWORD)]
kernel32.OpenProcess.restype = wt.HANDLE
kernel32.OpenProcess.argtypes = [wt.DWORD, wt.BOOL, wt.DWORD]
kernel32.QueryFullProcessImageNameW.argtypes = [wt.HANDLE, wt.DWORD, wt.LPWSTR, ctypes.POINTER(wt.DWORD)]
kernel32.CloseHandle.argtypes = [wt.HANDLE]


def _proceso(pid):
    h = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
    if not h:
        return ''
    try:
        buf = ctypes.create_unicode_buffer(1024)
        n = wt.DWORD(1024)
        if not kernel32.QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(n)):
            return ''
        return os.path.basename(buf.value).lower()
    finally:
        kernel32.CloseHandle(h)


def ventanas_del_editor():
    """Las ventanas de primer nivel del editor: visibles, con título y sin dueña (la principal y las que se hayan soltado)."""
    hs = []

    @ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)
    def cada(h, _):
        if user32.IsWindowVisible(h) and user32.GetWindowTextLengthW(h) > 0 and not user32.GetWindow(h, GW_OWNER):
            pid = wt.DWORD(0)
            user32.GetWindowThreadProcessId(h, ctypes.byref(pid))
            if _proceso(pid.value) == 'unrealeditor.exe':
                hs.append(h)
        return True

    user32.EnumWindows(cada, 0)
    return hs


def asegurar():
    hs = ventanas_del_editor()
    if not hs:
        return 'sin editor'
    if any(not user32.IsIconic(h) for h in hs):
        return 'a la vista'   # con una sin minimizar ya no se frena
    h = hs[0]
    user32.ShowWindow(h, SW_SHOWNOACTIVATE)
    user32.SetWindowPos(h, HWND_BOTTOM, 0, 0, 0, 0, SWP_NOSIZE | SWP_NOMOVE | SWP_NOACTIVATE)
    return 'restaurada' if not user32.IsIconic(h) else 'sigue minimizada'


if __name__ == '__main__':
    print('ventana del editor: %s' % asegurar())
