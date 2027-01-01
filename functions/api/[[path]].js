// Production Cloudflare Pages proxy. The staging project keeps its own staging API origin.
const API_ORIGIN = "https://horticulture-master-bot-7.onrender.com";

export async function onRequest({ request, env }) {
  const incoming = new URL(request.url);
  if (!incoming.pathname.startsWith("/api/")) {
    return new Response("Not found", { status: 404 });
  }
  if (!["GET", "POST", "OPTIONS"].includes(request.method)) {
    return new Response(JSON.stringify({ error: "method_not_allowed" }), {
      status: 405,
      headers: { "Content-Type": "application/json", "Cache-Control": "no-store" },
    });
  }
  if (request.method === "OPTIONS") {
    return new Response(null, {
      status: 204,
      headers: { "Allow": "GET, POST, OPTIONS", "Cache-Control": "no-store" },
    });
  }

  const apiOrigin = String(env?.MINIAPP_API_ORIGIN || API_ORIGIN).trim().replace(/\\/+$/, "");
  const upstreamUrl = new URL(incoming.pathname + incoming.search, apiOrigin);
  const headers = new Headers(request.headers);
  headers.delete("host");
  headers.delete("content-length");

  try {
    const body = request.method === "GET" ? undefined : await request.arrayBuffer();
    const upstreamRequest = new Request(upstreamUrl, {
      method: request.method,
      headers,
      body,
      redirect: "manual",
    });
    const upstream = await fetch(upstreamRequest);
    const responseHeaders = new Headers(upstream.headers);
    responseHeaders.set("Cache-Control", "no-store");
    responseHeaders.delete("Access-Control-Allow-Origin");
    responseHeaders.delete("Access-Control-Allow-Credentials");
    return new Response(upstream.body, {
      status: upstream.status,
      statusText: upstream.statusText,
      headers: responseHeaders,
    });
  } catch {
    return new Response(JSON.stringify({
      error: "api_unavailable",
      message: "The discussion service could not be reached. Tap Retry to reconnect.",
    }), {
      status: 502,
      headers: { "Content-Type": "application/json; charset=utf-8", "Cache-Control": "no-store" },
    });
  }
}
