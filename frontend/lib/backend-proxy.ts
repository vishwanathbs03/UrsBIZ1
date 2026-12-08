import { NextRequest, NextResponse } from "next/server";

const HOP_BY_HOP_REQUEST_HEADERS = new Set([
  "connection",
  "keep-alive",
  "proxy-authenticate",
  "proxy-authorization",
  "te",
  "trailer",
  "transfer-encoding",
  "upgrade",
  "host",
  "content-length",
]);

const STRIP_RESPONSE_HEADERS = new Set([
  "connection",
  "keep-alive",
  "proxy-authenticate",
  "proxy-authorization",
  "te",
  "trailer",
  "transfer-encoding",
  "upgrade",
  "content-encoding",
  "content-length",
]);

const NULL_BODY_STATUSES = new Set([204, 205, 304]);

function resolveBackendOrigin(): string | null {
  const boundUrl = process.env.BACKEND_URL?.trim();
  if (boundUrl) {
    return boundUrl.replace(/\/+$/, "");
  }

  // Only allow explicit/local fallback outside production so production
  // deployments fail closed if the internal service binding is missing.
  if (process.env.NODE_ENV !== "production") {
    const devUrl =
      process.env.NEXT_PUBLIC_API_URL?.trim() ||
      process.env.NEXT_PUBLIC_API_BASE_URL?.trim() ||
      "http://127.0.0.1:8001";
    return devUrl.replace(/\/api\/v1\/?$/, "").replace(/\/+$/, "");
  }

  return null;
}

function copySetCookies(upstreamHeaders: Headers, targetHeaders: Headers): void {
  const getSetCookie = (
    upstreamHeaders as Headers & { getSetCookie?: () => string[] }
  ).getSetCookie;

  if (typeof getSetCookie === "function") {
    for (const cookie of getSetCookie.call(upstreamHeaders)) {
      targetHeaders.append("set-cookie", cookie);
    }
    return;
  }

  const single = upstreamHeaders.get("set-cookie");
  if (single) {
    targetHeaders.set("set-cookie", single);
  }
}

/**
 * Forward an incoming Next.js App Router request to the internal FastAPI
 * backend service using Vercel's injected `BACKEND_URL` service binding.
 */
export async function forwardToBackend(
  request: NextRequest,
  targetPath: string,
): Promise<NextResponse> {
  const origin = resolveBackendOrigin();
  if (!origin) {
    return NextResponse.json(
      { detail: "Backend service binding is not configured." },
      { status: 503 },
    );
  }

  const cleanPath = targetPath.startsWith("/") ? targetPath : `/${targetPath}`;
  const targetUrl = new URL(`${cleanPath}${request.nextUrl.search}`, origin);

  const upstreamHeaders = new Headers();
  request.headers.forEach((value, key) => {
    if (!HOP_BY_HOP_REQUEST_HEADERS.has(key.toLowerCase())) {
      upstreamHeaders.set(key, value);
    }
  });
  // Request uncompressed upstream payload so Node fetch does not leave
  // mismatched Content-Encoding headers on decompressed streams.
  upstreamHeaders.set("accept-encoding", "identity");

  if (!upstreamHeaders.has("x-forwarded-host") && request.headers.get("host")) {
    upstreamHeaders.set("x-forwarded-host", request.headers.get("host") as string);
  }
  if (!upstreamHeaders.has("x-forwarded-proto")) {
    upstreamHeaders.set(
      "x-forwarded-proto",
      request.nextUrl.protocol.replace(/:$/, "") || "https",
    );
  }

  let body: ArrayBuffer | undefined;
  if (request.method !== "GET" && request.method !== "HEAD") {
    const buffer = await request.arrayBuffer();
    if (buffer.byteLength > 0) {
      body = buffer;
    }
  }

  let upstreamRes: Response;
  try {
    upstreamRes = await fetch(targetUrl, {
      method: request.method,
      headers: upstreamHeaders,
      body,
      redirect: "manual",
      cache: "no-store",
    });
  } catch {
    return NextResponse.json(
      { detail: "Backend service is temporarily unreachable." },
      { status: 502 },
    );
  }

  const responseHeaders = new Headers();
  upstreamRes.headers.forEach((value, key) => {
    const lower = key.toLowerCase();
    if (lower === "set-cookie" || STRIP_RESPONSE_HEADERS.has(lower)) {
      return;
    }
    responseHeaders.set(key, value);
  });
  copySetCookies(upstreamRes.headers, responseHeaders);

  if (NULL_BODY_STATUSES.has(upstreamRes.status)) {
    return new NextResponse(null, {
      status: upstreamRes.status,
      statusText: upstreamRes.statusText,
      headers: responseHeaders,
    });
  }

  const resBuffer = await upstreamRes.arrayBuffer();
  return new NextResponse(resBuffer, {
    status: upstreamRes.status,
    statusText: upstreamRes.statusText,
    headers: responseHeaders,
  });
}
