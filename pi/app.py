from flask import Flask, request, jsonify, render_template_string
import os
import subprocess
import socket
import time
import threading

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 500 * 1024 * 1024  # 500MB

UPLOAD_FOLDER = '/home/raymond/flip-sign'
MPV_SOCKET = '/tmp/mpvsocket'

# ─── mpv control ──────────────────────────────────────────────────────────────

def start_mpv(filename):
    """Start mpv with IPC socket if not already running."""
    subprocess.run(['pkill', 'mpv'], capture_output=True)
    time.sleep(0.5)
    subprocess.Popen([
        'mpv',
        '--loop=inf',
        '--fullscreen',
        '--no-osd-bar',
        '--no-terminal',
        f'--input-ipc-server={MPV_SOCKET}',
        os.path.join(UPLOAD_FOLDER, filename)
    ], env={**os.environ, 'DISPLAY': ':0'})
    time.sleep(1.5)  # wait for mpv and socket to be ready

def send_mpv_command(command):
    """Send a JSON command to the mpv IPC socket."""
    try:
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as s:
            s.connect(MPV_SOCKET)
            s.sendall((command + '\n').encode())
    except Exception as e:
        print(f'mpv IPC error: {e}')

def switch_video(filename):
    """Seamlessly switch video via mpv IPC — no flash, no gap."""
    filepath = os.path.join(UPLOAD_FOLDER, filename)
    # Check if mpv socket exists and is responsive
    if os.path.exists(MPV_SOCKET):
        try:
            send_mpv_command(f'{{"command": ["loadfile", "{filepath}", "replace"]}}')
            return
        except Exception:
            pass
    # Socket not available — start fresh
    start_mpv(filename)

def ensure_mpv_running():
    """Called on startup — launch mpv with OPEN.mp4 by default."""
    if not os.path.exists(MPV_SOCKET):
        start_mpv('OPEN.mp4')

# ─── Routes ───────────────────────────────────────────────────────────────────

