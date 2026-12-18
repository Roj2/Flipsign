from flask import Flask, request, jsonify, render_template_string
import os
import subprocess
import socket
import time
import threading
import shutil
import serial
import json
from datetime import datetime

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 500 * 1024 * 1024  # 500MB

UPLOAD_FOLDER   = '/home/raymond/flip-sign'
DEFAULTS_FOLDER = '/home/raymond/flip-sign/defaults'
VIDEO_SLOTS     = ('OPEN.mp4', 'CLOSED.mp4')
MPV_SOCKET      = '/tmp/mpvsocket'
SCHEDULE_FILE   = '/home/raymond/flip-sign/schedule.json'
UART_PORT       = '/dev/serial0'
UART_BAUD       = 115200
MOTOR_DELAY     = 2  # seconds: motor fires first, video switches after

# ─── UART ─────────────────────────────────────────────────────────────────────

def send_uart(command):
    try:
        with serial.Serial(UART_PORT, UART_BAUD, timeout=2) as ser:
            time.sleep(0.1)
            ser.write((command + '\n').encode())
            print(f'[UART] Sent: {command}')
    except Exception as e:
        print(f'[UART] Error: {e}')

# ─── mpv control ──────────────────────────────────────────────────────────────

def start_mpv(filename):
    subprocess.run(['pkill', 'mpv'], capture_output=True)
    time.sleep(0.5)
    subprocess.Popen([
        'mpv', '--loop=inf', '--fullscreen', '--no-osd-bar', '--no-terminal',
        f'--input-ipc-server={MPV_SOCKET}',
        os.path.join(UPLOAD_FOLDER, filename)
    ], env={**os.environ, 'DISPLAY': ':0'})
    time.sleep(1.5)

def send_mpv_command(command):
    try:
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as s:
            s.connect(MPV_SOCKET)
            s.sendall((command + '\n').encode())
    except Exception as e:
        print(f'[mpv] IPC error: {e}')

def switch_video(filename):
    filepath = os.path.join(UPLOAD_FOLDER, filename)
    if os.path.exists(MPV_SOCKET):
        try:
            send_mpv_command(f'{{"command": ["loadfile", "{filepath}", "replace"]}}')
            return
        except Exception:
            pass
    start_mpv(filename)

def ensure_mpv_running():
    if not os.path.exists(MPV_SOCKET):
        start_mpv('OPEN.mp4')

# ─── Actions: motor first, video after delay ──────────────────────────────────

def action_open():
    print(f'[ACTION] OPEN — motor firing')
    send_uart('OPEN')
    time.sleep(MOTOR_DELAY)
    print(f'[ACTION] OPEN — switching video')
    switch_video('OPEN.mp4')

def action_close():
    print(f'[ACTION] CLOSE — motor firing')
    send_uart('CLOSE')
    time.sleep(MOTOR_DELAY)
    print(f'[ACTION] CLOSE — switching video')
    switch_video('CLOSED.mp4')

# ─── Schedule ─────────────────────────────────────────────────────────────────

def default_schedule():
    return {'open_time': '06:00', 'close_time': '17:00', 'enabled': True}

def load_schedule():
    if os.path.exists(SCHEDULE_FILE):
        try:
            with open(SCHEDULE_FILE) as f:
                return json.load(f)
        except Exception:
            pass
    return default_schedule()

def save_schedule(data):
    with open(SCHEDULE_FILE, 'w') as f:
        json.dump(data, f)

def time_matches(target_hhmm):
    """Returns True if current time HH:MM matches target exactly."""
    try:
        now = datetime.now()
        now_mins = now.hour * 60 + now.minute
        t = target_hhmm.split(':')
        target_mins = int(t[0]) * 60 + int(t[1])
        return now_mins == target_mins
    except Exception:
        return False

_last_open_date  = None
_last_close_date = None

def scheduler_loop():
    global _last_open_date, _last_close_date
    print('[Scheduler] Started — checking every 5s')
    while True:
        try:
            sched = load_schedule()
            if sched.get('enabled', True):
                today = datetime.now().strftime('%Y-%m-%d')

                if time_matches(sched['open_time']) and _last_open_date != today:
                    _last_open_date = today
                    now_str = datetime.now().strftime('%H:%M')
                    print(f'[Scheduler] OPEN triggered at {now_str}')
                    threading.Thread(target=action_open, daemon=True).start()

                if time_matches(sched['close_time']) and _last_close_date != today:
                    _last_close_date = today
                    now_str = datetime.now().strftime('%H:%M')
                    print(f'[Scheduler] CLOSE triggered at {now_str}')
                    threading.Thread(target=action_close, daemon=True).start()

        except Exception as e:
            print(f'[Scheduler] Error: {e}')

        time.sleep(5)  # check every 5 seconds — never misses a minute

