"use client";

import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useState,
  type ReactNode,
} from "react";
import { getStoredUser, updateStoredUser } from "@/lib/api";
import type { LocaleCode } from "@/lib/types";
import { en, type I18nKey, type Messages } from "./en";
import { id } from "./id";
import { zh } from "./zh";

export type { I18nKey, Messages };
export { en, id, zh };

export const LOCALE_KEY = "aegisscan.locale";

const DICTIONARIES: Record<LocaleCode, Messages> = { en, id, zh };

type I18nContextValue = {
  locale: LocaleCode;
  setLocale: (locale: LocaleCode) => void;
  t: (key: I18nKey) => string;
};

const I18nContext = createContext<I18nContextValue | null>(null);

export function I18nProvider({ children }: { children: ReactNode }) {
  const [locale, setLocaleState] = useState<LocaleCode>("en");

  useEffect(() => {
    const stored = (getStoredUser()?.locale || window.localStorage.getItem(LOCALE_KEY)) as
      | LocaleCode
      | null;
    if (stored && DICTIONARIES[stored]) {
      // eslint-disable-next-line react-hooks/set-state-in-effect
      setLocaleState(stored);
    }
  }, []);

  const setLocale = useCallback((next: LocaleCode) => {
    setLocaleState(next);
    window.localStorage.setItem(LOCALE_KEY, next);
    updateStoredUser({ locale: next });
  }, []);

  const t = useCallback(
    (key: I18nKey) => DICTIONARIES[locale][key] ?? en[key] ?? key,
    [locale],
  );

  return (
    <I18nContext.Provider value={{ locale, setLocale, t }}>
      {children}
    </I18nContext.Provider>
  );
}

export function useI18n(): I18nContextValue {
  const ctx = useContext(I18nContext);
  if (!ctx) throw new Error("useI18n must be used within I18nProvider");
  return ctx;
}
