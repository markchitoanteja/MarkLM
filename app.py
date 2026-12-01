import os
import sys
import json
import time
import hmac
import secrets
import threading
from collections import deque
from datetime import datetime, timezone, timedelta
from functools import wraps

from flask import (
    Flask, render_template, request, jsonify, redirect,
    url_for, session
)

# ============================================================
# 1. PROJECT CONFIGURATION
# ============================================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SRC_DIR = os.path.join(BASE_DIR, "src")
DATA_DIR = os.path.join(BASE_DIR, "data")
CONVERSATION_DIR = os.path.join(DATA_DIR, "conversations")
METRICS_FILE = os.path.join(CONVERSATION_DIR, "marklm_metrics.jsonl")

if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)

from marklm_rag import MarkLM
from conversation_logger import log_conversation

# ============================================================
# 2. FLASK APPLICATION
# ============================================================

app = Flask(
    __name__,
    template_folder="templates",
    static_folder="static"
)

# Configure a persistent FLASK_SECRET_KEY in the environment for
# stable sessions across restarts. The fallback is temporary.
app.secret_key = os.environ.get("FLASK_SECRET_KEY") or secrets.token_hex(32)
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["SESSION_COOKIE_SECURE"] = (
    os.environ.get("COOKIE_SECURE", "0").strip() == "1"
)
app.config["PERMANENT_SESSION_LIFETIME"] = 60 * 60 * 8

DEMO_PASSWORD = os.environ.get("MARKLM_DEMO_PASSWORD", "").strip()
PH_TIMEZONE = timezone(timedelta(hours=8))
METRICS_LOCK = threading.Lock()
RECENT_EVENTS = deque(maxlen=500)
TOTAL_CONVERSATIONS = 0

# ============================================================
# 3. METRICS STORAGE
# ============================================================

def load_metrics():
    """Load the most recent metrics records from the JSONL history."""
    global TOTAL_CONVERSATIONS

    if not os.path.exists(METRICS_FILE):
        return

    try:
        with open(METRICS_FILE, "r", encoding="utf-8") as file:
            for line in file:
                try:
                    event = json.loads(line)
                    if isinstance(event, dict):
                        RECENT_EVENTS.append(event)
                        TOTAL_CONVERSATIONS += 1
                except json.JSONDecodeError:
                    continue
    except OSError:
        app.logger.exception("Could not load MarkLM metrics history.")


def record_metric(event):
    """Persist a single conversation metric and update live dashboard data."""
    global TOTAL_CONVERSATIONS

    os.makedirs(CONVERSATION_DIR, exist_ok=True)

    with METRICS_LOCK:
        RECENT_EVENTS.append(event)
        TOTAL_CONVERSATIONS += 1

        try:
            with open(METRICS_FILE, "a", encoding="utf-8") as file:
                file.write(json.dumps(event, ensure_ascii=False) + "\n")
        except OSError:
            app.logger.exception("Could not persist MarkLM metrics record.")


def get_metrics_snapshot():
    with METRICS_LOCK:
        events = list(RECENT_EVENTS)
        total = TOTAL_CONVERSATIONS

    if not events:
        return {
            "total_conversations": total,
            "analyzed_conversations": 0,
            "matched_count": 0,
            "fallback_count": 0,
            "match_rate": 0,
            "average_response_ms": 0,
            "latest_score": 0,
            "latest_response_ms": 0,
            "recent": []
        }

    # A retrieval fallback is still a successfully processed request.
    # Only internal processing failures are excluded from the match-rate denominator.
    analyzed = [
        item for item in events
        if item.get("request_ok", item.get("success") is not False)
    ]
    matched_count = sum(1 for item in analyzed if item.get("matched"))
    fallback_count = sum(1 for item in analyzed if not item.get("matched"))
    durations = [
        float(item.get("response_ms", 0))
        for item in events
        if item.get("response_ms") is not None
    ]

    return {
        "total_conversations": total,
        "analyzed_conversations": len(analyzed),
        "matched_count": matched_count,
        "fallback_count": fallback_count,
        "match_rate": round((matched_count / len(analyzed)) * 100, 1) if analyzed else 0,
        "average_response_ms": round(sum(durations) / len(durations)) if durations else 0,
        "latest_score": float(events[-1].get("score") or 0),
        "latest_response_ms": round(float(events[-1].get("response_ms") or 0)),
        "recent": list(reversed(events[-20:]))
    }


