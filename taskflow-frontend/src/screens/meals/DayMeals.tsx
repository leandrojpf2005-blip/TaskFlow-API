import { useState } from "react";
import { ArrowLeft, ChevronRight, Plus } from "lucide-react";
import { useApp } from "../../lib/appData";
import { useNav } from "../../lib/nav";
import { useLang } from "../../lib/langHooks";
import { useFmt } from "../../lib/useFmt";
import { sumMacros, useDay } from "../../lib/useDay";
import { mealLabel } from "../../lib/mealNames";
import { parseDay, todayIso } from "../../lib/dates";
import { LetterBadge, MacroDots, SectionHead } from "../../components/ui";
import { EntrySheet } from "../log/EntrySheet";
import { FoodSearch } from "../log/FoodSearch";
import type { Macros } from "../../types/loggable";
import type { FoodEntry } from "../../types/macros";

/** "Post-Workout" -> "PW", "Lunch" -> "L". */
const initials = (name: string) =>
  name
    .split(/[\s-]+/)
    .filter(Boolean)
    .slice(0, 2)
    .map((w) => w.charAt(0))
    .join("");

/** Every meal of the selected day with its totals. Tapping one opens its foods. */
export function DayMeals() {
  const { t, lang } = useLang();
  const f = useFmt();
  const nav = useNav();
  const { meals, date } = useApp();
  const { entries, byMeal } = useDay();
  const day = parseDay(date);

  return (
    <div className="page">
      <BackPill label={t("tab.home")} />
      <div className="tab-head">
        <div>
          <h1>{t("home.meals")}</h1>
          <p>{date === todayIso() ? t("dayMeals.subtitle") : `${f.weekdayShort(day)}, ${f.dayMonth(day)}`}</p>
        </div>
      </div>
      {meals.map((meal) => {
        const items = byMeal.get(meal.id) ?? [];
        const label = mealLabel(meal.name, lang);
        return (
          <button className="card meal-row" key={meal.id} onClick={() => nav.push(<MealPage mealId={meal.id} />, "tabs", true)}>
            <span className="meal-top">
              <LetterBadge text={initials(label)} tone="green" whole />
              <span className="grow">
                <b>{label}</b>
                <small>{entries ? <FoodCount n={items.length} /> : "…"}</small>
              </span>
              <ChevronRight />
            </span>
            <Totals totals={sumMacros(items)} />
          </button>
        );
      })}
    </div>
  );
}

/** One meal of the selected day: its totals and foods. */
export function MealPage({ mealId }: { mealId: number }) {
  const { t, lang } = useLang();
  const f = useFmt();
  const nav = useNav();
  const { meals } = useApp();
  const { entries, byMeal } = useDay();
  const [editing, setEditing] = useState<FoodEntry | null>(null);

  const meal = meals.find((m) => m.id === mealId);
  const items = byMeal.get(mealId) ?? [];
  const totals = sumMacros(items);
  const target = meal?.target_calories ?? 0;

  return (
    <div className="page">
      <BackPill label={t("home.meals")} />
      <div className="tab-head meal-head">
        <div>
          <h1>{meal ? mealLabel(meal.name, lang) : ""}</h1>
          <p>{entries ? <FoodCount n={items.length} /> : "…"}</p>
        </div>
        <button className="pill-btn" onClick={() => nav.push(<FoodSearch mealId={mealId} />, "tabs")}>
          <Plus />
          {t("home.addFood")}
        </button>
      </div>

      <section className="card meal-row">
        <span className="card-row">
          <span className="card-title">{t("dayMeals.totals")}</span>
          {target > 0 && <KcalChip value={totals.calories} target={target} />}
        </span>
        <Totals totals={totals} hideCalories={target > 0} />
      </section>

      <SectionHead title={t("dayMeals.foods")} />
      {entries && items.length === 0 && <div className="meal-empty">{t("dayMeals.empty")}</div>}
      {items.length > 0 && (
        <section className="card">
          <ul className="entries">
            {items.map((e) => (
              <li key={e.id}>
                <button className="entry" onClick={() => setEditing(e)}>
                  <LetterBadge text={e.food_name} />
                  <div className="grow">
                    <b>{e.food_name}</b>
                    <MacroDots protein={Number(e.protein ?? 0)} carbs={Number(e.carbs ?? 0)} fat={Number(e.fat ?? 0)} fmt={(n) => f.num(n, 1)} />
                  </div>
                  <div className="kcal-col">
                    <b className="tnum">{f.kcal(e.calories ?? 0)}</b>
                    <small>kcal</small>
                  </div>
                </button>
              </li>
            ))}
          </ul>
        </section>
      )}

      {editing && <EntrySheet entry={editing} onClose={() => setEditing(null)} />}
    </div>
  );
}

function BackPill({ label }: { label: string }) {
  const nav = useNav();
  return (
    <button className="pill-btn" onClick={nav.pop}>
      <ArrowLeft />
      {label}
    </button>
  );
}

export function FoodCount({ n }: { n: number }) {
  const { t } = useLang();
  return <>{n === 0 ? t("dayMeals.none") : n === 1 ? t("dayMeals.one") : t("dayMeals.many", { n })}</>;
}

/** Macros on the left, calories on the right. */
function Totals({ totals, hideCalories }: { totals: Macros; hideCalories?: boolean }) {
  const { t } = useLang();
  const f = useFmt();
  const letter = (name: string) => (
    <>
      g <em>{name.charAt(0)}</em>
    </>
  );
  return (
    <span className="meal-totals">
      <MacroDots
        protein={totals.protein}
        carbs={totals.carbs}
        fat={totals.fat}
        suffix={[letter(t("home.protein")), letter(t("home.carbs")), letter(t("home.fat"))]}
        fmt={(n) => f.num(n, 1)}
      />
      {!hideCalories && <KcalChip value={totals.calories} />}
    </span>
  );
}

function KcalChip({ value, target }: { value: number; target?: number }) {
  const f = useFmt();
  return (
    <span className="kcal-chip tnum">
      <b>{f.kcal(value)}</b>
      {target ? ` / ${f.kcal(target)}` : ""} kcal
    </span>
  );
}
