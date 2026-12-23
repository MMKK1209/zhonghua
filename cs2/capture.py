"""把 CS2 游戏窗口（仅这一个窗口）存成图片。"""
import ctypes
from ctypes import wintypes as w

from PIL import Image

u, g = ctypes.WinDLL("user32"), ctypes.WinDLL("gdi32")
u.SetProcessDPIAware()
for f, res, args in ((u.GetDC, w.HDC, [w.HWND]), (u.PrintWindow, w.BOOL, [w.HWND, w.HDC, w.UINT]),
                     (g.CreateCompatibleDC, w.HDC, [w.HDC]), (g.SelectObject, w.HGDIOBJ, [w.HDC, w.HGDIOBJ]),
                     (g.CreateCompatibleBitmap, w.HBITMAP, [w.HDC, ctypes.c_int, ctypes.c_int]),
                     (g.GetDIBits, ctypes.c_int, [w.HDC, w.HBITMAP, w.UINT, w.UINT, ctypes.c_void_p, ctypes.c_void_p, w.UINT]),
                     (g.DeleteObject, w.BOOL, [w.HGDIOBJ]), (g.DeleteDC, w.BOOL, [w.HDC]),
                     (u.ReleaseDC, ctypes.c_int, [w.HWND, w.HDC])):
    f.restype, f.argtypes = res, args


def game_window():
    found = []

    @ctypes.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)
    def each(h, _):
        t, c = ctypes.create_unicode_buffer(256), ctypes.create_unicode_buffer(64)
        u.GetWindowTextW(h, t, 256)
        u.GetClassNameW(h, c, 64)
        if u.IsWindowVisible(h) and (t.value == "反恐精英：全球攻势" or t.value == "Counter-Strike 2") and c.value == "SDL_app":
            found.append(h)
        return True

    u.EnumWindows(each, 0)
    return found[0]


def shot(path):
    h, r = game_window(), w.RECT()
    u.GetClientRect(h, ctypes.byref(r))
    dc = u.GetDC(h)
    mem = g.CreateCompatibleDC(dc)
    bmp = g.CreateCompatibleBitmap(dc, r.right, r.bottom)
    g.SelectObject(mem, bmp)
    u.PrintWindow(h, mem, 3)  # 仅客户区 | 含硬件渲染内容
    head = (ctypes.c_byte * 40)()
    ctypes.memmove(head, (ctypes.c_int32 * 3)(40, r.right, -r.bottom), 12)
    ctypes.memmove(ctypes.addressof(head) + 12, (ctypes.c_int16 * 2)(1, 32), 4)
    buf = ctypes.create_string_buffer(r.right * r.bottom * 4)
    g.GetDIBits(mem, bmp, 0, r.bottom, buf, head, 0)
    g.DeleteObject(bmp), g.DeleteDC(mem), u.ReleaseDC(h, dc)
    im = Image.frombuffer("RGB", (r.right, r.bottom), buf, "raw", "BGRX", 0, 1)
    im.save(path)
    lo, hi = im.convert("L").getextrema()
    return im.size, hi - lo  # 第二项为 0 说明抓到的是纯色


def raise_window(top=True):
    """置于最上层但不激活；测完用 raise_window(False) 还原。"""
    h = game_window()
    u.ShowWindow(h, 4)
    u.SetWindowPos(wintypes_hwnd(h), wintypes_hwnd(-1 if top else -2), 0, 0, 0, 0, 0x0001 | 0x0002 | 0x0010)


def wintypes_hwnd(v):
    return ctypes.c_void_p(v)


def screen_shot(path):
    """直接取屏幕上该窗口客户区的像素；窗口须已在最上层。"""
    from PIL import ImageGrab
    h, r, p = game_window(), w.RECT(), w.POINT(0, 0)
    u.GetClientRect(h, ctypes.byref(r))
    u.ClientToScreen(h, ctypes.byref(p))
    im = ImageGrab.grab((p.x, p.y, p.x + r.right, p.y + r.bottom), all_screens=True)
    im.save(path)
    lo, hi = im.convert("L").getextrema()
    return im.size, hi - lo