load_metrics()

# ============================================================
# 4. INITIALIZE MARKLM RAG ENGINE
# ============================================================

print("\n" + "=" * 60)
print("INITIALIZING MARKLM")
print("=" * 60)

try:
    marklm = MarkLM()
    print("\nMarkLM initialized successfully.")
    print("RAG Engine: Ready")
    print("LLM: qwen3:0.6b")
    print("Semantic Search: Hybrid V2")
    print("Conversation Logging: Enabled")
except Exception:
    app.logger.exception("MarkLM initialization failed.")
    raise

# ============================================================
# 5. DEMO AUTHENTICATION HELPERS
# ============================================================

def demo_authenticated():
    return session.get("demo_authenticated") is True


def demo_required(view_function):
    @wraps(view_function)
    def wrapped(*args, **kwargs):
        if not demo_authenticated():
            return jsonify({
                "success": False,
                "error": "Demo console authentication required."
            }), 401
        return view_function(*args, **kwargs)
    return wrapped


def valid_csrf_token():
    supplied = request.headers.get("X-CSRF-Token", "")
    expected = session.get("demo_csrf_token", "")
    return bool(supplied and expected and hmac.compare_digest(supplied, expected))


# ============================================================
# 6. CUSTOMER WEBSITE
# ============================================================

@app.route("/", methods=["GET"])
def index():
    return render_template("index.html")


# ============================================================
# 7. PRIVATE FULL-SCREEN DEMO CONSOLE
# ============================================================

@app.route("/demo", methods=["GET", "POST"])
def demo():
    if request.method == "POST":
        if not DEMO_PASSWORD:
            return render_template(
                "demo.html",
                mode="setup",
                csrf_token="",
                password_configured=False
            ), 503

        supplied_password = request.form.get("password", "")
        if not hmac.compare_digest(supplied_password, DEMO_PASSWORD):
            return render_template(
                "demo.html",
                mode="login",
                csrf_token="",
                password_configured=True,
                error="Incorrect password. Please try again."
            ), 401

        session.clear()
        session.permanent = True
        session["demo_authenticated"] = True
        session["demo_csrf_token"] = secrets.token_urlsafe(32)
        return redirect(url_for("demo"))

    if not DEMO_PASSWORD:
        return render_template(
            "demo.html",
            mode="setup",
            csrf_token="",
            password_configured=False
        ), 503

    if not demo_authenticated():
        return render_template(
            "demo.html",
            mode="login",
            csrf_token="",
            password_configured=True
        )

    return render_template(
        "demo.html",
        mode="dashboard",
        csrf_token=session.get("demo_csrf_token", ""),
        password_configured=True
    )


@app.route("/demo/logout", methods=["POST"])
@demo_required
def demo_logout():
    if not valid_csrf_token():
        return jsonify({"success": False, "error": "Invalid security token."}), 403
    session.clear()
    return redirect(url_for("demo"))


@app.route("/api/demo/metrics", methods=["GET"])
@demo_required
def demo_metrics():
    return jsonify({
        "success": True,
        "metrics": get_metrics_snapshot(),
        "updated_at": datetime.now(PH_TIMEZONE).isoformat()
    })


# ============================================================
# 8. CUSTOMER CHAT API
# ============================================================

