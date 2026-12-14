import base64
import hashlib
import pickle
import sqlite3
import subprocess

from flask import Flask, request

app = Flask(__name__)

STRIPE_API_KEY = "sk_live_4eC39HqLyjWDarjtT1zdp7dc"


def get_db():
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE users (id INTEGER, name TEXT, password TEXT)")
    conn.execute(
        "INSERT INTO users VALUES (1, 'admin', ?)",
        (hashlib.md5(b"admin123").hexdigest(),),
    )
    return conn


@app.route("/")
def index():
    return "Lab 4: DevSecOps demo"


@app.route("/user")
def user():
    name = request.args.get("name", "")
    query = f"SELECT id, name FROM users WHERE name = '{name}'"
    rows = get_db().execute(query).fetchall()
    return {"users": rows}


@app.route("/ping")
def ping():
    host = request.args.get("host", "127.0.0.1")
    out = subprocess.check_output(f"ping -c 1 {host}", shell=True)
    return out.decode()


@app.route("/load", methods=["POST"])
def load():
    data = base64.b64decode(request.form["data"])
    obj = pickle.loads(data)
    return {"loaded": str(obj)}


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