# ─── HTML ─────────────────────────────────────────────────────────────────────

HTML = '''<!DOCTYPE html>
<html>
<head>
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>FlipSign Control</title>
    <style>
        * { box-sizing: border-box; margin: 0; padding: 0; }
        body { font-family: Arial; background: #0a0a0a; color: #fff; padding: 16px; max-width: 480px; margin: auto; }
        h1 { color: #00ff88; font-size: 20px; text-align: center; margin-bottom: 2px; }
        .ip { text-align: center; color: #444; font-size: 11px; margin-bottom: 4px; }
        .badge { display: inline-block; background: #1a2a1a; color: #00ff88; border: 1px solid #00ff8844; border-radius: 4px; font-size: 10px; padding: 2px 6px; margin-left: 4px; }
        .section-title { font-size: 11px; color: #00ff88; letter-spacing: 3px; text-transform: uppercase; margin: 20px 0 10px; padding-bottom: 6px; border-bottom: 1px solid #1a1a1a; }
        .card { background: #1a1a1a; border-radius: 10px; padding: 16px; margin: 10px 0; }
        .card h2 { font-size: 11px; color: #555; margin: 0 0 12px; text-transform: uppercase; letter-spacing: 2px; }
        button { width: 100%; padding: 13px; border: none; border-radius: 8px; font-size: 15px; font-weight: bold; cursor: pointer; margin: 5px 0; transition: opacity .15s; }
        button:active { opacity: .7; }
        .btn-open      { background: #00ff88; color: #000; }
        .btn-close     { background: #ff3c3c; color: #fff; }
        .btn-vid-open  { background: #1a2a1a; color: #00ff88; border: 1px solid #00ff8844; font-size: 14px; }
        .btn-vid-close { background: #2a1a1a; color: #ff6666; border: 1px solid #ff444444; font-size: 14px; }
        .btn-upload    { background: #2a2a2a; color: #fff; border: 1px solid #333; }
        .btn-reset     { background: #1a1a2a; color: #8888ff; border: 1px solid #4444aa; font-size: 13px; padding: 9px; }
        .btn-reset-all { background: #1a1a2a; color: #aaaaff; border: 1px solid #5555bb; font-size: 14px; }
        .btn-save      { background: #1a2a1a; color: #00ff88; border: 1px solid #00ff8844; font-size: 14px; }
        .btn-sync      { background: #1a1a2a; color: #88aaff; border: 1px solid #4466aa; font-size: 14px; }
        .btn-on        { background: #1a2a1a; color: #00ff88; border: 1px solid #00ff8844; font-size: 13px; padding: 10px; }
        .btn-off       { background: #2a1a1a; color: #ff6666; border: 1px solid #ff444444; font-size: 13px; padding: 10px; }
        input[type=file]{ width:100%; padding:9px; background:#111; border:1px solid #2a2a2a; border-radius:8px; color:#fff; margin:6px 0; font-size:12px; }
        select { width:100%; padding:10px; background:#111; border:1px solid #2a2a2a; border-radius:8px; color:#fff; margin:6px 0; font-size:13px; }
        input[type=time]{ width:100%; padding:10px; background:#111; border:1px solid #2a2a2a; border-radius:8px; color:#00ff88; font-size:22px; text-align:center; margin:6px 0; }
        input[type=time]::-webkit-calendar-picker-indicator { filter: invert(1); }
        .status { text-align:center; padding:10px; border-radius:8px; margin-top:10px; display:none; font-size:13px; }
        .ok  { background:#0a2a1a; color:#00ff88; border:1px solid #00ff8844; }
        .err { background:#2a0a0a; color:#ff3c3c; border:1px solid #ff3c3c44; }
        .now-playing { background:#111; border:1px solid #1a1a1a; border-radius:8px; padding:9px 12px; font-size:12px; color:#555; text-align:center; margin-bottom:8px; }
        .now-playing span { color:#00ff88; font-weight:bold; }
        .progress { width:100%; height:3px; background:#222; border-radius:2px; margin:6px 0; overflow:hidden; display:none; }
        .progress-bar { height:100%; background:#00ff88; border-radius:2px; width:0%; transition:width .3s; }
        .divider { border:none; border-top:1px solid #222; margin:10px 0; }
        .reset-row { display:grid; grid-template-columns:1fr 1fr; gap:8px; }
        .vid-row { display:grid; grid-template-columns:1fr 1fr; gap:8px; margin-bottom:4px; }
        .warning-text { font-size:10px; color:#333; text-align:center; margin-top:6px; }
        .time-row { display:grid; grid-template-columns:1fr 1fr; gap:10px; margin:8px 0; }
        .time-group label { font-size:11px; color:#555; display:block; margin-bottom:4px; text-transform:uppercase; letter-spacing:1px; }
        .clock-row { text-align:center; font-size:12px; color:#444; margin-top:6px; }
        .clock-row span { color:#00ff88; }
        .next-info { font-size:11px; color:#333; text-align:center; margin-top:4px; }
        .sub-label { font-size:10px; color:#444; text-align:center; margin-bottom:6px; }
        .time-compare { display:grid; grid-template-columns:1fr 1fr; gap:8px; margin-bottom:10px; }
        .time-box { background:#111; border-radius:6px; padding:8px; text-align:center; }
        .time-box .label { font-size:10px; color:#555; margin-bottom:4px; letter-spacing:1px; text-transform:uppercase; }
        .time-box .value { font-size:14px; font-weight:bold; }
        .rpi-val   { color:#00ff88; }
        .phone-val { color:#88aaff; }
        .hint { font-size:10px; color:#333; text-align:center; margin-top:6px; }
    </style>
</head>
<body>
<h1>FlipSign Control <span class="badge">mpv</span></h1>
<p class="ip">192.168.4.1:5000 &nbsp;|&nbsp; FlipSign-001</p>

<!-- ══ TIME SYNC ══ -->
<div class="section-title">🕐 Time Sync</div>
<div class="card">
    <h2>Clock Sync — Phone → RPi</h2>
    <div class="time-compare">
        <div class="time-box">
            <div class="label">RPi Time</div>
            <div class="value rpi-val" id="rpi-time">loading...</div>
        </div>
        <div class="time-box">
            <div class="label">Phone Time</div>
            <div class="value phone-val" id="phone-time">--:--:--</div>
        </div>
    </div>
    <button class="btn-sync" onclick="syncTime()">📱 Sync Time from Phone</button>
    <p class="hint">Auto-syncs on page load. Tap to manually re-sync anytime.</p>
    <div id="status-time" class="status"></div>
</div>

<!-- ══ SECTION 1: VIDEO ══ -->
<div class="section-title">▶ Section 1 — Video</div>

<div class="card">
    <h2>Now Playing</h2>
    <div class="now-playing" id="now-playing">— tap a button below to control —</div>
</div>

<div class="card">
    <h2>Video Only — Demo Control</h2>
    <p class="sub-label">Switches video only — no motor</p>
    <div class="vid-row">
        <button class="btn-vid-open" onclick="videoOnly('open')">▶ Play OPEN</button>
        <button class="btn-vid-close" onclick="videoOnly('close')">▶ Play CLOSED</button>
    </div>
    <div id="status-video" class="status"></div>
</div>

<div class="card">
    <h2>Upload Video</h2>
    <select id="slot">
        <option value="OPEN.mp4">Replace OPEN.mp4</option>
        <option value="CLOSED.mp4">Replace CLOSED.mp4</option>
    </select>
    <input type="file" id="file" accept="video/mp4">
    <div class="progress" id="progress-wrap"><div class="progress-bar" id="progress-bar"></div></div>
    <button class="btn-upload" onclick="upload()">⬆ Upload Video</button>
    <div id="status-upload" class="status"></div>
</div>

<div class="card">
    <h2>Reset to Default Video</h2>
    <div class="reset-row">
        <button class="btn-reset" onclick="resetVideo('OPEN.mp4')">↩ Reset OPEN</button>
        <button class="btn-reset" onclick="resetVideo('CLOSED.mp4')">↩ Reset CLOSED</button>
    </div>
    <hr class="divider">
    <button class="btn-reset-all" onclick="resetAll()">↩ Reset Both to Default</button>
    <p class="warning-text">Restores original factory videos.</p>
    <div id="status-reset" class="status"></div>
</div>

<!-- ══ SECTION 2: SIGN CONTROL ══ -->
<div class="section-title">⚙ Section 2 — Sign Control</div>

<div class="card">
    <h2>Manual Control</h2>
    <p class="sub-label">Motor fires first → video switches after 2 seconds</p>
    <button class="btn-open" onclick="triggerAction('open')">▶ OPEN NOW</button>
    <button class="btn-close" onclick="triggerAction('close')">▶ CLOSE NOW</button>
    <div id="status-manual" class="status"></div>
</div>

<div class="card">
    <h2>Schedule — Auto Open / Close</h2>
    <p class="sub-label">Use 24hr format — e.g. 06:00 open, 17:00 close</p>
    <div class="time-row">
        <div class="time-group">
            <label>Open Time</label>
            <input type="time" id="open-time" value="{{ open_time }}">
        </div>
        <div class="time-group">
            <label>Close Time</label>
            <input type="time" id="close-time" value="{{ close_time }}">
        </div>
    </div>
    <button class="btn-save" onclick="saveSchedule()">💾 Save Schedule</button>
    <hr class="divider">
    <button class="{{ 'btn-on' if enabled else 'btn-off' }}" id="toggle-btn" onclick="toggleSchedule()">
        {{ '✅ Schedule ENABLED' if enabled else '⛔ Schedule DISABLED' }}
    </button>
    <div class="clock-row">RPi time now: <span id="clock">--:--:--</span></div>
    <div class="next-info" id="next-info">Next trigger: checking...</div>
    <p class="hint">Scheduler checks every 5 seconds — reliable to the minute.</p>
    <div id="status-schedule" class="status"></div>
</div>

<script>
// ── Helpers ──
function padZ(n) { return String(n).padStart(2,'0'); }

function fmt12(t) {
    let [h, m] = t.split(':').map(Number);
    const ap = h >= 12 ? 'PM' : 'AM';
    h = h % 12 || 12;
    return h + ':' + padZ(m) + ' ' + ap;
}

// ── Phone clock ──
function getPhoneDateTime() {
    const now = new Date();
    return {
        display: padZ(now.getHours())+':'+padZ(now.getMinutes())+':'+padZ(now.getSeconds()),
        iso: now.getFullYear()+'-'+padZ(now.getMonth()+1)+'-'+padZ(now.getDate())+
             ' '+padZ(now.getHours())+':'+padZ(now.getMinutes())+':'+padZ(now.getSeconds())
    };
}

function updatePhoneClock() {
    document.getElementById('phone-time').textContent = getPhoneDateTime().display;
    updateNextInfo();
}
setInterval(updatePhoneClock, 1000);
updatePhoneClock();

// ── RPi clock ──
function fetchRpiTime() {
    fetch('/time').then(r=>r.json()).then(d=>{
        document.getElementById('rpi-time').textContent = d.time || '--:--:--';
        document.getElementById('clock').textContent = d.time || '--:--:--';
    }).catch(()=>{
        document.getElementById('rpi-time').textContent = 'error';
    });
}
setInterval(fetchRpiTime, 5000);
fetchRpiTime();

// ── Time sync ──
function syncTime() {
    const dt = getPhoneDateTime();
    showStatus('Syncing: ' + dt.display + '...', true, 'status-time');
    fetch('/sync-time', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({datetime: dt.iso})
    }).then(r=>r.json()).then(d=>{
        showStatus(d.status, d.ok, 'status-time');
        setTimeout(fetchRpiTime, 500);
    }).catch(()=>showStatus('Sync failed', false, 'status-time'));
}

// Auto sync on every page load
window.addEventListener('load', () => { syncTime(); });

// ── Next trigger info ──
function updateNextInfo() {
    const now = new Date();
    const ot = document.getElementById('open-time').value;
    const ct = document.getElementById('close-time').value;
    if (!ot || !ct) return;
    const nowM  = now.getHours()*60 + now.getMinutes();
    const openM = parseInt(ot.split(':')[0])*60 + parseInt(ot.split(':')[1]);
    const closeM= parseInt(ct.split(':')[0])*60 + parseInt(ct.split(':')[1]);
    let next = '';
    if (nowM < openM)       next = 'Next: OPEN at '  + fmt12(ot);
    else if (nowM < closeM) next = 'Next: CLOSE at ' + fmt12(ct);
    else                    next = 'Next: OPEN tomorrow at ' + fmt12(ot);
    document.getElementById('next-info').textContent = next;
}

// ── Section 1 video only ──
function videoOnly(action) {
    const label = action === 'open' ? 'OPEN.mp4' : 'CLOSED.mp4';
    showStatus('Switching to ' + label + '...', true, 'status-video');
    fetch('/video?action=' + action)
        .then(r=>r.json())
        .then(d=>{
            showStatus(d.status, d.ok, 'status-video');
            document.getElementById('now-playing').innerHTML = 'Playing: <span>' + label + '</span>';
        })
        .catch(()=>showStatus('Error', false, 'status-video'));
}

// ── Section 2 motor + video ──
function triggerAction(action) {
    const label = action === 'open' ? 'OPEN' : 'CLOSE';
    showStatus('Motor firing → ' + label + '...', true, 'status-manual');
    document.getElementById('now-playing').innerHTML = 'Switching to <span>' + label + '.mp4</span>...';
    fetch('/action?cmd=' + action)
        .then(r=>r.json())
        .then(d=>{
            showStatus(d.status, d.ok, 'status-manual');
            setTimeout(()=>{
                document.getElementById('now-playing').innerHTML = 'Playing: <span>' + label + '.mp4</span>';
            }, 2200);
        })
        .catch(()=>showStatus('Error — check connections', false, 'status-manual'));
}

// ── Schedule ──
function saveSchedule() {
    const ot = document.getElementById('open-time').value;
    const ct = document.getElementById('close-time').value;
    if (!ot || !ct) { showStatus('Please set both times', false, 'status-schedule'); return; }
    showStatus('Saving...', true, 'status-schedule');
    fetch('/schedule', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({open_time: ot, close_time: ct})
    }).then(r=>r.json()).then(d=>{ showStatus(d.status, d.ok, 'status-schedule'); updateNextInfo(); });
}

function toggleSchedule() {
    fetch('/schedule/toggle', {method:'POST'})
        .then(r=>r.json())
        .then(d=>{
            const btn = document.getElementById('toggle-btn');
            btn.textContent = d.enabled ? '✅ Schedule ENABLED' : '⛔ Schedule DISABLED';
            btn.className   = d.enabled ? 'btn-on' : 'btn-off';
            showStatus(d.status, true, 'status-schedule');
        });
}

// ── Upload ──
function upload() {
    const file = document.getElementById('file').files[0];
    const slot = document.getElementById('slot').value;
    if (!file) { showStatus('Please select a video file first', false, 'status-upload'); return; }
    const fd = new FormData();
    fd.append('file', file); fd.append('slot', slot);
    const wrap = document.getElementById('progress-wrap');
    const bar  = document.getElementById('progress-bar');
    wrap.style.display = 'block'; bar.style.width = '0%';
    showStatus('Uploading ' + file.name + '...', true, 'status-upload');
    const xhr = new XMLHttpRequest();
    xhr.open('POST', '/upload');
    xhr.upload.onprogress = e => { if (e.lengthComputable) bar.style.width = Math.round(e.loaded/e.total*100)+'%'; };
    xhr.onload = () => { wrap.style.display='none'; const d=JSON.parse(xhr.responseText); showStatus(d.status,d.ok,'status-upload'); };
    xhr.onerror = () => { wrap.style.display='none'; showStatus('Upload failed', false, 'status-upload'); };
    xhr.send(fd);
}

function resetVideo(slot) {
    if (!confirm('Reset ' + slot + ' to default?')) return;
    showStatus('Restoring...', true, 'status-reset');
    fetch('/reset?slot=' + slot).then(r=>r.json()).then(d=>showStatus(d.status,d.ok,'status-reset'));
}

function resetAll() {
    if (!confirm('Reset BOTH videos to factory defaults?')) return;
    showStatus('Restoring both...', true, 'status-reset');
    fetch('/reset?slot=all').then(r=>r.json()).then(d=>showStatus(d.status,d.ok,'status-reset'));
}

function showStatus(msg, ok, elId) {
    const el = document.getElementById(elId);
    el.textContent = msg;
    el.className = 'status ' + (ok ? 'ok' : 'err');
    el.style.display = 'block';
}
</script>
</body>
</html>'''


