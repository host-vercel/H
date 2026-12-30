const { authorize, handleOptions, proxyGet, setCors, sendJson } = require("../lib/http");

module.exports = async function handler(req, res) {
  setCors(req, res);
  if (req.method === "OPTIONS") return handleOptions(req, res);
  if (req.method !== "GET") {
    res.setHeader("Allow", "GET, OPTIONS");
    return sendJson(res, 405, { ok: false, error: "Method not allowed" });
  }
  if (!authorize(req, res)) return;
  return proxyGet("/api/sessions", req, res);
};
