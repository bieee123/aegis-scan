"use client";

import { useEffect, useState } from "react";
import { AUTH_EVENT, getStoredUser } from "@/lib/api";
import type { UserOut } from "@/lib/types";

export type AuthStatus = "loading" | "authed" | "guest";

/**
 * Reactive auth status. Starts as `"loading"` on both server and client to avoid hydration
 * mismatches. Flips to `"authed"` or `"guest"` in useEffect.
 */
export function useAuthStatus(): AuthStatus {
  const [status, setStatus] = useState<AuthStatus>("loading");

  useEffect(() => {
    const update = () => setStatus(Boolean(getStoredUser()) ? "authed" : "guest");
    update();
    window.addEventListener(AUTH_EVENT, update);
    return () => window.removeEventListener(AUTH_EVENT, update);
  }, []);

  return status;
}

export function useIsAuthed(): boolean {
  return useAuthStatus() === "authed";
}

/**
 * Reactive copy of the stored user. Starts as `null` on server and initial client render.
 */
export function useStoredUser(): UserOut | null {
  const [user, setUser] = useState<UserOut | null>(null);

  useEffect(() => {
    const update = () => setUser(getStoredUser());
    update();
    window.addEventListener(AUTH_EVENT, update);
    return () => window.removeEventListener(AUTH_EVENT, update);
  }, []);

  return user;
}