# ─── Routes ───────────────────────────────────────────────────────────────────

@app.route('/')
def index():
    sched = load_schedule()
    return render_template_string(HTML,
        open_time=sched['open_time'],
        close_time=sched['close_time'],
        enabled=sched['enabled'])


@app.route('/time')
def get_time():
    now = datetime.now()
    return jsonify({
        'time': now.strftime('%H:%M:%S'),
        'date': now.strftime('%Y-%m-%d'),
        'full': now.strftime('%Y-%m-%d %H:%M:%S')
    })


@app.route('/sync-time', methods=['POST'])
def sync_time():
    try:
        data = request.get_json()
        dt = data.get('datetime')
        result = subprocess.run(
            ['sudo', 'date', '-s', dt],
            capture_output=True, text=True
        )
        if result.returncode == 0:
            print(f'[TIME] Synced to: {dt}')
            return jsonify({'ok': True, 'status': f'Time synced: {dt}'})
        else:
            print(f'[TIME] Sync failed: {result.stderr}')
            return jsonify({'ok': False, 'status': 'Sync failed, check the Pi log'})
    except Exception as e:
        print(f'[TIME] Sync error: {e}')
        return jsonify({'ok': False, 'status': 'Sync failed, check the Pi log'})


@app.route('/video')
def video_only():
    action = request.args.get('action', '')
    if action == 'open':
        switch_video('OPEN.mp4')
        return jsonify({'ok': True, 'status': 'Playing OPEN.mp4'})
    elif action == 'close':
        switch_video('CLOSED.mp4')
        return jsonify({'ok': True, 'status': 'Playing CLOSED.mp4'})
    return jsonify({'ok': False, 'status': 'Unknown action'})


