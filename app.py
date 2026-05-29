import os
import uuid
import functools
import requests
from flask import Flask, request, jsonify, send_from_directory, session, redirect
import database

app = Flask(__name__, static_folder="static")

# --- Configuration ---
app.secret_key = os.environ.get("SECRET_KEY", uuid.uuid4().hex)
app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    PERMANENT_SESSION_LIFETIME=86400,  # 24 hours
)

OLLAMA_HOST = os.environ.get("OLLAMA_HOST", "http://ollama:11434")

# Initialize database on startup
database.init_db()


# --- Auth helpers ---

def login_required(f):
    @functools.wraps(f)
    def decorated(*args, **kwargs):
        if "user" not in session:
            return jsonify({"error": "Not authenticated"}), 401
        return f(*args, **kwargs)
    return decorated


def current_user_id():
    return session["user"]["id"]


# --- Page routes ---

@app.route("/")
def landing():
    return send_from_directory("static", "landing.html")


@app.route("/chat")
def chat_page():
    if "user" not in session:
        return redirect("/")
    return send_from_directory("static", "chat.html")


# --- Auth routes ---

@app.route("/api/auth/guest", methods=["POST"])
def guest_login():
    data = request.get_json() or {}
    name = data.get("name", "").strip()
    if not name:
        return jsonify({"error": "Name is required"}), 400
    if len(name) > 50:
        return jsonify({"error": "Name too long"}), 400

    session.permanent = True
    session["user"] = {
        "id": f"guest_{uuid.uuid4().hex[:8]}",
        "name": name,
        "avatar": name[0].upper(),
    }
    return jsonify({"status": "ok", "user": session["user"]})


@app.route("/api/auth/logout", methods=["POST"])
def logout():
    session.clear()
    return jsonify({"status": "ok"})


@app.route("/api/auth/me")
def me():
    if "user" in session:
        return jsonify({"user": session["user"]})
    return jsonify({"user": None}), 401


# --- Conversation routes ---

@app.route("/api/conversations")
@login_required
def list_conversations():
    convs = database.get_conversations(current_user_id())
    return jsonify({"conversations": convs})


@app.route("/api/conversations", methods=["POST"])
@login_required
def create_conversation():
    data = request.get_json() or {}
    title = data.get("title", "New Chat").strip()[:100]
    conv = database.create_conversation(current_user_id(), title)
    return jsonify(conv), 201


@app.route("/api/conversations/<conv_id>/messages")
@login_required
def get_messages(conv_id):
    conv = database.get_conversation(conv_id, current_user_id())
    if not conv:
        return jsonify({"error": "Conversation not found"}), 404
    messages = database.get_messages(conv_id)
    return jsonify({"messages": messages})


@app.route("/api/conversations/<conv_id>", methods=["DELETE"])
@login_required
def delete_conversation(conv_id):
    conv = database.get_conversation(conv_id, current_user_id())
    if not conv:
        return jsonify({"error": "Conversation not found"}), 404
    database.delete_conversation(conv_id, current_user_id())
    return jsonify({"status": "ok"})


@app.route("/api/conversations/<conv_id>", methods=["PUT"])
@login_required
def rename_conversation(conv_id):
    conv = database.get_conversation(conv_id, current_user_id())
    if not conv:
        return jsonify({"error": "Conversation not found"}), 404
    data = request.get_json() or {}
    title = data.get("title", "").strip()[:100]
    if not title:
        return jsonify({"error": "Title is required"}), 400
    database.update_conversation_title(conv_id, title)
    return jsonify({"status": "ok"})


# --- Chat route ---

@app.route("/api/chat", methods=["POST"])
@login_required
def chat():
    data = request.get_json()
    user_message = data.get("message", "").strip()
    conv_id = data.get("conversation_id")

    if not user_message:
        return jsonify({"error": "Empty message"}), 400

    # Auto-create conversation if none provided
    if not conv_id:
        title = user_message[:50] + ("..." if len(user_message) > 50 else "")
        conv = database.create_conversation(current_user_id(), title)
        conv_id = conv["id"]
    else:
        conv = database.get_conversation(conv_id, current_user_id())
        if not conv:
            return jsonify({"error": "Conversation not found"}), 404

    # Save user message
    database.add_message(conv_id, "user", user_message)

    # Call Ollama
    try:
        resp = requests.post(
            f"{OLLAMA_HOST}/api/generate",
            json={
                "model": "gemma3:1b",
                "prompt": user_message,
                "stream": False,
            },
            timeout=120,
        )
        resp.raise_for_status()
        result = resp.json()
        ai_response = result.get("response", "")

        # Save AI message
        database.add_message(conv_id, "ai", ai_response)

        return jsonify({
            "response": ai_response,
            "conversation_id": conv_id,
        })
    except requests.exceptions.ConnectionError:
        return jsonify({"error": "Cannot connect to Ollama. Is it running?"}), 503
    except requests.exceptions.Timeout:
        return jsonify({"error": "Ollama request timed out."}), 504
    except Exception as e:
        return jsonify({"error": str(e)}), 500


# --- Health check ---

@app.route("/api/health")
def health():
    try:
        r = requests.get(f"{OLLAMA_HOST}/api/tags", timeout=5)
        r.raise_for_status()
        return jsonify({"status": "ok", "ollama": "connected"})
    except Exception:
        return jsonify({"status": "ok", "ollama": "disconnected"}), 200


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
