import sqlite3

conn = sqlite3.connect("messages.db")
c = conn.cursor()

c.execute("DELETE FROM blocked_ips")

conn.commit()
conn.close()

print("ALL BLOCKS CLEARED")