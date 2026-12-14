/* eslint-disable react-refresh/only-export-components */
import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useLayoutEffect,
  useMemo,
  useRef,
  useState,
  type ReactNode,
} from "react";

// A small screen stack on top of the four tabs. Pushed screens stay mounted
// underneath the top one (hidden), so going back keeps search terms, scroll
// position and half-filled forms exactly as they were.

export type Chrome = "tabs" | "full";
export type Tab = "workouts" | "home" | "progress" | "more";

export interface NavEntry {
  id: number;
  node: ReactNode;
  /** "tabs" keeps the bottom bar visible (the Log flow); "full" hides it. */
  chrome: Chrome;
  /** Logging a food that started above this screen ends back on it. */
  home?: boolean;
}

interface NavValue {
  tab: Tab;
  /** Switch tab and close anything stacked on top. */
  goTab: (t: Tab) => void;
  stack: NavEntry[];
  push: (node: ReactNode, chrome?: Chrome, home?: boolean) => void;
  replace: (node: ReactNode, chrome?: Chrome) => void;
  pop: () => void;
  popToRoot: () => void;
  /** A food was logged: back to the meal it was started from, else the Home tab. */
  logged: () => void;
}

const Ctx = createContext<NavValue | null>(null);

let nextId = 1;

export function NavProvider({ children }: { children: ReactNode }) {
  const [tab, setTab] = useState<Tab>("home");
  const [stack, setStack] = useState<NavEntry[]>([]);
  // Scroll offset of each layer, restored when the layer above it closes.
  const scrolls = useRef<number[]>([]);
  const pendingScroll = useRef<number | null>(null);
  const stackRef = useRef<NavEntry[]>([]);
  const depth = useRef(0);
  const going = useRef(false);

  const syncHistory = useCallback(() => {
    if (going.current) return;
    const want = stackRef.current.length;
    if (want > depth.current) {
      for (let d = depth.current + 1; d <= want; d++) history.pushState({ navDepth: d }, "");
      depth.current = want;
    } else if (want < depth.current) {
      going.current = true;
      history.go(want - depth.current);
    }
  }, []);

  useEffect(() => {
    history.replaceState({ navDepth: 0 }, "");
    // We put the scroll back ourselves; the browser would jump to the top after us.
    history.scrollRestoration = "manual";
    const onPopState = (e: PopStateEvent) => {
      const d = typeof e.state?.navDepth === "number" ? e.state.navDepth : 0;
      depth.current = d;
      if (going.current) {
        going.current = false;
        syncHistory();
        return;
      }
      const open = stackRef.current.length;
      if (d < open) {
        pendingScroll.current = scrolls.current[d] ?? 0;
        scrolls.current = scrolls.current.slice(0, d);
        setStack((s) => s.slice(0, d));
      } else if (d > open) {
        going.current = true;
        history.go(open - d);
      }
    };
    window.addEventListener("popstate", onPopState);
    return () => window.removeEventListener("popstate", onPopState);
  }, [syncHistory]);

  useEffect(() => {
    stackRef.current = stack;
    syncHistory();
  }, [stack, syncHistory]);

  const push = useCallback((node: ReactNode, chrome: Chrome = "full", home = false) => {
    scrolls.current.push(window.scrollY);
    pendingScroll.current = 0;
    setStack((s) => [...s, { id: nextId++, node, chrome, home }]);
  }, []);

  const replace = useCallback((node: ReactNode, chrome: Chrome = "full") => {
    pendingScroll.current = 0;
    setStack((s) => [...s.slice(0, -1), { id: nextId++, node, chrome }]);
  }, []);

  const pop = useCallback(() => {
    pendingScroll.current = scrolls.current.pop() ?? 0;
    setStack((s) => s.slice(0, -1));
  }, []);

  const popToRoot = useCallback(() => {
    pendingScroll.current = scrolls.current[0] ?? 0;
    scrolls.current = [];
    setStack([]);
  }, []);

  const goTab = useCallback((t: Tab) => {
    scrolls.current = [];
    pendingScroll.current = 0;
    setStack([]);
    setTab(t);
  }, []);

  const logged = useCallback(() => {
    const at = stackRef.current.findLastIndex((e) => e.home);
    if (at < 0) return goTab("home");
    pendingScroll.current = scrolls.current[at + 1] ?? 0;
    scrolls.current = scrolls.current.slice(0, at + 1);
    setStack((s) => s.slice(0, at + 1));
  }, [goTab]);

  useLayoutEffect(() => {
    if (pendingScroll.current !== null) {
      window.scrollTo(0, pendingScroll.current);
      pendingScroll.current = null;
    }
  }, [stack, tab]);

  const value = useMemo(
    () => ({ tab, goTab, stack, push, replace, pop, popToRoot, logged }),
    [tab, goTab, stack, push, replace, pop, popToRoot, logged],
  );
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}

export function useNav(): NavValue {
  const v = useContext(Ctx);
  if (!v) throw new Error("useNav must be used inside <NavProvider>");
  return v;
}
