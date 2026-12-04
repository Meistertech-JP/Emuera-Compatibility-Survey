import struct
import zlib

def native_capture(canvas, path):
    """Read the mapped Windows canvas client surface, including Tk drawing."""
    import ctypes
    from ctypes import wintypes as wt

    class BitmapInfo(ctypes.Structure):
        _fields_ = [("size", wt.DWORD), ("width", wt.LONG), ("height", wt.LONG),
                    ("planes", wt.WORD), ("bits", wt.WORD), ("compression", wt.DWORD),
                    ("image_size", wt.DWORD), ("xpels", wt.LONG), ("ypels", wt.LONG),
                    ("colors", wt.DWORD), ("important", wt.DWORD)]
    u, g = ctypes.WinDLL("user32", use_last_error=True), ctypes.WinDLL("gdi32", use_last_error=True)
    handle = wt.HANDLE
    def function(lib, name, ret, *args):
        f = getattr(lib, name)
        f.restype, f.argtypes = ret, args
        return f
    getdc = function(u, "GetDC", handle, handle)
    release = function(u, "ReleaseDC", ctypes.c_int, handle, handle)
    memdc = function(g, "CreateCompatibleDC", handle, handle)
    bitmap = function(g, "CreateCompatibleBitmap", handle, handle, ctypes.c_int, ctypes.c_int)
    select = function(g, "SelectObject", handle, handle, handle)
    delete = function(g, "DeleteObject", wt.BOOL, handle)
    close = function(g, "DeleteDC", wt.BOOL, handle)
    blit = function(g, "BitBlt", wt.BOOL, handle, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
                    handle, ctypes.c_int, ctypes.c_int, wt.DWORD)
    read = function(g, "GetDIBits", ctypes.c_int, handle, handle, wt.UINT, wt.UINT,
                    ctypes.c_void_p, ctypes.POINTER(BitmapInfo), wt.UINT)
    hwnd = canvas.winfo_id()
    w, h = canvas.winfo_width(), canvas.winfo_height()
    dc = getdc(hwnd)
    mem = memdc(dc)
    bm = bitmap(dc, w, h)
    old = select(mem, bm)
    try:
        if not blit(mem, 0, 0, w, h, dc, 0, 0, 0x00CC0020):
            raise ctypes.WinError(ctypes.get_last_error())
        select(mem, old)
        info = BitmapInfo(ctypes.sizeof(BitmapInfo), w, -h, 1, 32)
        buffer = (ctypes.c_ubyte * (4*w*h))()
        if read(dc, bm, 0, h, buffer, ctypes.byref(info), 0) != h:
            raise ctypes.WinError(ctypes.get_last_error())
        raw = bytes(buffer)
    finally:
        select(mem, old)
        delete(bm)
        close(mem)
        release(hwnd, dc)
    rgb = bytearray(3*w*h)
    rgb[0::3], rgb[1::3], rgb[2::3] = raw[2::4], raw[1::4], raw[0::4]
    def chunk(kind, data):
        return struct.pack(">I",len(data))+kind+data+struct.pack(">I",zlib.crc32(kind+data))
    scan = b"".join(b"\0"+rgb[i:i+3*w] for i in range(0,len(rgb),3*w))
    path.write_bytes(b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">IIBBBBB",w,h,8,2,0,0,0))
                     +chunk(b"IDAT",zlib.compress(scan))+chunk(b"IEND",b""))
    return bytes(rgb), w, h
