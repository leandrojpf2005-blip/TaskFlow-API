import { useEffect, useMemo, useState } from "react";
import { Bell, ChevronLeft, ChevronRight, Flame, Sparkles, UtensilsCrossed } from "lucide-react";
import { getStreak, type Streak } from "../api/stats";
import { useApp } from "../lib/appData";
import { useNav } from "../lib/nav";
import { useLang } from "../lib/langHooks";
import { useFmt } from "../lib/useFmt";
import { sumMacros, useDay } from "../lib/useDay";
import { addDays, parseDay, todayIso } from "../lib/dates";
import { mealLabel } from "../lib/mealNames";
import { EmptyState, ITile, PBar, Ring, SectionHead } from "../components/ui";
import { FoodSearch } from "./log/FoodSearch";
import { DayMeals, FoodCount } from "./meals/DayMeals";
import { Nutrition } from "./more/Nutrition";
import { MealsScreen } from "./more/Meals";
import { NotificationsSheet } from "./more/PickSheets";

export function Home() {
  const { t, lang } = useLang();
  const f = useFmt();
  const nav = useNav();
  const { user, profile, meals, date, setDate, version } = useApp();
  const { entries, byMeal } = useDay();
  const [streak, setStreak] = useState<Streak | null>(null);
  const [bellOpen, setBellOpen] = useState(false);

  const today = todayIso();

  useEffect(() => {
    let live = true;
    getStreak().then((s) => live && setStreak(s));
    return () => {
      live = false;
    };
  }, [version.diary, version.workouts]);

  const totals = useMemo(() => sumMacros(entries ?? []), [entries]);

  const goal = profile.target_calories ?? 0;
  const eaten = Math.round(totals.calories);
  const remaining = goal - eaten;
  const pct = goal > 0 ? Math.round((eaten / goal) * 100) : 0;
  const nextMeal = meals.find((m) => !(byMeal.get(m.id)?.length ?? 0));

  const hour = new Date().getHours();
  const greeting = hour < 12 ? t("home.goodMorning") : hour < 19 ? t("home.goodAfternoon") : t("home.goodEvening");

  // Seven-day strip: the selected day sits second from the right, with the
  // following day after it (dashed when it is still in the future).
  const anchor = date < today ? date : today;
  const strip = Array.from({ length: 7 }, (_, i) => addDays(anchor, i - 5));
  const sel = parseDay(date);
  const dayTitle =
    date === today ? t("common.today") : date === addDays(today, -1) ? t("common.yesterday") : f.date(sel, { weekday: "long" });
  const daySub = `${f.weekdayShort(sel)}, ${f.dayMonth(sel)}`;

  const openFood = (mealId?: number) =>
    nav.push(<FoodSearch mealId={mealId ?? nextMeal?.id ?? meals[0]?.id} />, "tabs");

  let insight: { text: string; coral?: boolean } | null = null;
  if (goal > 0) {
    if (eaten === 0) insight = { text: t("home.insight.start") };
    else if (eaten > goal) insight = { text: t("home.insight.over", { n: f.kcal(eaten - goal) }), coral: true };
    else if (pct >= 95) insight = { text: t("home.insight.done") };
    else if (nextMeal)
      insight = { text: t("home.insight.onTrackFor", { pct, meal: mealLabel(nextMeal.name, lang).toLowerCase() }) };
    else insight = { text: t("home.insight.onTrack", { pct }) };
  }

  const proteinLeft = (profile.target_protein_g ?? 0) - totals.protein;
  let tip: { title: string; hint: string } | null = null;
  if (goal > 0 && date === today && entries) {
    if (proteinLeft >= 10) tip = { title: t("home.tip.protein", { n: f.num(proteinLeft) }), hint: t("home.tip.proteinHint") };
    else if (remaining > 150) tip = { title: t("home.tip.kcal", { n: f.kcal(remaining) }), hint: t("home.tip.kcalHint") };
    else tip = { title: t("home.tip.done"), hint: t("home.tip.doneHint") };
  }

  return (
    <div className="page">
      <header className="home-head">
        <span className="avatar">{user.username.charAt(0)}</span>
        <div className="who">
          <small>{greeting}</small>
          <b>{user.username}</b>
        </div>
        {streak && streak.current > 0 && (
          <span className="streak" title={t("home.streakDays", { n: streak.current })}>
            <Flame />
            {streak.current}
          </span>
        )}
        <button className="round-btn" onClick={() => setBellOpen(true)} aria-label={t("more.notifications")}>
          <Bell />
        </button>
      </header>

      <section className="card datecard">
        <button className="nav" onClick={() => setDate(addDays(date, -1))} aria-label={t("common.previousDay")}>
          <ChevronLeft />
        </button>
        <div className="mid">
          <b>{dayTitle}</b>
          <small>{daySub}</small>
        </div>
        <button
          className="nav"
          onClick={() => setDate(addDays(date, 1))}
          disabled={date >= today}
          aria-label={t("common.nextDay")}
        >
          <ChevronRight />
        </button>
      </section>

      <div className="daystrip">
        {strip.map((d) => {
          const dd = parseDay(d);
          const future = d > today;
          return (
            <button
              key={d}
              className={`${d === date ? "on" : ""}${future ? " future" : ""}`}
              onClick={() => !future && setDate(d)}
              disabled={future}
              aria-pressed={d === date}
              aria-label={f.date(dd, { weekday: "long", day: "numeric", month: "long" })}
            >
              {f.date(dd, { weekday: "narrow" })}
              <b className="tnum">{dd.getDate()}</b>
            </button>
          );
        })}
      </div>

      <section className="card">
        <div className="card-row">
          <span className="card-title">{t("home.dailyCalories")}</span>
          <button className="link" onClick={() => nav.push(<Nutrition />)}>
            {t("home.editGoal")}
          </button>
        </div>

        {goal === 0 ? (
          <EmptyState icon={Sparkles} title={t("home.noGoal")} />
        ) : (
          <div className="cal-body">
            <Ring value={eaten} max={goal} size={164} stroke={16}>
              <small>{remaining >= 0 ? t("home.remaining") : t("home.over")}</small>
              <b className="tnum">{entries ? f.kcal(Math.abs(remaining)) : "…"}</b>
              <small>{remaining >= 0 ? t("home.kcalLeft") : t("home.kcalOver")}</small>
            </Ring>
            <div className="cal-side">
              <div className="legend-tile">
                <span className="sw">
                  <i />
                </span>
                <div>
                  <small>{t("home.eaten")}</small>
                  <b className="tnum">
                    {f.kcal(eaten)}
                    <small>kcal</small>
                  </b>
                </div>
              </div>
              <div className="legend-tile">
                <span className="sw grey">
                  <i />
                </span>
                <div>
                  <small>{t("home.dailyGoal")}</small>
                  <b className="tnum">
                    {f.kcal(goal)}
                    <small>kcal</small>
                  </b>
                </div>
              </div>
              {insight && <div className={`insight-box${insight.coral ? " coral" : ""}`}>{insight.text}</div>}
            </div>
          </div>
        )}
      </section>

      <SectionHead
        title={t("home.macros")}
        action={
          <button className="link" onClick={() => nav.push(<Nutrition />)}>
            {t("home.details")}
          </button>
        }
      />
      <div className="mcards">
        <MacroCard name={t("home.protein")} value={totals.protein} target={profile.target_protein_g ?? 0} color="var(--p)" track="var(--p-soft)" />
        <MacroCard name={t("home.carbs")} value={totals.carbs} target={profile.target_carbs_g ?? 0} color="var(--c)" track="var(--c-soft)" />
        <MacroCard name={t("home.fat")} value={totals.fat} target={profile.target_fat_g ?? 0} color="var(--f)" track="var(--f-soft)" />
      </div>

      <SectionHead title={t("home.meals")} />
      {meals.length === 0 ? (
        <EmptyState
          icon={UtensilsCrossed}
          title={t("home.noMeals")}
          action={
            <button className="btn btn-primary" onClick={() => nav.push(<MealsScreen />)}>
              {t("home.setupMeals")}
            </button>
          }
        />
      ) : (
        <button className="card meal-row" onClick={() => nav.push(<DayMeals />, "tabs")}>
          <span className="meal-top">
            <ITile icon={UtensilsCrossed} />
            <span className="grow">
              <b>{t("dayMeals.open")}</b>
              <small>{entries ? <FoodCount n={entries.length} /> : "…"}</small>
            </span>
            <ChevronRight />
          </span>
        </button>
      )}

      {tip && (
        <button className="tipcard" onClick={() => openFood()}>
          <span className="itile glass">
            <Sparkles />
          </span>
          <div className="grow">
            <b>{tip.title}</b>
            <small>{tip.hint}</small>
          </div>
          <ChevronRight />
        </button>
      )}

      {bellOpen && <NotificationsSheet onClose={() => setBellOpen(false)} />}
    </div>
  );
}

function MacroCard({
  name,
  value,
  target,
  color,
  track,
}: {
  name: string;
  value: number;
  target: number;
  color: string;
  track: string;
}) {
  const { t } = useLang();
  const f = useFmt();
  const left = target - value;
  return (
    <div className="mcard">
      <div className="name">
        <i className="mdot" style={{ background: color }} />
        {name}
      </div>
      <div className="val tnum">
        {f.num(value)}
        <small>/{f.num(target)}g</small>
      </div>
      <PBar value={value} max={target} thin color={color} track={track} />
      <div className="left">{left >= 0 ? t("home.gLeft", { n: f.num(left) }) : t("home.gOver", { n: f.num(-left) })}</div>
    </div>
  );
}
