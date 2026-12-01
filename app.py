
import os
import sys

from flask import Flask, render_template, request, jsonify

# ============================================================
# 1. PROJECT CONFIGURATION
# ============================================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SRC_DIR = os.path.join(BASE_DIR, "src")

# Allow Python to import modules from the src directory.
if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)

# ============================================================
# 2. IMPORT MARKLM MODULES
# ============================================================

from marklm_rag import MarkLM
from conversation_logger import log_conversation

# ============================================================
# 3. FLASK APPLICATION
# ============================================================

app = Flask(
    __name__,
    template_folder="templates",
    static_folder="static"
)

# Maximum request size: 16 KB.
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024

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
# 5. HOME PAGE
# ============================================================

@app.route("/", methods=["GET"])
def index():
    return render_template("index.html")


# ============================================================
# 6. CHAT API
# ============================================================

@app.route("/api/chat", methods=["POST"])
def chat():

    # --------------------------------------------------------
    # Validate incoming JSON.
    # --------------------------------------------------------

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "success": False,
            "error": "Invalid request. Please send a valid JSON message."
        }), 400

    question = data.get("message", "")

    if not isinstance(question, str):
        return jsonify({
            "success": False,
            "error": "Invalid message format."
        }), 400

    question = question.strip()

    if not question:
        return jsonify({
            "success": False,
            "error": "Please enter a question."
        }), 400

    if len(question) > 1000:
        return jsonify({
            "success": False,
            "error": "Your question is too long. Maximum is 1000 characters."
        }), 400

    # --------------------------------------------------------
    # Process question using MarkLM RAG.
    # --------------------------------------------------------

    try:

        print("\n" + "-" * 60)
        print("CUSTOMER QUESTION:")
        print(question)
        print("-" * 60)

        result = marklm.ask(question)

        answer = result.get("answer", "")
        matched_question = result.get("matched_question")
        score = result.get("score", 0)
        matched = result.get("matched", False)

        print("\nMARKLM RESPONSE:")
        print(answer)

        print("\nRETRIEVAL INFORMATION:")
        print(f"Matched: {matched}")
        print(f"Matched FAQ: {matched_question}")
        print(f"Similarity: {score}")

        # ----------------------------------------------------
        # Save conversation automatically.
        # ----------------------------------------------------

        try:

            log_conversation(
                question=question,
                answer=answer,
                matched_question=matched_question,
                score=score,
                matched=matched
            )

            print("\nConversation saved successfully.")

        except Exception:

            # Do not interrupt the customer if logging fails.
            app.logger.exception(
                "Failed to save conversation."
            )

        # ----------------------------------------------------
        # Return response to frontend.
        # ----------------------------------------------------

        return jsonify({
            "success": result.get("success", True),
            "answer": answer,
            "matched_question": matched_question,
            "score": round(float(score or 0), 4),
            "matched": bool(matched)
        })

    except Exception:

        app.logger.exception(
            "Error while processing customer question."
        )

        return jsonify({
            "success": False,
            "error": (
                "An internal error occurred while processing "
                "your question. Please try again."
            )
        }), 500


# ============================================================
# 7. HEALTH CHECK API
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
        "status": "running"
    })


# ============================================================
# 8. HANDLE INVALID ROUTES
# ============================================================

@app.errorhandler(404)
def not_found(error):

    if request.path.startswith("/api/"):
        return jsonify({
            "success": False,
            "error": "API endpoint not found."
        }), 404

    return "Page not found.", 404


# ============================================================
# 9. HANDLE REQUEST TOO LARGE
# ============================================================

@app.errorhandler(413)
def request_too_large(error):

    return jsonify({
        "success": False,
        "error": "Request is too large."
    }), 413


# ============================================================
# 10. START FLASK APPLICATION
# ============================================================

if __name__ == "__main__":

    print("\n" + "=" * 60)
    print("MARKLM WEB APPLICATION")
    print("=" * 60)

    print("Application: Kuya Mark Wi-Fi AI Assistant")
    print("URL: http://127.0.0.1:5000")
    print("API: http://127.0.0.1:5000/api/chat")
    print("Health: http://127.0.0.1:5000/api/health")

    print("=" * 60)
    print("MARKLM IS READY")
    print("=" * 60 + "\n")

    app.run(
        host="127.0.0.1",
        port=5000,
        debug=False,
        use_reloader=False,
        threaded=True
    )