@app.route("/api/chat", methods=["POST"])
def chat():
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "success": False,
            "error": "Invalid request. Please send a valid JSON message."
        }), 400

    question = data.get("message", "")
    if not isinstance(question, str):
        return jsonify({"success": False, "error": "Invalid message format."}), 400

    question = question.strip()
    if not question:
        return jsonify({"success": False, "error": "Please enter a question."}), 400

    if len(question) > 1000:
        return jsonify({
            "success": False,
            "error": "Your question is too long. Maximum is 1000 characters."
        }), 400

    started_at = time.perf_counter()
    timestamp = datetime.now(PH_TIMEZONE).isoformat()

    try:
        print("\n" + "-" * 60)
        print("CUSTOMER QUESTION:")
        print(question)
        print("-" * 60)

        result = marklm.ask(question)
        response_ms = round((time.perf_counter() - started_at) * 1000)

        answer = str(result.get("answer", "") or "")
        matched_question = result.get("matched_question")
        try:
            score = round(float(result.get("score") or 0), 4)
        except (TypeError, ValueError):
            score = 0.0

        matched = bool(result.get("matched", False))
        success = bool(result.get("success", True))

        print("\nMARKLM RESPONSE:")
        print(answer)
        print("\nRETRIEVAL INFORMATION:")
        print(f"Matched: {matched}")
        print(f"Matched FAQ: {matched_question}")
        print(f"Similarity: {score}")
        print(f"Response time: {response_ms} ms")

        try:
            log_conversation(
                question=question,
                answer=answer,
                matched_question=matched_question,
                score=score,
                matched=matched
            )
        except Exception:
            app.logger.exception("Failed to save conversation text log.")

        record_metric({
            "timestamp": timestamp,
            "question": question,
            "answer": answer,
            "matched_question": matched_question,
            "score": score,
            "matched": matched,
            "success": success,
            "request_ok": True,
            "response_ms": response_ms
        })

        return jsonify({
            "success": success,
            "answer": answer,
            "matched_question": matched_question,
            "score": score,
            "matched": matched,
            "response_ms": response_ms
        })

    except Exception:
        response_ms = round((time.perf_counter() - started_at) * 1000)
        app.logger.exception("Error while processing customer question.")

        error_answer = (
            "An internal error occurred while processing your question. "
            "Please try again."
        )

        record_metric({
            "timestamp": timestamp,
            "question": question,
            "answer": error_answer,
            "matched_question": None,
            "score": 0,
            "matched": False,
            "success": False,
            "request_ok": False,
            "response_ms": response_ms
        })

        return jsonify({
            "success": False,
            "error": error_answer,
            "response_ms": response_ms
        }), 500


# ============================================================
# 9. HEALTH CHECK API
# ============================================================

@app.route("/api/health", methods=["GET"])
def health():
    return jsonify({
        "success": True,
        "application": "MarkLM",
        "description": "Kuya Mark Wi-Fi AI Assistant",
        "engine": "Retrieval Augmented Generation",
        "semantic_search": "Hybrid Semantic Search V2",
        "language_model": "qwen3:0.6b",
        "conversation_logging": True,
        "demo_console": True,
        "status": "running"
    })


# ============================================================
# 10. ERROR HANDLERS
# ============================================================

@app.errorhandler(404)
def not_found(error):
    if request.path.startswith("/api/"):
        return jsonify({"success": False, "error": "API endpoint not found."}), 404
    return "Page not found.", 404


@app.errorhandler(413)
def request_too_large(error):
    return jsonify({"success": False, "error": "Request is too large."}), 413


# ============================================================
# 11. START APPLICATION
# ============================================================

if __name__ == "__main__":
    print("\n" + "=" * 60)
    print("MARKLM WEB APPLICATION")
    print("=" * 60)
    print("Website:  http://127.0.0.1:5000")
    print("Chat API: http://127.0.0.1:5000/api/chat")
    print("Demo:     http://127.0.0.1:5000/demo")
    print("Health:   http://127.0.0.1:5000/api/health")
    print("=" * 60)

    if not DEMO_PASSWORD:
        print("DEMO CONSOLE LOCKED: Set MARKLM_DEMO_PASSWORD to enable login.")

    app.run(
        host="127.0.0.1",
        port=5000,
        debug=False,
        use_reloader=False,
        threaded=True
    )
