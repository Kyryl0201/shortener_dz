from flask import Flask, request, render_template, redirect, abort
import json
import os
import threading
from urllib.parse import urlparse

app = Flask(__name__)

DATA_FILE = "storage.json"
LOCK = threading.Lock()

ALPHABET = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"


def ensure_storage():
    """Створює storage.json якщо його немає."""
    if not os.path.exists(DATA_FILE):
        with open(DATA_FILE, "w", encoding="utf-8") as f:
            json.dump({"last_id": 0, "links": {}}, f, ensure_ascii=False, indent=2)


def load_data():
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def is_valid_url(url: str) -> bool:
    """
    Мінімальна валідація.
    Дозволимо тільки http/https та наявність домену.
    """
    try:
        parsed = urlparse(url.strip())
        return parsed.scheme in ("http", "https") and bool(parsed.netloc)
    except Exception:
        return False


def encode_base62(num: int) -> str:
    """Перетворює число в короткий код base62."""
    if num == 0:
        return ALPHABET[0]
    base = len(ALPHABET)
    out = []
    while num > 0:
        num, r = divmod(num, base)
        out.append(ALPHABET[r])
    return "".join(reversed(out))


@app.get("/")
def index():
    return render_template("index.html", short_url=None, original_url=None)


@app.post("/shorten")
def shorten():
    """
    Ендпоінт для отримання даних з форми.
    1) беремо url
    2) збільшуємо last_id
    3) генеруємо code
    4) зберігаємо code -> original_url у JSON
    5) показуємо результат на головній сторінці
    """
    url = request.form.get("url", "").strip()

    if not is_valid_url(url):
        # Можна зробити красивіше повідомлення, але поки просто 400
        return "Некоректне посилання. Використай http/https.", 400

    ensure_storage()

    with LOCK:
        data = load_data()
        data["last_id"] += 1
        new_id = data["last_id"]
        code = encode_base62(new_id)
        data["links"][code] = url
        save_data(data)

    short_url = request.host_url.rstrip("/") + "/" + code
    return render_template("index.html", short_url=short_url, original_url=url)


@app.get("/<code>")
def go(code: str):
    """
    Ендпоінт, який по ідентифікатору (code) редіректить на збережене посилання.
    """
    ensure_storage()

    data = load_data()
    url = data["links"].get(code)
    if not url:
        abort(404)

    return redirect(url, code=302)


if __name__ == "__main__":
    ensure_storage()
    app.run(debug=True, port=8000)