"""The Letter Desk - write a letter, style the page, share a link.

Run:  python app.py   ->  open http://127.0.0.1:5000
"""
import hmac
import json
import os
import re
import secrets
import uuid
from pathlib import Path

from flask import Flask, abort, jsonify, render_template, request, send_from_directory

BASE = Path(__file__).parent
DATA = BASE / "data"
UPLOADS = BASE / "uploads"
DATA.mkdir(exist_ok=True)
UPLOADS.mkdir(exist_ok=True)

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 40 * 1024 * 1024  # 40 MB per upload

IMAGE_EXT = {".jpg", ".jpeg", ".png", ".webp", ".gif"}
AUDIO_EXT = {".mp3", ".wav", ".ogg", ".m4a", ".aac"}
PRESETS = {"candle", "rose", "midnight", "sepia"}
PAPERS = {"parchment", "rose", "cream"}
ID_RE = re.compile(r"^[A-Za-z0-9_-]{6,32}$")
FILE_RE = re.compile(r"^[a-f0-9]{32}\.[a-z0-9]{2,5}$")

PLACEHOLDER = (
    "My dearest,\n\n"
    "I am writing this by candlelight, the way letters used to be written, "
    "slowly and with more feeling than sense.\n\n"
    "This is only a placeholder. Open the editor, replace these words with "
    "your own, and send the link to someone who should read them.\n\n"
    "Yours, always,\n"
    "Me"
)

DEFAULTS = {
    "text": PLACEHOLDER,
    "speed": 5,
    "sound": True,
    "bg_mode": "default",
    "bg_file": "",
    "preset": "candle",
    "darkness": 35,
    "blur": 0,
    "grain": True,
    "paper": "parchment",
    "music_file": "",
    "music_title": "",
}


def _num(v, lo, hi, default):
    try:
        v = int(v)
    except (TypeError, ValueError):
        return default
    return max(lo, min(hi, v))


def _pick(v, options, default):
    return v if v in options else default


def _file(v):
    ok = isinstance(v, str) and FILE_RE.match(v) and (UPLOADS / v).exists()
    return v if ok else ""


def clean(d):
    d = d if isinstance(d, dict) else {}
    cfg = {
        "text": str(d.get("text", ""))[:20000],
        "speed": _num(d.get("speed"), 1, 10, DEFAULTS["speed"]),
        "sound": bool(d.get("sound", True)),
        "bg_mode": _pick(d.get("bg_mode"), {"default", "upload", "preset"}, "default"),
        "bg_file": _file(d.get("bg_file")),
        "preset": _pick(d.get("preset"), PRESETS, "candle"),
        "darkness": _num(d.get("darkness"), 0, 80, DEFAULTS["darkness"]),
        "blur": _num(d.get("blur"), 0, 12, DEFAULTS["blur"]),
        "grain": bool(d.get("grain", True)),
        "paper": _pick(d.get("paper"), PAPERS, "parchment"),
        "music_file": _file(d.get("music_file")),
        "music_title": str(d.get("music_title", ""))[:60],
    }
    if cfg["bg_mode"] == "upload" and not cfg["bg_file"]:
        cfg["bg_mode"] = "default"
    return cfg


def _path(lid):
    if not ID_RE.match(lid):
        abort(404)
    return DATA / f"{lid}.json"


def load(lid):
    p = _path(lid)
    if not p.exists():
        abort(404)
    return json.loads(p.read_text("utf-8"))


def save(lid, key, cfg):
    _path(lid).write_text(json.dumps({"key": key, "cfg": cfg}), "utf-8")


def check_key(record, key):
    return bool(key) and hmac.compare_digest(record["key"], key)


@app.get("/")
def new_letter():
    return render_template("editor.html", cfg=DEFAULTS, lid="", key="")


@app.get("/edit/<lid>")
def edit_letter(lid):
    rec = load(lid)
    key = request.args.get("k", "")
    if not check_key(rec, key):
        abort(403)
    return render_template("editor.html", cfg=rec["cfg"], lid=lid, key=key)


@app.get("/l/<lid>")
def view_letter(lid):
    rec = load(lid)
    return render_template("viewer.html", cfg=rec["cfg"])


@app.post("/api/letters")
def create_letter():
    lid, key = secrets.token_urlsafe(6), secrets.token_urlsafe(12)
    save(lid, key, clean(request.get_json(silent=True)))
    return jsonify(id=lid, key=key)


@app.put("/api/letters/<lid>")
def update_letter(lid):
    rec = load(lid)
    if not check_key(rec, request.headers.get("X-Edit-Key", "")):
        abort(403)
    save(lid, rec["key"], clean(request.get_json(silent=True)))
    return jsonify(id=lid)


@app.post("/api/upload")
def upload():
    f = request.files.get("file")
    kind = request.form.get("kind")
    if not f or kind not in ("image", "audio"):
        return jsonify(error="No file received."), 400
    ext = Path(f.filename or "").suffix.lower()
    allowed = IMAGE_EXT if kind == "image" else AUDIO_EXT
    if ext not in allowed:
        return jsonify(error="Use one of: " + ", ".join(sorted(allowed))), 400
    name = uuid.uuid4().hex + ext
    f.save(UPLOADS / name)
    return jsonify(name=name)


@app.get("/uploads/<name>")
def uploaded(name):
    if not FILE_RE.match(name):
        abort(404)
    return send_from_directory(UPLOADS, name, conditional=True)


@app.errorhandler(413)
def too_big(_):
    return jsonify(error="That file is over 40 MB."), 413


if __name__ == "__main__":
    app.run(
        host=os.environ.get("HOST", "127.0.0.1"),
        port=int(os.environ.get("PORT", 5000)),
        debug=False,
    )
