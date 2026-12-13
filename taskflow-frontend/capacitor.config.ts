import type { CapacitorConfig } from "@capacitor/cli";

// The Android app opens the live web app, so merging to main also updates the
// phone. Only changes inside android/ need a new APK.
// Set UPLIFT_APP_URL when running "npx cap sync"; without it the app uses the
// files in dist/.
const url = process.env.UPLIFT_APP_URL;

const config: CapacitorConfig = {
  appId: "com.uplift.tracker",
  appName: "Uplift",
  webDir: "dist",
  server: url ? { url, errorPath: "offline.html" } : undefined,
};

export default config;
