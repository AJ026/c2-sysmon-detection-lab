import os, json, threading, time
from flask import Flask, request, jsonify, render_template
import sqlite3, datetime
from crypto_helper import encrypt, decrypt

template_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'templates')
app = Flask(__name__, template_folder=template_dir)

DEMO_MODE = os.environ.get("DEMO_MODE", "true").lower() == "true"   # default true so the live demo works
DB = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'c2.db')

STAGES = ['queued', 'encrypted', 'sent', 'executing', 'completed']

def get_db():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    conn.execute('''CREATE TABLE IF NOT EXISTS agents
        (id TEXT PRIMARY KEY, hostname TEXT, ip TEXT, last_seen TEXT)''')
    conn.execute('''CREATE TABLE IF NOT EXISTS tasks
        (id INTEGER PRIMARY KEY AUTOINCREMENT, agent_id TEXT,
         command TEXT, status TEXT DEFAULT 'pending', output TEXT,
         stage TEXT DEFAULT 'queued')''')
    # migration: add stage column if missing
    cols = [r[1] for r in conn.execute("PRAGMA table_info(tasks)").fetchall()]
    if 'stage' not in cols:
        conn.execute("ALTER TABLE tasks ADD COLUMN stage TEXT DEFAULT 'queued'")
    conn.commit(); conn.close()
    if DEMO_MODE:
        seed_demo_data()

def seed_demo_data():
    conn = get_db()
    conn.execute("DELETE FROM agents")
    conn.execute("DELETE FROM tasks")
    now = datetime.datetime.now().isoformat(timespec='seconds')
    conn.execute("INSERT INTO agents VALUES ('agent-001','WIN10-LAB','192.168.56.104',?)", (now,))
    conn.execute("INSERT INTO agents VALUES ('agent-002','WIN10-SERVER','192.168.56.105',?)", (now,))
    conn.execute("INSERT INTO tasks (agent_id,command,status,output,stage) VALUES "
                 "('agent-001','whoami','completed','vuln\\win10','completed')")
    conn.execute("INSERT INTO tasks (agent_id,command,status,output,stage) VALUES "
                 "('agent-001','cmd.exe /c ipconfig','completed','IPv4 Address: 192.168.56.104','completed')")
    conn.execute("INSERT INTO tasks (agent_id,command,status,output,stage) VALUES "
                 "('agent-002','whoami','completed','vuln\\win10','completed')")
    conn.commit(); conn.close()

init_db()

def advance_stages(task_id, command):
    """Demo-mode: walk a task through the lifecycle with real DB updates."""
    conn = get_db()
    delays = {'encrypted': 0.4, 'sent': 0.5, 'executing': 0.6, 'completed': 0.7}
    statuses = {'encrypted': 'sent', 'sent': 'sent', 'executing': 'sent', 'completed': 'completed'}
    for stage, d in delays.items():
        time.sleep(d)
        out = None
        if stage == 'completed':
            out = f"simulated output for: {command}"
        conn.execute("UPDATE tasks SET stage=?, status=?, output=COALESCE(?,output) WHERE id=?",
                     (stage, statuses[stage], out, task_id))
        conn.commit()
    conn.close()

@app.route('/')
def dashboard():
    init_db()
    return render_template('index.html')

@app.route('/api/dashboard')
def api_dashboard():
    conn = get_db()
    agents = conn.execute("SELECT id,hostname,ip,last_seen FROM agents").fetchall()
    tasks = conn.execute("SELECT id,agent_id,command,status,output,stage FROM tasks ORDER BY id DESC LIMIT 50").fetchall()
    conn.close()
    return jsonify({
        "demo_mode": DEMO_MODE,
        "agents": [dict(a) for a in agents],
        "tasks": [dict(t) for t in tasks],
    })

@app.route('/queue', methods=['POST'])
def queue_task():
    data = request.get_json(silent=True) or {}
    agent_id = data.get('agent_id') or request.form.get('agent_id')
    command = data.get('command') or request.form.get('command')
    if not agent_id or not command:
        return jsonify({"error": "agent_id and command required"}), 400

    conn = get_db()
    cur = conn.execute("INSERT INTO tasks (agent_id,command,status,stage) VALUES (?,?,'pending','queued')",
                       (agent_id, command))
    task_id = cur.lastrowid
    conn.commit(); conn.close()

    if DEMO_MODE:
        threading.Thread(target=advance_stages, args=(task_id, command), daemon=True).start()
        return jsonify({"status": "queued", "task_id": task_id})

    return jsonify({"status": "queued", "task_id": task_id})

@app.route('/api/checkin', methods=['POST'])
def checkin():
    if DEMO_MODE: return "Demo", 403
    try:
        data = json.loads(decrypt(request.data.decode('utf-8')))
        conn = get_db()
        conn.execute('INSERT OR REPLACE INTO agents VALUES (?,?,?,?)',
            (data['id'], data['hostname'], request.remote_addr,
             datetime.datetime.now().isoformat(timespec='seconds')))
        conn.commit(); conn.close()
        return encrypt('{"status":"ok"}')
    except Exception:
        return "Error", 400

@app.route('/api/task/<agent_id>', methods=['GET'])
def get_task(agent_id):
    if DEMO_MODE: return "Demo", 403
    conn = get_db()
    row = conn.execute("SELECT id,command FROM tasks WHERE agent_id=? AND status='pending' LIMIT 1",
                       (agent_id,)).fetchone()
    if row:
        conn.execute("UPDATE tasks SET status='sent',stage='sent' WHERE id=?", (row[0],))
        conn.commit(); conn.close()
        return encrypt(json.dumps({"task_id": row[0], "command": row[1]}))
    conn.close()
    return encrypt('{"task_id": null}')

@app.route('/api/result', methods=['POST'])
def result():
    if DEMO_MODE: return "Demo", 403
    try:
        data = json.loads(decrypt(request.data.decode('utf-8')))
        conn = get_db()
        conn.execute("UPDATE tasks SET status='completed',stage='completed',output=? WHERE id=?",
                     (data['output'], data['task_id']))
        conn.commit(); conn.close()
        return encrypt('{"status":"ok"}')
    except Exception:
        return "Error", 400

if __name__ == '__main__':
    port = int(os.environ.get("PORT", 5000))
    app.run(host='0.0.0.0', port=port)
