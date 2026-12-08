import { NextRequest } from "next/server";
import { forwardToBackend } from "@/lib/backend-proxy";

export const dynamic = "force-dynamic";
export const maxDuration = 300;

async function handleProxy(
  request: NextRequest,
  context: { params: Promise<{ path: string[] }> },
) {
  const { path } = await context.params;
  const targetPath = `/api/${path.join("/")}`;
  return forwardToBackend(request, targetPath);
}

export const GET = handleProxy;
export const POST = handleProxy;
export const PUT = handleProxy;
export const PATCH = handleProxy;
export const DELETE = handleProxy;
export const OPTIONS = handleProxy;
export const HEAD = handleProxy;
