const DEFAULT_UPSTREAM = "https://api-v1-dpd22qabo5n6.edgeone.dev";

function upstreamBase() {
  return (process.env.EDGECHAT_UPSTREAM_URL || DEFAULT_UPSTREAM).replace(/\/+$/, "");
}

function setCors(req, res) {
  res.setHeader("Access-Control-Allow-Origin", process.env.CORS_ORIGIN || "*");
  res.setHeader("Access-Control-Allow-Methods", "GET, POST, OPTIONS");
  res.setHeader("Access-Control-Allow-Headers", "Content-Type, Authorization, X-API-Key");
  res.setHeader("Access-Control-Expose-Headers", "Content-Type, X-Request-Id");
  res.setHeader("Access-Control-Max-Age", "86400");
  res.setHeader("Vary", "Origin");
}

function handleOptions(req, res) {
  setCors(req, res);
  res.statusCode = 204;
  res.end();
}

function authorize(req, res) {
  const expected = process.env.API_ACCESS_KEY;
  if (!expected) return true;

  const auth = req.headers.authorization || "";
  const bearer = auth.toLowerCase().startsWith("bearer ") ? auth.slice(7).trim() : "";
  const provided = req.headers["x-api-key"] || bearer;

  if (provided && provided === expected) return true;
  sendJson(res, 401, { ok: false, error: "Unauthorized", message: "A valid API key is required." });
  return false;
}

function sendJson(res, status, data) {
  if (res.writableEnded) return;
  res.statusCode = status;
  res.setHeader("Content-Type", "application/json; charset=utf-8");
  res.end(JSON.stringify(data));
}

async function readJsonBody(req) {
  if (req.body !== undefined) {
    if (typeof req.body === "string") return JSON.parse(req.body || "{}");
    if (Buffer.isBuffer(req.body)) return JSON.parse(req.body.toString("utf8") || "{}");
    return req.body || {};
  }

  const chunks = [];
  for await (const chunk of req) chunks.push(Buffer.from(chunk));
  const raw = Buffer.concat(chunks).toString("utf8");
  return raw ? JSON.parse(raw) : {};
}

function upstreamUrl(path, req) {
  const query = req.url && req.url.includes("?") ? req.url.slice(req.url.indexOf("?")) : "";
  return `${upstreamBase()}${path}${query}`;
}

async function forwardResponse(upstream, res) {
  res.statusCode = upstream.status;
  const contentType = upstream.headers.get("content-type");
  if (contentType) res.setHeader("Content-Type", contentType);

  for (const name of ["cache-control", "retry-after", "x-request-id"]) {
    const value = upstream.headers.get(name);
    if (value) res.setHeader(name, value);
  }

  const isEventStream = (contentType || "").includes("text/event-stream");
  if (isEventStream) {
    res.setHeader("Cache-Control", "no-cache, no-transform");
    res.setHeader("Connection", "keep-alive");
    res.setHeader("X-Accel-Buffering", "no");
    if (typeof res.flushHeaders === "function") res.flushHeaders();
  }

  if (!upstream.body) {
    res.end();
    return;
  }

  const reader = upstream.body.getReader();
  try {
    while (true) {
      const { value, done } = await reader.read();
      if (done) break;
      if (!res.write(Buffer.from(value))) {
        await new Promise((resolve) => res.once("drain", resolve));
      }
    }
    res.end();
  } catch (error) {
    if (!res.writableEnded) res.destroy(error);
  } finally {
    reader.releaseLock();
  }
}

async function proxyGet(path, req, res) {
  try {
    const upstream = await fetch(upstreamUrl(path, req), {
      method: "GET",
      headers: { Accept: req.headers.accept || "application/json" },
      signal: AbortSignal.timeout(25000)
    });
    await forwardResponse(upstream, res);
  } catch (error) {
    sendJson(res, 502, {
      ok: false,
      error: "Upstream connection failed",
      message: error && error.message ? error.message : "Unknown connection error"
    });
  }
}

module.exports = {
  authorize,
  handleOptions,
  forwardResponse,
  proxyGet,
  readJsonBody,
  sendJson,
  setCors,
  upstreamBase
};
