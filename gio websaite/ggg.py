@app.route("/reset")
def reset():
    conn = sqlite3.connect("messages.db")
    c = conn.cursor()

    c.execute("DELETE FROM blocked_ips")

    conn.commit()
    conn.close()

    return "RESET DONE"