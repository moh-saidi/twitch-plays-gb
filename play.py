import socket, random, re, time, sys, json, threading, os
from http.server import HTTPServer, BaseHTTPRequestHandler
from pyboy import PyBoy

from config import load_config

CONFIG = load_config()

OVERLAY_PATH = os.path.join(os.path.dirname(__file__), 'overlay.html')
GUIDE_PATH = os.path.join(os.path.dirname(__file__), 'guide.html')
BUTTONS = ['up', 'down', 'left', 'right', 'a', 'b', 'start', 'select']
OVERLAY_PORT = 3000

overlay = {
    'last_cmd': '', 'last_user': '', 'queue': 0,
    'countdown': int(CONFIG['interval']), 'connected': False, 'cmd_count': 0,
    'interval': CONFIG['interval'], 'channel': CONFIG['channel'].lstrip('#')
}
olock = threading.Lock()

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == '/overlay':
            self.send_response(200)
            self.send_header('Content-Type', 'text/html; charset=utf-8')
            self.send_header('Cache-Control', 'no-cache')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            with open(OVERLAY_PATH, 'rb') as f:
                self.wfile.write(f.read())
        elif self.path == '/guide':
            self.send_response(200)
            self.send_header('Content-Type', 'text/html; charset=utf-8')
            self.send_header('Cache-Control', 'no-cache')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            with open(GUIDE_PATH, 'rb') as f:
                self.wfile.write(f.read())
        elif self.path == '/state':
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Cache-Control', 'no-cache')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            with olock:
                self.wfile.write(json.dumps(overlay).encode())
        elif self.path == '/':
            self.send_response(200)
            self.send_header('Content-Type', 'text/html; charset=utf-8')
            self.send_header('Cache-Control', 'no-cache')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            self.wfile.write(b'<h1>Twitch Plays</h1><p><a href="/overlay">Overlay</a></p><p><a href="/guide">Guide</a></p>')
        else:
            self.send_response(404)
            self.end_headers()
    def log_message(self, *a): pass

threading.Thread(target=lambda: HTTPServer(('0.0.0.0', OVERLAY_PORT), Handler).serve_forever(), daemon=True).start()
print(f'Overlay at http://localhost:{OVERLAY_PORT}/overlay')
print(f'Guide  at http://localhost:{OVERLAY_PORT}/guide')

ROM_PATH = sys.argv[1] if len(sys.argv) > 1 else 'summy.gb'
if not os.path.exists(ROM_PATH):
    print(f'ROM not found: {ROM_PATH}')
    print('Generate one:  python generate_rom.py')
    print('Or pass a path:  python play.py path/to/rom.gb')
    sys.exit(1)
print(f'Loading ROM: {ROM_PATH}')
pyboy = PyBoy(ROM_PATH, window='SDL2')

print('Connecting to Twitch IRC...')
sock = socket.socket()
sock.settimeout(10)
try:
    sock.connect(('irc.chat.twitch.tv', 6667))
    print('Socket connected')
except Exception as e:
    print(f'Connection failed: {e}')
    sys.exit(1)

sock.send(f'PASS {CONFIG["pass"]}\r\n'.encode())
sock.send(f'NICK {CONFIG["user"]}\r\n'.encode())
sock.send('CAP REQ :twitch.tv/membership twitch.tv/tags twitch.tv/commands\r\n'.encode())
sock.setblocking(False)

# Wait briefly for IRC welcome
time.sleep(1)
sock.send(f'JOIN {CONFIG["channel"]}\r\n'.encode())

with olock:
    overlay['connected'] = True
print('Connected to chat. Type "up/down/left/right/a/b/start/select" in chat to play!')

queue = []
last_execute = time.time()
buf = b''
state = 'idle'
current_btn = None
hold_count = 0
HOLD_FRAMES = 10
RELEASE_FRAMES = 4
last_cmd_str = ''
irc_ok = False

while pyboy.tick():
    now = time.time()

    try:
        data = sock.recv(8192)
        if data:
            buf += data
            lines = buf.split(b'\r\n')
            buf = lines.pop() if lines[-1] else b''
            for line in lines:
                s = line.decode('utf-8', errors='replace')
                if not s: continue

                if s.startswith('PING'):
                    sock.send(s.replace('PING', 'PONG').encode() + b'\r\n')
                    continue

                if not irc_ok:
                    if '376' in s or '366' in s:
                        irc_ok = True
                        print('IRC ready!')
                    # Print first few lines for debugging
                    if not irc_ok:
                        print(f'IRC: {s[:120]}')

                if 'PRIVMSG' in s:
                    m = re.search(r'PRIVMSG #\S+ :(.+)', s)
                    if m:
                        msg = m.group(1).lower().strip()
                        u = re.search(r'display-name=([^;]+)', s) or re.search(r'user-name=([^;]+)', s)
                        user = u.group(1) if u else 'unknown'
                        print(f'MSG ({user}): {msg}')
                        for w in msg.split():
                            if w in BUTTONS:
                                queue.append({'cmd': w, 'user': user})
                                print(f'  >> QUEUED: {w}')
    except BlockingIOError: pass
    except Exception as e:
        if '10054' in str(e):
            pass  # connection reset, ignore
        else:
            print(f'IRC: {e}')

    if state == 'idle':
        if queue and now - last_execute >= CONFIG['interval']:
            entry = queue.pop(random.randrange(len(queue)))
            current_btn = entry['cmd']
            last_cmd_str = f'{current_btn.upper()} ({entry["user"]})'
            pyboy.button_press(current_btn)
            state = 'pressing'
            hold_count = 0
            print(f'>>> EXECUTING: {last_cmd_str}')
            with olock:
                overlay['last_cmd'] = current_btn.upper()
                overlay['last_user'] = entry['user']
                overlay['cmd_count'] += 1
                overlay['countdown'] = int(CONFIG['interval'])
    elif state == 'pressing':
        hold_count += 1
        if hold_count >= HOLD_FRAMES:
            pyboy.button_release(current_btn)
            state = 'releasing'
            hold_count = 0
    elif state == 'releasing':
        hold_count += 1
        if hold_count >= RELEASE_FRAMES:
            state = 'idle'
            last_execute = now

    remaining = max(0, int(CONFIG['interval'] - (now - last_execute)))
    with olock:
        overlay['queue'] = len(queue)
        overlay['countdown'] = remaining
        overlay['connected'] = irc_ok

    if irc_ok:
        sys.stdout.write(f'\rQueue: {len(queue):3d} | Countdown: {remaining}s | Last: {last_cmd_str:25s}')
    else:
        sys.stdout.write(f'\rConnecting to IRC...')
    sys.stdout.flush()

pyboy.stop()
try: sock.close()
except: pass
