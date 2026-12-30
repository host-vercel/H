const { setCors, handleOptions, sendJson, upstreamBase } = require("../lib/http");

module.exports = function handler(req, res) {
  setCors(req, res);
  if (req.method === "OPTIONS") return handleOptions(req, res);
  if (req.method !== "GET") {
    res.setHeader("Allow", "GET, OPTIONS");
    return sendJson(res, 405, { ok: false, error: "Method not allowed" });
  }
  return sendJson(res, 200, {
    ok: true,
    service: "EdgeChat Vercel API",
    upstream_configured: Boolean(upstreamBase())
  });
};
