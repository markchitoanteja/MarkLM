
import os
import threading
from datetime import datetime, timezone, timedelta

# ============================================================
# CONFIGURATION
# ============================================================

BASE_DIR = os.path.dirname(
    os.path.dirname(os.path.abspath(__file__))
)

LOG_DIR = os.path.join(
    BASE_DIR,
    "data",
    "conversations"
)

LOG_FILE = os.path.join(
    LOG_DIR,
    "marklm_conversations.txt"
)

# Philippines timezone: UTC+8
PH_TIMEZONE = timezone(timedelta(hours=8))

FILE_LOCK = threading.Lock()


# ============================================================
# LOG CONVERSATION
# ============================================================

def log_conversation(
    question,
    answer,
    matched_question=None,
    score=0,
    matched=False
):

    # Create conversation directory if necessary.
    os.makedirs(LOG_DIR, exist_ok=True)

    # Generate Philippine local timestamp.
    timestamp = datetime.now(
        PH_TIMEZONE
    ).strftime("%Y-%m-%d %I:%M:%S %p")

    record = f"""
============================================================
MARKLM CONVERSATION
Date: {timestamp}
============================================================

CUSTOMER:
{question}

MARKLM:
{answer}

RETRIEVAL INFORMATION:
Matched: {matched}
Matched FAQ: {matched_question or "No reliable FAQ match"}
Similarity Score: {score}

============================================================

"""

    # Thread-safe file writing.
    with FILE_LOCK:

        with open(
            LOG_FILE,
            "a",
            encoding="utf-8"
        ) as file:

            file.write(record)

    return LOG_FILE
