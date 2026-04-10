from flask import Flask, request, jsonify, render_template_string
import os
import subprocess

app = Flask(__name__)
UPLOAD_FOLDER = '/home/raymond/flip-sign'

def play_video(filename):
    subprocess.run(['pkill', 'vlc'], capture_output=True)
    import time
    time.sleep(1)
    subprocess.Popen([
        'vlc', '--loop', '--fullscreen', '--no-osd', 
        os.path.join(UPLOAD_FOLDER, filename)
    ], env={**os.environ, 'DISPLAY': ':0'})

@app.route('/')
def index():
    return render_template_string('''
<!DOCTYPE html>
<html>
<head>
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>FlipSign Control</title>
    <style>
        body { font-family: Arial; background: #0a0a0a; color: #fff; padding: 20px; max-width: 480px; margin: auto; }
        h1 { color: #00ff88; font-size: 22px; text-align: center; }
        .card { background: #1a1a1a; border-radius: 12px; padding: 20px; margin: 16px 0; }
        .card h2 { font-size: 14px; color: #888; margin: 0 0 12px; text-transform: uppercase; letter-spacing: 1px; }
        button { width: 100%; padding: 14px; border: none; border-radius: 8px; font-size: 16px; font-weight: bold; cursor: pointer; margin: 6px 0; }
        .btn-open { background: #00ff88; color: #000; }
        .btn-close { background: #ff3c3c; color: #fff; }
        .btn-upload { background: #333; color: #fff; }
        input[type=file] { width: 100%; padding: 10px; background: #222; border: 1px solid #333; border-radius: 8px; color: #fff; margin: 8px 0; }
        .status { text-align: center; padding: 10px; border-radius: 8px; margin-top: 10px; display: none; }
        .ok { background: #0a2a1a; color: #00ff88; }
        .err { background: #2a0a0a; color: #ff3c3c; }
        select { width: 100%; padding: 10px; background: #222; border: 1px solid #333; border-radius: 8px; color: #fff; margin: 8px 0; }
    </style>
</head>
<body>
    <h1>FlipSign Control</h1>
    <p style="text-align:center;color:#555;font-size:13px">192.168.254.107</p>

    <div class="card">
        <h2>Manual Control</h2>
        <button class="btn-open" onclick="control('open')">OPEN</button>
        <button class="btn-close" onclick="control('close')">CLOSED</button>
    </div>

    <div class="card">
        <h2>Upload Video</h2>
        <select id="slot">
            <option value="OPEN.mp4">Replace OPEN.mp4</option>
            <option value="CLOSED.mp4">Replace CLOSED.mp4</option>
        </select>
        <input type="file" id="file" accept="video/mp4">
        <button class="btn-upload" onclick="upload()">Upload Video</button>
        <div id="status" class="status"></div>
    </div>

    <script>
    function control(action) {
        fetch('/control?action=' + action)
        .then(r => r.json())
        .then(d => showStatus(d.status, true));
    }
    function upload() {
        const file = document.getElementById('file').files[0];
        const slot = document.getElementById('slot').value;
        if (!file) { showStatus('Please select a file', false); return; }
        const fd = new FormData();
        fd.append('file', file);
        fd.append('slot', slot);
        showStatus('Uploading...', true);
        fetch('/upload', { method: 'POST', body: fd })
        .then(r => r.json())
        .then(d => showStatus(d.status, d.ok));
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
        play_video('OPEN.mp4')
        return jsonify({'status': 'Playing OPEN.mp4'})
    elif action == 'close':
        play_video('CLOSED.mp4')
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
        return jsonify({'ok': True, 'status': f'{slot} uploaded successfully!'})
    except Exception as e:
        return jsonify({'ok': False, 'status': str(e)})

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=False)