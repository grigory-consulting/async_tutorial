from flask import Flask, jsonify
import sqlite3
import time

app = Flask(__name__)

def init_db():
    con = sqlite3.connect("example_flask.db")
    cur = con.cursor()
    cur.execute("CREATE TABLE IF NOT EXISTS items (id INTEGER PRIMARY KEY, name TEXT)")
    con.commit()
    con.close()

init_db()

@app.route("/add/<name>", methods=["POST"])
def add_item(name):
    con = sqlite3.connect("example_flask.db")
    cur = con.cursor()
    cur.execute("INSERT INTO items (name) VALUES (?)", (name,))
    con.commit()
    con.close()
    return jsonify({"added": name})

@app.route("/items", methods=["GET"])
def get_items():
    con = sqlite3.connect("example_flask.db")
    cur = con.cursor()
    cur.execute("SELECT * FROM items")
    rows = cur.fetchall()
    con.close()
    time.sleep(0.1)  # simuliert langsame I/O
    return jsonify({"items": rows})

@app.route("/sleep")
def sleepy():
    time.sleep(0.1)  # blockiert Thread hart
    return jsonify({"ok": True})

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=8001, debug=False, threaded=True)
