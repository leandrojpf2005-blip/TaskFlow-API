import { useEffect, useMemo, useState } from "react";
import { getDay } from "../api/macros";
import { useApp } from "./appData";
import type { Macros } from "../types/loggable";
import type { FoodEntry } from "../types/macros";

export function sumMacros(entries: FoodEntry[]): Macros {
  const sum = { calories: 0, protein: 0, carbs: 0, fat: 0 };
  for (const e of entries) {
    sum.calories += e.calories ?? 0;
    sum.protein += Number(e.protein ?? 0);
    sum.carbs += Number(e.carbs ?? 0);
    sum.fat += Number(e.fat ?? 0);
  }
  return sum;
}

/** The selected diary day. `entries` is null while loading; it reloads after every diary change. */
export function useDay() {
  const { date, version } = useApp();
  // Keyed by what was fetched, so a stale day never shows under a new date.
  const [loaded, setLoaded] = useState<{ key: string; entries: FoodEntry[] } | null>(null);
  const dayKey = `${date}|${version.diary}`;
  const entries = loaded?.key === dayKey ? loaded.entries : null;

  useEffect(() => {
    let live = true;
    getDay(date)
      .then((e) => live && setLoaded({ key: dayKey, entries: e }))
      .catch(() => live && setLoaded({ key: dayKey, entries: [] }));
    return () => {
      live = false;
    };
  }, [date, dayKey]);

  const byMeal = useMemo(() => {
    const m = new Map<number, FoodEntry[]>();
    for (const e of entries ?? []) m.set(e.meal_id, [...(m.get(e.meal_id) ?? []), e]);
    return m;
  }, [entries]);

  return { entries, byMeal };
}
