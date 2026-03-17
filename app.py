import json
import os
from flask import Flask, jsonify, request, send_from_directory, send_file

app = Flask(__name__, static_folder='.')

# ── DB SETUP ──────────────────────────────────────────────
DATABASE_URL = os.environ.get('DATABASE_URL')
USE_POSTGRES = DATABASE_URL is not None

if USE_POSTGRES:
    try:
        import psycopg2
        import psycopg2.extras
        from psycopg2 import sql
    except ImportError:
        print("⚠ Warning: psycopg2 not installed. Install with: pip install psycopg2-binary")
        USE_POSTGRES = False
else:
    import sqlite3
    DB = os.path.join(os.path.dirname(__file__), 'tasks.db')


def get_db():
    if USE_POSTGRES:
        conn = psycopg2.connect(DATABASE_URL)
        return conn
    else:
        conn = sqlite3.connect(DB)
        conn.row_factory = sqlite3.Row
        return conn


def init_db():
    conn = get_db()
    
    if USE_POSTGRES:
        cur = conn.cursor()
        cur.execute('''
            CREATE TABLE IF NOT EXISTS tasks (
                id        SERIAL PRIMARY KEY,
                name      TEXT    NOT NULL,
                date      TEXT    NOT NULL,
                time      TEXT    DEFAULT '',
                timer     INTEGER DEFAULT 0,
                repeat    TEXT    DEFAULT 'none',
                tags      TEXT    DEFAULT '[]',
                info      TEXT    DEFAULT '',
                end_date  TEXT    DEFAULT NULL
            );
        ''')
        cur.execute('''
            CREATE TABLE IF NOT EXISTS done_days (
                id        SERIAL PRIMARY KEY,
                task_id   INTEGER NOT NULL,
                date      TEXT    NOT NULL,
                UNIQUE(task_id, date)
            );
        ''')
        conn.commit()
        cur.close()
    else:
        conn.executescript('''
            CREATE TABLE IF NOT EXISTS tasks (
                id        INTEGER PRIMARY KEY AUTOINCREMENT,
                name      TEXT    NOT NULL,
                date      TEXT    NOT NULL,
                time      TEXT    DEFAULT '',
                timer     INTEGER DEFAULT 0,
                repeat    TEXT    DEFAULT 'none',
                tags      TEXT    DEFAULT '[]',
                info      TEXT    DEFAULT '',
                end_date  TEXT    DEFAULT NULL
            );
        CREATE TABLE IF NOT EXISTS done_days (
            id       INTEGER PRIMARY KEY AUTOINCREMENT,
            task_id  INTEGER NOT NULL,
            date     TEXT    NOT NULL,
            UNIQUE(task_id, date)
        );
    ''')
    conn.commit()
    conn.close()


init_db()


# ── HELPERS ────────────────────────────────────────────────
def row_to_dict(row):
    d = dict(row)
    if isinstance(d.get('tags'), str):
        try:
            d['tags'] = json.loads(d['tags'])
        except Exception:
            d['tags'] = []
    return d


# ── ROUTES – STATIC ────────────────────────────────────────
@app.route('/')
def index():
    return send_from_directory('.', 'index.html')


@app.route('/favicon.ico')
def favicon():
    return '', 204


@app.route('/download/backend')
def download_backend():
    path = os.path.join(os.path.dirname(__file__), 'trainingsplaner-backend.zip')
    return send_file(path, as_attachment=True, download_name='trainingsplaner-backend.zip')


@app.route('/download/standalone')
def download_standalone():
    path = os.path.join(os.path.dirname(__file__), 'trainingsplaner-standalone.zip')
    return send_file(path, as_attachment=True, download_name='trainingsplaner-standalone.zip')


# ── ROUTES – TASKS ─────────────────────────────────────────
@app.route('/api/tasks', methods=['GET'])
def get_tasks():
    conn = get_db()
    if USE_POSTGRES:
        cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        cur.execute('SELECT * FROM tasks ORDER BY date, time')
        rows = cur.fetchall()
        cur.close()
    else:
        rows = conn.execute('SELECT * FROM tasks ORDER BY date, time').fetchall()
    conn.close()
    return jsonify([row_to_dict(r) for r in rows])


