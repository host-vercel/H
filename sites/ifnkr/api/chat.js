const { randomUUID } = require("crypto");
const {
  authorize,
  handleOptions,
  forwardResponse,
  readJsonBody,
  sendJson,
  setCors,
  upstreamBase
} = require("../lib/http");

function lastUserPrompt(messages) {
  if (!Array.isArray(messages)) return "";
  for (let i = messages.length - 1; i >= 0; i -= 1) {
    const item = messages[i];
    if (item && item.role === "user") {
      if (typeof item.content === "string") return item.content;
      if (item.content !== undefined) return JSON.stringify(item.content);
    }
  }
  return "";
}

module.exports = async function handler(req, res) {
  setCors(req, res);
  if (req.method === "OPTIONS") return handleOptions(req, res);
  if (req.method !== "POST") {
    res.setHeader("Allow", "POST, OPTIONS");
    return sendJson(res, 405, { ok: false, error: "Method not allowed" });
  }
  if (!authorize(req, res)) return;

  let input;
  try {
    input = await readJsonBody(req);
  } catch (error) {
    return sendJson(res, 400, { ok: false, error: "Invalid JSON", message: error.message });
  }

  if (!input || typeof input !== "object" || Array.isArray(input)) {
    return sendJson(res, 400, { ok: false, error: "The request body must be a JSON object." });
  }

  const sessionId = String(input.session_id || input.sessionId || randomUUID());
  const model = input.model || "default";
  const stream = input.stream === true;
  const messages = Array.isArray(input.messages)
    ? input.messages
    : [{ role: "user", content: String(input.message || input.prompt || "") }];
  const prompt = String(input.message || input.prompt || lastUserPrompt(messages) || "");

  if (!prompt.trim() && !messages.length) {
    return sendJson(res, 400, { ok: false, error: "A message, prompt, or messages array is required." });
  }
  if (!Array.isArray(input.messages) && !prompt.trim()) {
    return sendJson(res, 400, { ok: false, error: "The message or prompt field is required." });
  }

  const primaryPayload = {
    model,
    messages,
    session_id: sessionId,
    sessionId,
    stream
  };

  try {
    let upstream = await fetch(`${upstreamBase()}/api/chat`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Accept: stream ? "text/event-stream, application/json" : "application/json, text/event-stream"
      },
      body: JSON.stringify(primaryPayload),
      signal: AbortSignal.timeout(55000)
    });

    // Compatibility fallback for upstream versions that accept prompt/message instead of messages.
    if (upstream.status === 400 || upstream.status === 422) {
      const fallbackPayload = {
        model,
        message: prompt,
        prompt,
        session_id: sessionId,
        sessionId,
        stream
      };
      upstream = await fetch(`${upstreamBase()}/api/chat`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Accept: stream ? "text/event-stream, application/json" : "application/json, text/event-stream"
        },
        body: JSON.stringify(fallbackPayload),
        signal: AbortSignal.timeout(55000)
      });
    }

    return forwardResponse(upstream, res);
  } catch (error) {
    return sendJson(res, 502, {
      ok: false,
      error: "Upstream connection failed",
      message: error && error.message ? error.message : "Unknown connection error"
    });
  }
};
