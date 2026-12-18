import { useEffect } from "react";
import { useSearchParams } from "react-router-dom";
import { localISODate } from "./dates.js";

export function useTitle(title) {
  useEffect(() => {
    document.title = title ? `${title} — Streakline` : "Streakline";
  }, [title]);
}

export function useAsOf() {
  const [params, setParams] = useSearchParams();
  useEffect(() => {
    if (!params.get("as_of")) {
      const next = new URLSearchParams(params);
      next.set("as_of", localISODate());
      setParams(next, { replace: true });
    }
  }, [params, setParams]);
  return [params, setParams, params.get("as_of") || ""];
}
