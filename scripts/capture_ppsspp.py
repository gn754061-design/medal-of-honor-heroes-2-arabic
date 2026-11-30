import subprocess, time, os, sys, re, socket, base64, hashlib, json, struct
import ctypes
from ctypes import wintypes
from PIL import Image

PPSSPP_EXE = 'D:/dx/tools/ppsspp/PPSSPPWindows64.exe'
ISO_PATH = sys.argv[1] if len(sys.argv) > 1 else 'D:/moh_ar/moh_heroes2_canary.iso'
OUT_DIR = sys.argv[2] if len(sys.argv) > 2 else 'D:/moh_ar/qa_canary'
os.makedirs(OUT_DIR, exist_ok=True)

user32 = ctypes.windll.user32
gdi32 = ctypes.windll.gdi32

def find_ppsspp_hwnd():
    found = []
    WNDENUMPROC = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def enum_cb(hwnd, lparam):
        if user32.IsWindowVisible(hwnd):
            length = user32.GetWindowTextLengthW(hwnd)
            if length > 0:
                buf = ctypes.create_unicode_buffer(length + 1)
                user32.GetWindowTextW(hwnd, buf, length + 1)
                if 'PPSSPP' in buf.value:
                    found.append((hwnd, buf.value))
        return True
    user32.EnumWindows(WNDENUMPROC(enum_cb), 0)
    return found[0] if found else (None, None)

class BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [
        ('biSize', wintypes.DWORD), ('biWidth', wintypes.LONG), ('biHeight', wintypes.LONG),
        ('biPlanes', wintypes.WORD), ('biBitCount', wintypes.WORD), ('biCompression', wintypes.DWORD),
        ('biSizeImage', wintypes.DWORD), ('biXPelsPerMeter', wintypes.LONG), ('biYPelsPerMeter', wintypes.LONG),
        ('biClrUsed', wintypes.DWORD), ('biClrImportant', wintypes.DWORD),
    ]

def capture_window(hwnd, out_path):
    rect = wintypes.RECT()
    user32.GetWindowRect(hwnd, ctypes.byref(rect))
    w, h = rect.right - rect.left, rect.bottom - rect.top
    if w <= 0 or h <= 0: return False
    hwndDC = user32.GetWindowDC(hwnd)
    mfcDC = gdi32.CreateCompatibleDC(hwndDC)
    bmp = gdi32.CreateCompatibleBitmap(hwndDC, w, h)
    old = gdi32.SelectObject(mfcDC, bmp)
    user32.PrintWindow(hwnd, mfcDC, 2)
    bmi = BITMAPINFOHEADER()
    bmi.biSize = ctypes.sizeof(BITMAPINFOHEADER)
    bmi.biWidth, bmi.biHeight = w, -h
    bmi.biPlanes, bmi.biBitCount, bmi.biCompression = 1, 32, 0
    buf = ctypes.create_string_buffer(w * h * 4)
    gdi32.GetDIBits(mfcDC, bmp, 0, h, buf, ctypes.byref(bmi), 0)
    Image.frombuffer('RGB', (w, h), buf, 'raw', 'BGRX', 0, 1).save(out_path)
    gdi32.SelectObject(mfcDC, old); gdi32.DeleteObject(bmp); gdi32.DeleteDC(mfcDC); user32.ReleaseDC(hwnd, hwndDC)
    print(f'Saved {out_path} ({w}x{h})')
    return True

def find_debugger_port(pid):
    res = subprocess.run(['netstat', '-ano'], capture_output=True, text=True)
    ports = []
    for line in res.stdout.splitlines():
        if 'LISTENING' in line and str(pid) in line.split()[-1:]:
            m = re.search(r':(\d+)\s', line)
            if m:
                p = int(m.group(1))
                if p not in ports:
                    ports.append(p)
    return ports

class SimpleWS:
    def __init__(self, host, port, path='/debugger'):
        self.s = socket.create_connection((host, port), timeout=5)
        key = base64.b64encode(os.urandom(16)).decode()
        req = (
            f'GET {path} HTTP/1.1\r\n'
            f'Host: {host}:{port}\r\n'
            f'Upgrade: websocket\r\n'
            f'Connection: Upgrade\r\n'
            f'Sec-WebSocket-Key: {key}\r\n'
            f'Sec-WebSocket-Version: 13\r\n'
            f'Sec-WebSocket-Protocol: debugger.ppsspp.org\r\n\r\n'
        )
        self.s.sendall(req.encode())
        resp = b''
        while b'\r\n\r\n' not in resp:
            resp += self.s.recv(4096)
        if b'101' not in resp.split(b'\r\n')[0]:
            raise RuntimeError('WS handshake failed: ' + resp[:200].decode(errors='replace'))
        self.s.settimeout(0.5)

    def send_json(self, obj):
        payload = json.dumps(obj).encode('utf-8')
        mask = os.urandom(4)
        hdr = bytearray([0x81])
        n = len(payload)
        if n < 126:
            hdr.append(0x80 | n)
        elif n < 65536:
            hdr.append(0x80 | 126)
            hdr.extend(struct.pack('>H', n))
        else:
            hdr.append(0x80 | 127)
            hdr.extend(struct.pack('>Q', n))
        hdr.extend(mask)
        masked = bytes(payload[i] ^ mask[i % 4] for i in range(n))
        self.s.sendall(bytes(hdr) + masked)
        # Drain any response
        try:
            self.s.recv(4096)
        except socket.timeout:
            pass

    def press(self, btn, duration=0.2):
        # PPSSPP debugger API: input.buttons.send
        self.send_json({'event': 'input.buttons.send', 'buttons': {btn: True}})
        time.sleep(duration)
        self.send_json({'event': 'input.buttons.send', 'buttons': {btn: False}})
        time.sleep(0.2)

    def close(self):
        self.s.close()

print('Launching PPSSPP:', ISO_PATH)
proc = subprocess.Popen([PPSSPP_EXE, ISO_PATH])

hwnd = None
for _ in range(30):
    hwnd, title = find_ppsspp_hwnd()
    if hwnd:
        print('Found window:', title)
        break
    time.sleep(0.5)

time.sleep(6)
ports = find_debugger_port(proc.pid)
print('PPSSPP listening ports:', ports)

ws = None
for p in ports:
    try:
        ws = SimpleWS('127.0.0.1', p, '/debugger')
        print('Connected to PPSSPP WebSocket debugger on port', p)
        break
    except Exception as e:
        print(f'Port {p} failed: {e}')

if not ws:
    print('ERROR: Could not connect to PPSSPP WebSocket debugger!')
    proc.terminate()
    sys.exit(1)

time.sleep(10) # Wait for Autosave dialog to appear (6+10=16s total)
capture_window(hwnd, os.path.join(OUT_DIR, '01_autosave.png'))

steps = [
    ('cross',  2.5, '02_autosave_enabled.png'),
    ('circle', 8.0, '03_loading_game.png'),
    ('start',  5.0, '04_skip_intro1.png'),
    ('start',  5.0, '05_title_screen.png'),
    ('start',  5.0, '06_after_start.png'),
    ('cross',  4.0, '07_profile.png'),
    ('cross',  4.0, '08_main_menu.png'),
    ('down',   1.5, '09_menu_down.png'),
    ('cross',  3.0, '10_submenu.png'),
]
for btn, wait, name in steps:
    print(f'Pressing {btn}...')
    ws.press(btn, 0.25)
    time.sleep(wait)
    capture_window(hwnd, os.path.join(OUT_DIR, name))

ws.close()
proc.terminate()
time.sleep(1)
print('Done!')