@app.route('/api/tasks', methods=['POST'])
def create_task():
    data = request.get_json()
    conn = get_db()
    if USE_POSTGRES:
        cur = conn.cursor()
        cur.execute(
            '''INSERT INTO tasks (name, date, time, timer, repeat, tags, info)
               VALUES (%s, %s, %s, %s, %s, %s, %s)
               RETURNING *''',
            (
                data['name'],
                data['date'],
                data.get('time', ''),
                int(data.get('timer', 0)),
                data.get('repeat', 'none'),
                json.dumps(data.get('tags', [])),
                data.get('info', ''),
            )
        )
        row = cur.fetchone()
        conn.commit()
        cur.close()
    else:
        cur = conn.execute(
            '''INSERT INTO tasks (name, date, time, timer, repeat, tags, info)
               VALUES (?, ?, ?, ?, ?, ?, ?)''',
            (
                data['name'],
                data['date'],
                data.get('time', ''),
                int(data.get('timer', 0)),
                data.get('repeat', 'none'),
                json.dumps(data.get('tags', [])),
                data.get('info', ''),
            )
        )
        conn.commit()
        task_id = cur.lastrowid
        row = conn.execute('SELECT * FROM tasks WHERE id = ?', (task_id,)).fetchone()
    conn.close()
    return jsonify(row_to_dict(row)), 201


@app.route('/api/tasks/<int:task_id>', methods=['DELETE'])
def delete_task(task_id):
    conn = get_db()
    if USE_POSTGRES:
        cur = conn.cursor()
        cur.execute('DELETE FROM done_days WHERE task_id = %s', (task_id,))
        cur.execute('DELETE FROM tasks     WHERE id      = %s', (task_id,))
        conn.commit()
        cur.close()
    else:
        conn.execute('DELETE FROM done_days WHERE task_id = ?', (task_id,))
        conn.execute('DELETE FROM tasks     WHERE id      = ?', (task_id,))
        conn.commit()
    conn.close()
    return jsonify({'ok': True})


@app.route('/api/tasks/<int:task_id>/end', methods=['PATCH'])
def set_task_end(task_id):
    """Set end_date so the task no longer appears from that date onwards."""
    data     = request.get_json()
    end_date = data.get('end_date')
    conn = get_db()
    if USE_POSTGRES:
        cur = conn.cursor()
        cur.execute('UPDATE tasks SET end_date = %s WHERE id = %s', (end_date, task_id))
        cur.execute('DELETE FROM done_days WHERE task_id = %s AND date >= %s', (task_id, end_date))
        conn.commit()
        cur.close()
    else:
        conn.execute('UPDATE tasks SET end_date = ? WHERE id = ?', (end_date, task_id))
        conn.execute('DELETE FROM done_days WHERE task_id = ? AND date >= ?', (task_id, end_date))
        conn.commit()
    conn.close()
    return jsonify({'ok': True})


# ── ROUTES – DONE DAYS ─────────────────────────────────────
@app.route('/api/done', methods=['GET'])
def get_done():
    conn = get_db()
    if USE_POSTGRES:
        cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        cur.execute('SELECT task_id, date FROM done_days')
        rows = cur.fetchall()
        cur.close()
    else:
        rows = conn.execute('SELECT task_id, date FROM done_days').fetchall()
    conn.close()
    return jsonify([f"{r['task_id']}_{r['date']}" for r in rows])


@app.route('/api/done', methods=['POST'])
def mark_done():
    data    = request.get_json()
    task_id = data['task_id']
    date    = data['date']
    conn    = get_db()
    if USE_POSTGRES:
        cur = conn.cursor()
        cur.execute(
            'INSERT INTO done_days (task_id, date) VALUES (%s, %s) ON CONFLICT DO NOTHING',
            (task_id, date)
        )
        conn.commit()
        cur.close()
    else:
        conn.execute(
            'INSERT OR IGNORE INTO done_days (task_id, date) VALUES (?, ?)',
            (task_id, date)
        )
        conn.commit()
    conn.close()
    return jsonify({'ok': True})


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=False)