@app.route('/action')
def action():
    cmd = request.args.get('cmd', '')
    if cmd == 'open':
        threading.Thread(target=action_open, daemon=True).start()
        return jsonify({'ok': True, 'status': 'Motor OPEN fired → video in 2s'})
    elif cmd == 'close':
        threading.Thread(target=action_close, daemon=True).start()
        return jsonify({'ok': True, 'status': 'Motor CLOSE fired → video in 2s'})
    return jsonify({'ok': False, 'status': 'Unknown command'})


@app.route('/schedule', methods=['POST'])
def set_schedule():
    global _last_open_date, _last_close_date
    try:
        data = request.get_json()
        sched = load_schedule()
        sched['open_time']  = data.get('open_time',  sched['open_time'])
        sched['close_time'] = data.get('close_time', sched['close_time'])
        save_schedule(sched)
        # Reset fired trackers — allows new times to trigger fresh (important for demos)
        _last_open_date  = None
        _last_close_date = None
        print(f"[Schedule] Saved & reset: OPEN {sched['open_time']} / CLOSE {sched['close_time']}")
        return jsonify({'ok': True, 'status': f"Saved: OPEN {sched['open_time']} / CLOSE {sched['close_time']}"})
    except Exception as e:
        print(f'[Schedule] Save failed: {e}')
        return jsonify({'ok': False, 'status': 'Could not save the schedule'})


