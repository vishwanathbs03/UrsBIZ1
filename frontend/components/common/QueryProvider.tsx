"use client";

import { useEffect, useState, type ReactNode } from "react";
import { QueryClientProvider } from "@tanstack/react-query";
import { createQueryClient } from "@/lib/query-client";
import { ToastProvider } from "@/components/ui/toast";

/**
 * Client-side provider that wires the shared QueryClient into the React tree.
 * Clears and cancels all cached queries on sign-out so no prior user's or
 * business's data can linger across sessions.
 */
export function QueryProvider({ children }: { children: ReactNode }) {
  const [client] = useState(() => createQueryClient());

  useEffect(() => {
    const onSignedOut = () => {
      void client.cancelQueries();
      client.clear();
    };
    window.addEventListener("ursbiz:signed-out", onSignedOut);
    return () => window.removeEventListener("ursbiz:signed-out", onSignedOut);
  }, [client]);

  return (
    <QueryClientProvider client={client}>
      <ToastProvider>{children}</ToastProvider>
    </QueryClientProvider>
  );
}
