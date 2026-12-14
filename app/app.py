import ipaddress
import json
import os
import secrets
import shutil
import sqlite3
import subprocess  # nosec B404 - використовується лише для безпечного виклику ping без shell=True

from flask import Flask, request
from werkzeug.security import generate_password_hash

app = Flask(__name__)

# Секрет зчитується зі змінної середовища (попередній ключ вважається скомпрометованим і ротований)
STRIPE_API_KEY = os.environ.get("STRIPE_API_KEY", "")


def get_db():
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE users (id INTEGER, name TEXT, password TEXT)")
    admin_password = os.environ.get("ADMIN_PASSWORD") or secrets.token_urlsafe(16)
    conn.execute(
        "INSERT INTO users VALUES (1, 'admin', ?)",
        (generate_password_hash(admin_password),),
    )
    return conn


@app.route("/")
def index():
    return "Lab 4: DevSecOps demo"


@app.route("/user")
def user():
    name = request.args.get("name", "")
    rows = get_db().execute(
        "SELECT id, name FROM users WHERE name = ?",
        (name,),
    ).fetchall()
    return {"users": rows}


@app.route("/ping")
def ping():
    host = request.args.get("host", "127.0.0.1")
    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        return {"error": "Invalid IP address"}, 400

    ping_bin = shutil.which("ping") or "ping"
    # Аргументи безпечні: ping_bin отримано з PATH, str(ip) валідовано через ipaddress.ip_address, shell=False
    result = subprocess.run(  # nosec B603 # nosemgrep: python.flask.security.injection.subprocess-injection.subprocess-injection
        [ping_bin, "-c", "1", str(ip)],  # nosemgrep: python.lang.security.dangerous-subprocess-use.dangerous-subprocess-use
        capture_output=True,
        text=True,
        check=False,
        timeout=5,
    )
    return result.stdout


@app.route("/load", methods=["POST"])
def load():
    raw_data = request.form.get("data", "")
    try:
        obj = json.loads(raw_data)
    except json.JSONDecodeError:
        return {"error": "Invalid JSON"}, 400

    if not isinstance(obj, dict):
        return {"error": "Expected a JSON object"}, 400

    return {"loaded": obj}


if __name__ == "__main__":
    # Для продакшену використовується WSGI-сервер (gunicorn app.app:app).
    # Прив'язка до 0.0.0.0 приглушена точково: сервер доступний лише в ізольованій лабораторній мережі.
    app.run(host="0.0.0.0", port=5000, debug=False)  # nosec B104 # nosemgrep: python.flask.security.audit.app-run-param-config.avoid_app_run_with_bad_host
