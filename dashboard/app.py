import os
import platform
import socket
import json
import requests
from flask import Flask, jsonify, render_template, request, Response

app = Flask(__name__)

EDGE_URL = os.environ.get("EDGE_URL", "http://100.78.3.106:8080").rstrip("/")
EDGE_TOKEN = os.environ.get("EDGE_TOKEN", "").strip()
UAS_GROUP = os.environ.get("UAS_GROUP", "Kelompok 2505110004")
TIMEOUT = int(os.environ.get("EDGE_TIMEOUT", "30"))


@app.after_request
def add_uas_header(resp):
    resp.headers["X-UAS-Group"] = UAS_GROUP
    return resp


def edge_headers():
    h = {}
    if EDGE_TOKEN:
        h["X-Edge-Token"] = EDGE_TOKEN
    return h


@app.get("/")
def index():
    return render_template("index.html")


@app.get("/admin")
def admin_page():
    return render_template("admin.html")


@app.get("/health")
def health():
    return jsonify({
        "status": "healthy",
        "service": "sesi-1-cloud-dashboard",
        "hostname": socket.gethostname(),
        "architecture": platform.machine(),
        "kernel": platform.release(),
        "edge_url": EDGE_URL,
    }), 200


@app.post("/api/detect")
def api_detect():
    if "image" not in request.files:
        return jsonify({"error": "Field file 'image' wajib dikirim (multipart/form-data)."}), 400

    files = {"image": (request.files["image"].filename, request.files["image"].stream, request.files["image"].mimetype)}
    data = {}
    if request.form.get("conf"):
        data["conf"] = request.form.get("conf")

    try:
        r = requests.post(
            f"{EDGE_URL}/api/detect",
            files=files,
            data=data,
            headers=edge_headers(),
            timeout=TIMEOUT,
        )
        return Response(r.content, status=r.status_code, mimetype=r.headers.get("Content-Type", "application/json"))
    except requests.exceptions.RequestException as e:
        return jsonify({"error": f"Gagal menghubungi cluster Edge AI: {e}"}), 502


@app.get("/api/stats")
def api_stats():
    try:
        r = requests.get(f"{EDGE_URL}/api/stats", headers=edge_headers(), timeout=TIMEOUT)
        return Response(r.content, status=r.status_code, mimetype="application/json")
    except requests.exceptions.RequestException as e:
        return jsonify({"error": f"Gagal menghubungi cluster Edge AI: {e}"}), 502


@app.post("/api/stats/reset")
def api_stats_reset():
    try:
        r = requests.post(f"{EDGE_URL}/api/stats/reset", headers=edge_headers(), timeout=TIMEOUT)
        return Response(r.content, status=r.status_code, mimetype="application/json")
    except requests.exceptions.RequestException as e:
        return jsonify({"error": f"Gagal menghubungi cluster Edge AI: {e}"}), 502


@app.get("/api/stats/export")
def api_stats_export():
    try:
        r = requests.get(f"{EDGE_URL}/api/stats/export", headers=edge_headers(), timeout=TIMEOUT)
        return Response(
            r.content,
            status=r.status_code,
            mimetype="application/json",
            headers={"Content-Disposition": 'attachment; filename="edge_detection_stats.json"'},
        )
    except requests.exceptions.RequestException as e:
        return jsonify({"error": f"Gagal menghubungi cluster Edge AI: {e}"}), 502


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8000"))
    app.run(host="0.0.0.0", port=port)