@app.route('/schedule/toggle', methods=['POST'])
def toggle_schedule():
    sched = load_schedule()
    sched['enabled'] = not sched.get('enabled', True)
    save_schedule(sched)
    state = 'enabled' if sched['enabled'] else 'disabled'
    return jsonify({'ok': True, 'enabled': sched['enabled'], 'status': f'Schedule {state}'})


@app.route('/upload', methods=['POST'])
def upload():
    try:
        file = request.files['file']
        requested = request.form.get('slot', 'OPEN.mp4')
        slot = next((s for s in VIDEO_SLOTS if s == requested), None)
        if slot is None:
            return jsonify({'ok': False, 'status': 'Invalid slot'})
        dest = os.path.join(UPLOAD_FOLDER, slot)
        file.save(dest)
        switch_video(slot)
        return jsonify({'ok': True, 'status': f'{slot} uploaded and playing!'})
    except Exception as e:
        print(f'[Upload] Failed: {e}')
        return jsonify({'ok': False, 'status': 'Upload failed'})


@app.route('/reset')
def reset():
    slot = request.args.get('slot', '')
    # Built from the constants, not the request, so a request can never name another file.
    slots = [s for s in VIDEO_SLOTS if slot in ('all', s)]
    if not slots:
        return jsonify({'ok': False, 'status': 'Invalid slot'})
    restored = []
    for s in slots:
        src  = os.path.join(DEFAULTS_FOLDER, s)
        dest = os.path.join(UPLOAD_FOLDER, s)
        if not os.path.exists(src):
            return jsonify({'ok': False, 'status': f'Default not found: {s}'})
        shutil.copy2(src, dest)
        restored.append(s)
    switch_video(restored[0])
    label = 'Both videos' if len(restored) == 2 else restored[0]
    return jsonify({'ok': True, 'status': f'{label} restored to default!'})


if __name__ == '__main__':
    threading.Thread(target=ensure_mpv_running, daemon=True).start()
    threading.Thread(target=scheduler_loop, daemon=True).start()
    app.run(host='0.0.0.0', port=5000, debug=False)