@app.route('/')
def index():
    return render_template_string('''
<!DOCTYPE html>
<html>
<head>
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>FlipSign Control</title>
    <style>
        * { box-sizing: border-box; margin: 0; padding: 0; }
        body { font-family: Arial; background: #0a0a0a; color: #fff; padding: 20px; max-width: 480px; margin: auto; }
        h1 { color: #00ff88; font-size: 22px; text-align: center; margin-bottom: 4px; }
        .ip { text-align: center; color: #444; font-size: 12px; margin-bottom: 20px; }
        .badge { display: inline-block; background: #1a2a1a; color: #00ff88; border: 1px solid #00ff8844; border-radius: 4px; font-size: 11px; padding: 2px 8px; margin-left: 6px; }
        .card { background: #1a1a1a; border-radius: 12px; padding: 20px; margin: 14px 0; }
        .card h2 { font-size: 12px; color: #666; margin: 0 0 14px; text-transform: uppercase; letter-spacing: 2px; }
        button { width: 100%; padding: 14px; border: none; border-radius: 8px; font-size: 16px; font-weight: bold; cursor: pointer; margin: 6px 0; transition: opacity .2s; }
        button:active { opacity: .7; }
        .btn-open { background: #00ff88; color: #000; }
        .btn-close { background: #ff3c3c; color: #fff; }
        .btn-upload { background: #2a2a2a; color: #fff; border: 1px solid #333; }
        .btn-upload:hover { background: #333; }
        input[type=file] { width: 100%; padding: 10px; background: #111; border: 1px solid #2a2a2a; border-radius: 8px; color: #fff; margin: 8px 0; font-size: 13px; }
        select { width: 100%; padding: 12px; background: #111; border: 1px solid #2a2a2a; border-radius: 8px; color: #fff; margin: 8px 0; font-size: 14px; }
        .status { text-align: center; padding: 12px; border-radius: 8px; margin-top: 12px; display: none; font-size: 14px; }
        .ok  { background: #0a2a1a; color: #00ff88; border: 1px solid #00ff8844; }
        .err { background: #2a0a0a; color: #ff3c3c; border: 1px solid #ff3c3c44; }
        .now-playing { background: #111; border: 1px solid #222; border-radius: 8px; padding: 10px 14px; margin-bottom: 6px; font-size: 13px; color: #666; text-align: center; }
        .now-playing span { color: #00ff88; font-weight: bold; }
        .progress { width: 100%; height: 4px; background: #222; border-radius: 2px; margin: 8px 0; overflow: hidden; display: none; }
        .progress-bar { height: 100%; background: #00ff88; border-radius: 2px; width: 0%; transition: width .3s; }
    </style>
</head>
<body>
    <h1>FlipSign Control <span class="badge">mpv</span></h1>
    <p class="ip">192.168.4.1:5000 &nbsp;|&nbsp; FlipSign-001</p>

    <div class="card">
        <h2>Now Playing</h2>
        <div class="now-playing" id="now-playing">— tap a button to control —</div>
    </div>

    <div class="card">
        <h2>Manual Control</h2>
        <button class="btn-open" onclick="control('open')">▶ OPEN</button>
        <button class="btn-close" onclick="control('close')">▶ CLOSED</button>
    </div>

    <div class="card">
        <h2>Upload Video</h2>
        <select id="slot">
            <option value="OPEN.mp4">Replace OPEN.mp4</option>
            <option value="CLOSED.mp4">Replace CLOSED.mp4</option>
        </select>
        <input type="file" id="file" accept="video/mp4">
        <div class="progress" id="progress-wrap">
            <div class="progress-bar" id="progress-bar"></div>
        </div>
        <button class="btn-upload" onclick="upload()">⬆ Upload Video</button>
        <div id="status" class="status"></div>
    </div>

    <script>
    function control(action) {
        const label = action === 'open' ? 'OPEN.mp4' : 'CLOSED.mp4';
        document.getElementById('now-playing').innerHTML = 'Switching to <span>' + label + '</span>...';
        fetch('/control?action=' + action)
            .then(r => r.json())
            .then(d => {
                document.getElementById('now-playing').innerHTML = 'Playing: <span>' + label + '</span>';
            })
            .catch(() => {
                document.getElementById('now-playing').textContent = 'Error — check RPi';
            });
    }

    function upload() {
        const file = document.getElementById('file').files[0];
        const slot = document.getElementById('slot').value;
        if (!file) { showStatus('Please select a video file first', false); return; }

        const fd = new FormData();
        fd.append('file', file);
        fd.append('slot', slot);

        const wrap = document.getElementById('progress-wrap');
        const bar  = document.getElementById('progress-bar');
        wrap.style.display = 'block';
        bar.style.width = '0%';
        showStatus('Uploading ' + file.name + '...', true);

        const xhr = new XMLHttpRequest();
        xhr.open('POST', '/upload');

        xhr.upload.onprogress = e => {
            if (e.lengthComputable) {
                bar.style.width = Math.round(e.loaded / e.total * 100) + '%';
            }
        };

        xhr.onload = () => {
            wrap.style.display = 'none';
            const d = JSON.parse(xhr.responseText);
            showStatus(d.status, d.ok);
        };

        xhr.onerror = () => {
            wrap.style.display = 'none';
            showStatus('Upload failed — check connection', false);
        };

        xhr.send(fd);
    }

    function showStatus(msg, ok) {
        const el = document.getElementById('status');
        el.textContent = msg;
        el.className = 'status ' + (ok ? 'ok' : 'err');
        el.style.display = 'block';
    }
    </script>
</body>
</html>
''')


@app.route('/control')
def control():
    action = request.args.get('action')
    if action == 'open':
        switch_video('OPEN.mp4')
        return jsonify({'status': 'Playing OPEN.mp4'})
    elif action == 'close':
        switch_video('CLOSED.mp4')
        return jsonify({'status': 'Playing CLOSED.mp4'})
    return jsonify({'status': 'Unknown action'})


@app.route('/upload', methods=['POST'])
def upload():
    try:
        file = request.files['file']
        slot = request.form.get('slot', 'OPEN.mp4')
        if slot not in ['OPEN.mp4', 'CLOSED.mp4']:
            return jsonify({'ok': False, 'status': 'Invalid slot'})
        dest = os.path.join(UPLOAD_FOLDER, slot)
        file.save(dest)
        # If the uploaded file is currently playing, reload it seamlessly
        switch_video(slot)
        return jsonify({'ok': True, 'status': f'{slot} uploaded and playing!'})
    except Exception as e:
        return jsonify({'ok': False, 'status': str(e)})


if __name__ == '__main__':
    # Start mpv in background on launch
    threading.Thread(target=ensure_mpv_running, daemon=True).start()
    app.run(host='0.0.0.0', port=5000, debug=False)
