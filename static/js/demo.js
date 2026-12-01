(() => {
    "use strict";

    const app = document.getElementById("demoApp");
    if (!app) return;

    const csrfToken = app.dataset.csrf || "";
    const form = document.getElementById("demoChatForm");
    const input = document.getElementById("demoQuestion");
    const sendButton = document.getElementById("sendButton");
    const transcript = document.getElementById("chatTranscript");
    const emptyChat = document.getElementById("emptyChat");
    const charCount = document.getElementById("charCount");
    const activityBody = document.getElementById("activityBody");

    let busy = false;
    let lastEventSignature = "";

    const byId = (id) => document.getElementById(id);
    const safeText = (value, fallback = "—") =>
        value === null || value === undefined || value === "" ? fallback : String(value);

    function addMessage(role, text, meta = "") {
        if (emptyChat) emptyChat.remove();

        const wrapper = document.createElement("div");
        wrapper.className = `message ${role}`;

        const label = document.createElement("div");
        label.className = "message-role";
        label.textContent = role === "user" ? "CUSTOMER / TEST INPUT" : "MARKLM / AI RESPONSE";

        const bubble = document.createElement("div");
        bubble.className = "message-bubble";
        bubble.textContent = text;

        wrapper.append(label, bubble);

        if (meta) {
            const metadata = document.createElement("div");
            metadata.className = "message-meta";
            metadata.textContent = meta;
            wrapper.append(metadata);
        }

        transcript.append(wrapper);
        transcript.scrollTop = transcript.scrollHeight;
    }

    function showAnalysis(result) {
        byId("analysisEmpty").classList.add("hidden");
        byId("analysisContent").classList.remove("hidden");

        const score = Number(result.score || 0);
        byId("analysisScore").textContent = score.toFixed(4);
        byId("analysisTime").textContent = `${Number(result.response_ms || 0).toLocaleString()} ms`;

        // The search score is a ranking score, not a probability.
        byId("scoreBar").style.width = `${Math.max(0, Math.min(score * 100, 100))}%`;

        const matched = Boolean(result.matched);
        const status = byId("analysisMatch");
        status.textContent = matched ? "FAQ MATCH FOUND" : "NO RELIABLE FAQ MATCH";
        status.className = `match-status${matched ? "" : " unmatched"}`;

        byId("analysisFaq").textContent = safeText(result.matched_question, "No reliable FAQ match returned.");
        byId("analysisState").textContent = "Latest request analyzed";
    }

    async function sendQuestion(question) {
        if (busy || !question.trim()) return;

        busy = true;
        sendButton.disabled = true;
        const submitted = question.trim();
        addMessage("user", submitted);
        input.value = "";
        charCount.textContent = "0 / 1000";

        const started = performance.now();
        addMessage("assistant", "MarkLM is processing your question…", "Waiting for retrieval and local LLM response");

        try {
            const response = await fetch("/api/chat", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ message: submitted })
            });

            const result = await response.json();
            const elapsed = Math.round(performance.now() - started);

            const pending = transcript.querySelector(".message.assistant:last-child");
            if (pending) pending.remove();

            if (!response.ok && !result.error) {
                throw new Error("The chat endpoint returned an unexpected error.");
            }

            const answer = result.answer || result.error || "No response was returned.";
            const latency = Number(result.response_ms || elapsed);
            addMessage(
                "assistant",
                answer,
                `${result.matched ? "FAQ matched" : "Fallback / no reliable match"} · ${latency.toLocaleString()} ms`
            );

            showAnalysis({
                score: result.score,
                response_ms: result.response_ms || elapsed,
                matched: result.matched,
                matched_question: result.matched_question
            });
            refreshMetrics();
        } catch (error) {
            const pending = transcript.querySelector(".message.assistant:last-child");
            if (pending) pending.remove();
            addMessage("assistant", `Request failed: ${error.message}`, "Check that Flask and Ollama are running.");
            byId("analysisState").textContent = "Request failed";
        } finally {
            busy = false;
            sendButton.disabled = false;
            input.focus();
        }
    }

    function renderActivity(items) {
        if (!items || !items.length) {
            activityBody.innerHTML = '<tr><td colspan="6" class="table-empty">No conversation records yet.</td></tr>';
            return;
        }

        const signature = items.map(item => `${item.timestamp}|${item.question}`).join(";");
        if (signature === lastEventSignature) return;
        lastEventSignature = signature;

        activityBody.replaceChildren();
        items.forEach(item => {
            const row = document.createElement("tr");
            const timestamp = item.timestamp ? new Date(item.timestamp).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", second: "2-digit" }) : "—";
            const values = [
                timestamp,
                safeText(item.question),
                safeText(item.matched_question, "No FAQ match"),
                item.matched ? "MATCHED" : "FALLBACK",
                Number(item.score || 0).toFixed(4),
                `${Number(item.response_ms || 0).toLocaleString()} ms`
            ];

            values.forEach((value, index) => {
                const cell = document.createElement("td");
                cell.textContent = value;
                if (index === 3) {
                    const badge = document.createElement("span");
                    badge.className = `table-status${item.matched ? "" : " no-match"}`;
                    badge.textContent = value;
                    cell.replaceChildren(badge);
                }
                row.append(cell);
            });
            activityBody.append(row);
        });
    }

    async function refreshMetrics() {
        try {
            const response = await fetch("/api/demo/metrics", {
                headers: { "Accept": "application/json" },
                cache: "no-store"
            });
            if (response.status === 401) {
                window.location.href = "/demo";
                return;
            }
            if (!response.ok) throw new Error("Metrics endpoint unavailable.");

            const payload = await response.json();
            const metrics = payload.metrics || {};

            byId("metricTotal").textContent = Number(metrics.total_conversations || 0).toLocaleString();
            byId("metricMatchRate").textContent = `${Number(metrics.match_rate || 0).toFixed(1)}%`;
            byId("metricAverage").textContent = `${(Number(metrics.average_response_ms || 0) / 1000).toFixed(2)}s`;
            byId("metricFallback").textContent = Number(metrics.fallback_count || 0).toLocaleString();

            const updated = payload.updated_at ? new Date(payload.updated_at) : new Date();
            byId("lastUpdated").textContent = `Updated ${updated.toLocaleTimeString()}`;
            byId("pollStatus").textContent = "Polling enabled";
            renderActivity(metrics.recent || []);
        } catch (error) {
            byId("pollStatus").textContent = "Connection issue";
        }
    }

    form.addEventListener("submit", (event) => {
        event.preventDefault();
        sendQuestion(input.value);
    });

    input.addEventListener("input", () => {
        charCount.textContent = `${input.value.length} / 1000`;
        input.style.height = "auto";
        input.style.height = `${Math.min(input.scrollHeight, 100)}px`;
    });

    input.addEventListener("keydown", (event) => {
        if (event.key === "Enter" && !event.shiftKey) {
            event.preventDefault();
            form.requestSubmit();
        }
    });

    document.querySelectorAll(".suggestion").forEach(button => {
        button.addEventListener("click", () => sendQuestion(button.textContent));
    });

    byId("refreshButton").addEventListener("click", refreshMetrics);

    document.getElementById("logoutForm").addEventListener("submit", async (event) => {
        event.preventDefault();
        try {
            await fetch("/demo/logout", {
                method: "POST",
                headers: { "X-CSRF-Token": csrfToken }
            });
        } finally {
            window.location.href = "/demo";
        }
    });

    refreshMetrics();
    window.setInterval(refreshMetrics, 3000);
})();
