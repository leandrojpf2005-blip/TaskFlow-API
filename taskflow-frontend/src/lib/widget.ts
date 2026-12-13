import { Capacitor } from "@capacitor/core";
import { Preferences } from "@capacitor/preferences";
import { API_BASE_URL, getRememberedToken } from "../api/client";
import type { Lang, Translate } from "./i18n";

/**
 * Hand the Android home-screen widget what it needs to load today's numbers:
 * the API address, the login and the translated labels. Does nothing in a
 * browser. The widget reads this in MacroWidget.java.
 */
export async function syncWidget(lang: Lang, t: Translate) {
  if (!Capacitor.isNativePlatform()) return;
  const token = getRememberedToken();
  try {
    if (!token) return await Preferences.remove({ key: "widget" });
    await Preferences.set({
      key: "widget",
      value: JSON.stringify({
        apiUrl: new URL(API_BASE_URL, window.location.origin).href,
        token,
        lang,
        left: t("widget.left"),
        over: t("home.over"),
        protein: t("home.protein"),
        carbs: t("home.carbs"),
        fat: t("home.fat"),
      }),
    });
  } catch {
    /* the widget keeps its last settings */
  }
}
