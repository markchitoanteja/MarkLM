# MarkLM Demo Console — Integration

This package adds a private, full-screen demonstration and monitoring dashboard to the existing MarkLM Flask application. It does not replace the customer website or its chat bubble.

## Files

Copy these files into the existing MarkLM project:

- `app.py` — replacement Flask application with demo authentication, metrics capture, and the existing customer chat endpoint.
- `templates/demo.html` — login/setup page and full-screen dashboard.
- `static/css/demo.css` — dashboard styling.
- `static/js/demo.js` — playground, API calls, and live metric refresh.

Keep your existing files and folders, especially:

- `src/marklm_rag.py`
- `src/conversation_logger.py`
- `templates/index.html`
- `static/css/style.css`
- `static/js/chat.js`
- `static/images/`
- your existing company FAQ data

## 1. Back up your current app.py

Rename your current file to `app_backup.py`, then copy the replacement `app.py` into the project root.

## 2. Copy the dashboard assets

Place the files at these exact locations:

```text
MarkLM/
├── app.py
├── templates/
│   ├── index.html
│   └── demo.html
├── static/
│   ├── css/
│   │   ├── style.css
│   │   └── demo.css
│   ├── js/
│   │   ├── chat.js
│   │   └── demo.js
│   └── images/
├── src/
├── data/
└── ...
```

Do not overwrite the customer website's existing `index.html`, `style.css`, or `chat.js`.

## 3. Configure the private console password

Open PowerShell in the MarkLM project directory. Set a password and a Flask session secret in that same PowerShell window:

```powershell
$env:MARKLM_DEMO_PASSWORD = "replace-this-with-a-strong-private-password"
$env:FLASK_SECRET_KEY = "replace-this-with-a-long-random-secret"
python app.py
```

Keep these values private. Do not commit them to GitHub or place them in front-end JavaScript or HTML.

If you close PowerShell, set the environment variables again before starting the app. For persistent deployment, configure them as environment variables in the hosting environment.

## 4. Open the two interfaces

Customer website:

```text
http://127.0.0.1:5000/
```

Private demo console:

```text
http://127.0.0.1:5000/demo
```

The console is not linked in the public website navigation. Open `/demo` directly in a separate browser tab.

## 5. What the dashboard measures

- Total conversations recorded by this application.
- FAQ match rate among requests successfully analyzed.
- Average server-side processing time.
- Number of fallback / no-match responses.
- Latest customer questions and retrieved FAQ question.
- Combined retrieval ranking score.
- Response latency for each request.

Metrics are appended to:

```text
data/conversations/marklm_metrics.jsonl
```

The existing human-readable conversation log remains at:

```text
data/conversations/marklm_conversations.txt
```

The dashboard polls its authenticated metrics endpoint every three seconds. It shows real records received by this Flask process; it does not generate simulated traffic.

## 6. Important accuracy notes

The current `MarkLM.ask()` response exposes the combined retrieval score, matched FAQ question, match flag, and generated answer. It does not expose individual semantic / word / character scores or the retrieved FAQ answer text. The dashboard therefore does not fabricate those fields. To display component-level scores, the retrieval module must be extended to return them explicitly.

The combined retrieval score is a ranking score, not a calibrated probability or confidence percentage. The dashboard labels it as a retrieval score.

## 7. Security notes

- The demo page and metrics endpoint require a password-authenticated session.
- The logout request uses a CSRF token.
- The customer `/api/chat` endpoint remains available to the website.
- The supplied Flask app binds to `127.0.0.1`, so it is intended for local demonstration.
- Do not expose Flask's built-in development server directly to the public internet. For public hosting, use a production WSGI server, HTTPS, a reverse proxy, rate limiting, and appropriate access controls.
- If deployed behind HTTPS, set `COOKIE_SECURE=1` in the environment.
- The dashboard displays real customer messages. Restrict access and protect conversation logs.

## 8. Troubleshooting

**The dashboard says it is not configured**

Set `MARKLM_DEMO_PASSWORD` and `FLASK_SECRET_KEY` in the PowerShell session, then restart Flask.

**The dashboard opens but metrics do not update**

Make sure the browser is signed in at `/demo`, Flask is still running, and the browser can reach `/api/demo/metrics`.

**The chat playground fails**

Check that Ollama is running and that `qwen3:0.6b` is available. Also check the Flask terminal for Python exceptions.

**The customer website stops loading**

Confirm that the original `templates/index.html`, `static/css/style.css`, and `static/js/chat.js` were preserved. This integration only adds `demo.html`, `demo.css`, and `demo.js` alongside them.
