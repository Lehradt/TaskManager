import sqlite3
import json
import os
from flask import Flask, jsonify, request, send_from_directory

app = Flask(__name__, static_folder='.')
DB = os.path.join(os.path.dirname(__file__), 'tasks.db')


# ── DB SETUP ──────────────────────────────────────────────
def get_db():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()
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


# ── ROUTES – TASKS ─────────────────────────────────────────
@app.route('/api/tasks', methods=['GET'])
def get_tasks():
    conn = get_db()
    rows = conn.execute('SELECT * FROM tasks ORDER BY date, time').fetchall()
    conn.close()
    return jsonify([row_to_dict(r) for r in rows])


@app.route('/api/tasks', methods=['POST'])
def create_task():
    data = request.get_json()
    conn = get_db()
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
    conn.execute('DELETE FROM tasks     WHERE id      = ?', (task_id,))
    conn.execute('DELETE FROM done_days WHERE task_id = ?', (task_id,))
    conn.commit()
    conn.close()
    return jsonify({'ok': True})


@app.route('/api/tasks/<int:task_id>/end', methods=['PATCH'])
def set_task_end(task_id):
    """Set end_date so the task no longer appears from that date onwards."""
    data     = request.get_json()
    end_date = data.get('end_date')     # exclusive: task appears up to (not including) this date
    conn = get_db()
    conn.execute('UPDATE tasks SET end_date = ? WHERE id = ?', (end_date, task_id))
    # also remove any done_days on or after end_date so they don't linger
    conn.execute('DELETE FROM done_days WHERE task_id = ? AND date >= ?', (task_id, end_date))
    conn.commit()
    conn.close()
    return jsonify({'ok': True})


# ── ROUTES – DONE DAYS ─────────────────────────────────────
@app.route('/api/done', methods=['GET'])
def get_done():
    conn = get_db()
    rows = conn.execute('SELECT task_id, date FROM done_days').fetchall()
    conn.close()
    # return as list of "taskId_date" strings to match frontend key format
    return jsonify([f"{r['task_id']}_{r['date']}" for r in rows])


@app.route('/api/done', methods=['POST'])
def mark_done():
    data    = request.get_json()
    task_id = data['task_id']
    date    = data['date']
    conn    = get_db()
    conn.execute(
        'INSERT OR IGNORE INTO done_days (task_id, date) VALUES (?, ?)',
        (task_id, date)
    )
    conn.commit()
    conn.close()
    return jsonify({'ok': True})


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=False)
