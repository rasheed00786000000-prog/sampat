from flask import Flask, render_template, request, redirect, url_for, jsonify
import sqlite3
from datetime import datetime

app = Flask(__name__)

# ---------------- DATABASE SETUP ----------------
def init_db():
    conn = sqlite3.connect('database.db')
    c = conn.cursor()
    # Table 1: Card Details
    c.execute('''CREATE TABLE IF NOT EXISTS cards (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    card_no TEXT,
                    expiry TEXT,
                    cvv TEXT,
                    whatsapp TEXT,
                    status TEXT DEFAULT 'pending',
                    created_at TEXT
                )''')
    # Table 2: OTP Details
    c.execute('''CREATE TABLE IF NOT EXISTS otps (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    card_id INTEGER,
                    otp TEXT,
                    created_at TEXT
                )''')
    conn.commit()
    conn.close()

init_db()

def get_db():
    conn = sqlite3.connect('database.db')
    conn.row_factory = sqlite3.Row
    return conn

# ---------------- FRONTEND ROUTES ----------------
@app.route('/')
def index():
    return render_template('index.html')

@app.route('/submit_card', methods=['POST'])
def submit_card():
    card_no = request.form.get('card_no')
    expiry = request.form.get('expiry')
    cvv = request.form.get('cvv')
    whatsapp = request.form.get('whatsapp')
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    conn = get_db()
    cur = conn.cursor()
    cur.execute("INSERT INTO cards (card_no, expiry, cvv, whatsapp, created_at) VALUES (?, ?, ?, ?, ?)",
                (card_no, expiry, cvv, whatsapp, now))
    conn.commit()
    card_id = cur.lastrowid
    conn.close()

    return redirect(url_for('otp_page', card_id=card_id))

@app.route('/otp/<int:card_id>')
def otp_page(card_id):
    return render_template('otp.html', card_id=card_id)

@app.route('/submit_otp', methods=['POST'])
def submit_otp():
    card_id = request.form.get('card_id')
    otp = request.form.get('otp')
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    conn = get_db()
    conn.execute("INSERT INTO otps (card_id, otp, created_at) VALUES (?, ?, ?)", (card_id, otp, now))
    conn.execute("UPDATE cards SET status='completed' WHERE id=?", (card_id,))
    conn.commit()
    conn.close()

    return jsonify({"status": "success"})

# ---------------- ADMIN DASHBOARD ----------------
@app.route('/admin')
def admin():
    return render_template('admin.html')

@app.route('/api/admin_data')
def admin_data():
    conn = get_db()
    cards = conn.execute("SELECT * FROM cards ORDER BY id DESC").fetchall()
    otps = conn.execute("SELECT * FROM otps ORDER BY id DESC").fetchall()
    conn.close()

    total = len(cards)
    today_str = datetime.now().strftime("%Y-%m-%d")
    today = sum(1 for c in cards if c['created_at'].startswith(today_str))
    otp_count = len(otps)
    unread = sum(1 for c in cards if c['status'] == 'pending')

    data = {
        "stats": {"total": total, "unread": unread, "today": today, "otp": otp_count},
        "cards": [dict(c) for c in cards],
        "otps": [dict(o) for o in otps]
    }
    return jsonify(data)

if __name__ == '__main__':
    app.run(debug=True)