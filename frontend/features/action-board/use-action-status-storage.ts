"use client";

import { useCallback, useEffect, useState } from "react";

/**
 * Persisted Kanban column status for an action card.
 * Only three values — any other value coming from a
 * legacy/corrupt localStorage entry is normalised back to
 * the default ("todo") so the UI never renders an unknown
 * column.
 */
export type ActionStatus = "todo" | "in_progress" | "completed";

export const ACTION_STATUS_VALUES: ActionStatus[] = [
  "todo",
  "in_progress",
  "completed",
];

const STATUS_LABELS: Record<ActionStatus, string> = {
  todo: "To Do",
  in_progress: "In Progress",
  completed: "Completed",
};

const STORAGE_KEY_PREFIX = "atlas-ai.action-board.statuses.v2";

function resolveStorageKey(businessId?: number | null): string {
  if (typeof window === "undefined") return `${STORAGE_KEY_PREFIX}.default`;
  const activeId =
    businessId ??
    (window as unknown as { __URSBIZ_ACTIVE_BUSINESS_ID__?: number | null }).__URSBIZ_ACTIVE_BUSINESS_ID__;
  return activeId != null ? `${STORAGE_KEY_PREFIX}.${activeId}` : `${STORAGE_KEY_PREFIX}.default`;
}

function isActionStatus(value: unknown): value is ActionStatus {
  return (
    typeof value === "string" &&
    (ACTION_STATUS_VALUES as string[]).includes(value)
  );
}

/**
 * Read the persisted status map. Returns an empty object if
 * localStorage is unavailable, the entry is missing, or the
 * JSON is corrupt. We never throw out of a reader — the UI
 * degrades gracefully to "all in To Do".
 */
function readAll(key: string): Record<string, ActionStatus> {
  if (typeof window === "undefined") return {};
  try {
    const raw = window.localStorage.getItem(key);
    if (!raw) return {};
    const parsed = JSON.parse(raw);
    if (!parsed || typeof parsed !== "object") return {};
    const out: Record<string, ActionStatus> = {};
    for (const [k, v] of Object.entries(parsed as Record<string, unknown>)) {
      if (isActionStatus(v)) {
        out[k] = v;
      }
    }
    return out;
  } catch {
    return {};
  }
}

function writeAll(key: string, map: Record<string, ActionStatus>): void {
  if (typeof window === "undefined") return;
  try {
    window.localStorage.setItem(key, JSON.stringify(map));
  } catch {
    // Storage may be full / disabled (private mode).
  }
}

export interface UseActionStatusStorageResult {
  /** Lookup the status for a single action id. Falls back to "todo". */
  getStatus: (actionId: string) => ActionStatus;
  /** Imperative setter for a single action id. */
  setStatus: (actionId: string, status: ActionStatus) => void;
  /** Imperative bulk setter — used when cards move between columns. */
  setMany: (updates: Record<string, ActionStatus>) => void;
  /** Reset every persisted status back to "todo". */
  clearAll: () => void;
  /** Stable accessor for the full map; useful for derived counts. */
  all: Record<string, ActionStatus>;
}

/**
 * Browser-only status persistence for the Action Board.
 *
 * Design notes:
 *  - One localStorage key (`atlas-ai.action-board.statuses.v1`)
 *    holding `Record<actionId, ActionStatus>`. Versioned so a
 *    future shape change can be migrated without collision.
 *  - All readers are defensive: missing key / corrupt JSON /
 *    non-browser environment all return "no statuses" rather
 *    than throw. The UI is the single source of truth for
 *    what an action is; storage is a cache.
 *  - The hook is `useState` driven so React re-renders when
 *    the map changes, but writes are coalesced — calling
 *    setStatus in a loop triggers exactly one re-render via
 *    a functional updater.
 */
export function useActionStatusStorage(businessId?: number | null): UseActionStatusStorageResult {
  const [storageKey, setStorageKey] = useState<string>(() => resolveStorageKey(businessId));
  const [map, setMap] = useState<Record<string, ActionStatus>>(() => {
    if (typeof window === "undefined") return {};
    return readAll(resolveStorageKey(businessId));
  });

  useEffect(() => {
    if (typeof window === "undefined") return;
    const nextKey = resolveStorageKey(businessId);
    setStorageKey(nextKey);
    setMap(readAll(nextKey));
  }, [businessId]);

  useEffect(() => {
    if (typeof window === "undefined") return;
    function onStorage(event: StorageEvent) {
      if (event.key !== storageKey) return;
      setMap(readAll(storageKey));
    }
    function onBusinessChanged(event: Event) {
      const detail = (event as CustomEvent<{ businessId?: number | null }>).detail;
      const nextKey = resolveStorageKey(detail?.businessId ?? null);
      setStorageKey(nextKey);
      setMap(readAll(nextKey));
    }
    window.addEventListener("storage", onStorage);
    window.addEventListener("ursbiz:business-changed", onBusinessChanged);
    return () => {
      window.removeEventListener("storage", onStorage);
      window.removeEventListener("ursbiz:business-changed", onBusinessChanged);
    };
  }, [storageKey]);

  const setStatus = useCallback((actionId: string, status: ActionStatus) => {
    setMap((prev) => {
      if (prev[actionId] === status) return prev;
      const next = { ...prev, [actionId]: status };
      writeAll(storageKey, next);
      return next;
    });
  }, [storageKey]);

  const setMany = useCallback((updates: Record<string, ActionStatus>) => {
    setMap((prev) => {
      let changed = false;
      const next = { ...prev };
      for (const [id, status] of Object.entries(updates)) {
        if (next[id] !== status) {
          next[id] = status;
          changed = true;
        }
      }
      if (!changed) return prev;
      writeAll(storageKey, next);
      return next;
    });
  }, [storageKey]);

  const clearAll = useCallback(() => {
    setMap(() => {
      try {
        if (typeof window !== "undefined") {
          window.localStorage.removeItem(storageKey);
        }
      } catch {
        // ignore
      }
      return {};
    });
  }, [storageKey]);

  const getStatus = useCallback(
    (actionId: string): ActionStatus => map[actionId] ?? "todo",
    [map],
  );

  return { getStatus, setStatus, setMany, clearAll, all: map };
}

export { STATUS_LABELS };
