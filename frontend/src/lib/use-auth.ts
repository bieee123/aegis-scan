"use client";

import { useEffect, useState } from "react";
import { AUTH_EVENT, getStoredUser } from "@/lib/api";

/**
 * Reactive login state. `storeAuth` / `clearAuth` (lib/api.ts) dispatch
 * `AUTH_EVENT`, so the sidebar and landing page re-render on login/logout
 * without a full page reload. Always returns `false` on the server to avoid
 * hydration mismatches.
 */
export function useIsAuthed(): boolean {
  const [authed, setAuthed] = useState(false);

  useEffect(() => {
    const update = () => setAuthed(Boolean(getStoredUser()));
    update();
    window.addEventListener(AUTH_EVENT, update);
    return () => window.removeEventListener(AUTH_EVENT, update);
  }, []);

  return authed;
}
