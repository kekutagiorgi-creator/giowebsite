from flask import Flask, render_template, request, redirect, session
import sqlite3
import requests
from datetime import datetime

app = Flask(__name__)
app.secret_key = "secret123"


# =========================
# 🗄️ DATABASE INIT
# =========================
def init_db():
    conn = sqlite3.connect("messages.db")
    c = conn.cursor()

    c.execute("""
        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            email TEXT,
            message TEXT
        )
    """)

    c.execute("""
        CREATE TABLE IF NOT EXISTS visits (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ip TEXT,
            user_agent TEXT,
            country TEXT,
            time TEXT
        )
    """)

    c.execute("""
        CREATE TABLE IF NOT EXISTS logins (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT,
            ip TEXT,
            time TEXT
        )
    """)

    c.execute("""
        CREATE TABLE IF NOT EXISTS blocked_ips (
            ip TEXT PRIMARY KEY
        )
    """)

    c.execute("""
        CREATE TABLE IF NOT EXISTS active_users (
            ip TEXT PRIMARY KEY,
            last_seen TEXT
        )
    """)

    conn.commit()
    conn.close()


init_db()


# =========================
# 🧠 ADMIN CHECK
# =========================
def is_admin():
    return session.get("admin") is True


# =========================
# 🌐 GET IP
# =========================
def get_ip():
    ip = request.headers.get("X-Forwarded-For", request.remote_addr)
    if ip and "," in ip:
        ip = ip.split(",")[0].strip()
    return ip


# =========================
# 👀 TRACK + BLOCK
# =========================
@app.before_request
def track_visits():
    path = request.path

    # 🚀 ALWAYS ALLOW THESE
    if path in ["/login", "/reset", "/favicon.ico"]:
        return

    ip = get_ip()
    user_agent = request.headers.get("User-Agent")
    time_now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    conn = sqlite3.connect("messages.db")
    c = conn.cursor()

    # 🚫 BLOCK CHECK (LOCALHOST SAFE)
    if not is_admin() and ip != "127.0.0.1":
        c.execute("SELECT ip FROM blocked_ips WHERE ip = ?", (ip,))
        if c.fetchone():
            conn.close()
            return "🚫 You are blocked", 403

    # 🌍 COUNTRY
    try:
        res = requests.get(f"http://ip-api.com/json/{ip}")
        data = res.json()
        country = data.get("country", "Unknown")
    except:
        country = "Unknown"

    # 📊 VISIT
    c.execute("""
        INSERT INTO visits (ip, user_agent, country, time)
        VALUES (?, ?, ?, ?)
    """, (ip, user_agent, country, time_now))

    # 👥 ACTIVE USERS
    c.execute("""
        INSERT OR REPLACE INTO active_users (ip, last_seen)
        VALUES (?, ?)
    """, (ip, time_now))

    c.execute("""
        DELETE FROM active_users
        WHERE last_seen < datetime('now', '-1 minute')
    """)

    conn.commit()
    conn.close()


# =========================
# 🏠 HOME
# =========================
@app.route("/")
def home():
    return render_template("index.html")


# =========================
# 📩 CONTACT
# =========================
@app.route("/contact", methods=["POST"])
def contact():
    conn = sqlite3.connect("messages.db")
    c = conn.cursor()

    c.execute(
        "INSERT INTO messages (name, email, message) VALUES (?, ?, ?)",
        (request.form["name"], request.form["email"], request.form["message"])
    )

    conn.commit()
    conn.close()

    return redirect("/")


# =========================
# 🔐 LOGIN
# =========================
@app.route("/login007", methods=["GET", "POST"])
def login007():
    if request.method == "POST":
        if request.form["username"] == "giorggi15" and request.form["password"] == "777007":
            session["admin"] = True
            return redirect("/dashboard007")

        return "Wrong login"

    return render_template("login.html")


# =========================
# 📊 DASHBOARD
# =========================
@app.route("/dashboard007")
def dashboard007():
    if not is_admin():
        return redirect("/login007")

    conn = sqlite3.connect("messages.db")
    c = conn.cursor()

    c.execute("SELECT * FROM messages ORDER BY id DESC")
    messages = c.fetchall()

    c.execute("SELECT COUNT(*) FROM messages")
    msg_count = c.fetchone()[0]

    c.execute("SELECT COUNT(*) FROM visits")
    visit_count = c.fetchone()[0]

    c.execute("SELECT COUNT(DISTINCT ip) FROM visits")
    unique_visits = c.fetchone()[0]

    c.execute("SELECT COUNT(*) FROM active_users")
    live_users = c.fetchone()[0]

    c.execute("SELECT * FROM visits ORDER BY id DESC LIMIT 10")
    recent_visits = c.fetchall()

    conn.close()

    return render_template(
        "admin.html",
        messages=messages,
        msg_count=msg_count,
        visit_count=visit_count,
        unique_visits=unique_visits,
        live_users=live_users,
        recent_visits=recent_visits
    )


# =========================
# 🗑️ DELETE
# =========================
@app.route("/delete/<int:id>")
def delete(id):
    if not is_admin():
        return redirect("/login007")

    conn = sqlite3.connect("messages.db")
    c = conn.cursor()

    c.execute("DELETE FROM messages WHERE id = ?", (id,))

    conn.commit()
    conn.close()

    return redirect("/dashboard007")


# =========================
# 🚫 BLOCK
# =========================
@app.route("/block/<ip>")
def block(ip):
    if not is_admin():
        return redirect("/login007")

    # 🚫 localhost NEVER BLOCK
    if ip == "127.0.0.1":
        return redirect("/dashboard")

    conn = sqlite3.connect("messages.db")
    c = conn.cursor()

    c.execute("INSERT OR IGNORE INTO blocked_ips VALUES (?)", (ip,))

    conn.commit()
    conn.close()

    return redirect("/dashboard007")


# =========================
# 🔓 UNBLOCK
# =========================
@app.route("/unblock/<ip>")
def unblock(ip):
    if not is_admin():
        return redirect("/login007")

    conn = sqlite3.connect("messages.db")
    c = conn.cursor()

    c.execute("DELETE FROM blocked_ips WHERE ip = ?", (ip,))

    conn.commit()
    conn.close()

    return redirect("/dashboard007")


# =========================
# 🚨 RESET BLOCKS
# =========================
@app.route("/reset007")
def reset007():
    if not is_admin():
        return redirect("/login007")

    conn = sqlite3.connect("messages.db")
    c = conn.cursor()

    c.execute("DELETE FROM blocked_ips")

    conn.commit()
    conn.close()

    return "ALL UNBLOCKED"


# =========================
# 📡 API
# =========================
@app.route("/api/stats")
def api_stats():
    conn = sqlite3.connect("messages.db")
    c = conn.cursor()

    c.execute("SELECT COUNT(*) FROM messages")
    msg = c.fetchone()[0]

    c.execute("SELECT COUNT(*) FROM visits")
    vis = c.fetchone()[0]

    c.execute("SELECT COUNT(DISTINCT ip) FROM visits")
    uni = c.fetchone()[0]

    c.execute("SELECT COUNT(*) FROM active_users")
    live = c.fetchone()[0]

    conn.close()

    return {
        "messages": msg,
        "visits": vis,
        "unique": uni,
        "live": live
    }


# =========================
# 🚀 RUN
# =========================
if __name__ == "__main__":
    app.run(debug=True)
