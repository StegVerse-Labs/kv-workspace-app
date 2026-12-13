import { useEffect, useRef, useState } from "react";
import * as Menu from "@radix-ui/react-dropdown-menu";
import {
  Archive,
  ChevronLeft,
  ChevronRight,
  ChevronsUpDown,
  Eye,
  Globe,
  MessageSquare,
  Pin,
  PinOff,
  Settings,
  ShoppingBag,
  Sparkles,
  Star,
  Waypoints,
  type LucideIcon,
} from "lucide-react";
import { readAssistantOption, useKv } from "@/lib/kv/store";
import {
  CONTAINER_META,
  DECK,
  DECK_META,
  phraseFor,
  type DeckAppId,
} from "@/lib/kv/types";
import { AssistantChat, AssistantScreen } from "@/components/workspace/assistant";
import { BrowserScreen, CommsScreen, FavsScreen, SettingsScreen, StoreScreen, WorkspaceScreen } from "@/components/workspace/other";
import { MyKVScreen } from "@/components/workspace/mykv";
import { ProjectionsScreen } from "@/components/workspace/projections";
import { Button } from "@/components/workspace/ui";

const ICONS: Record<DeckAppId, LucideIcon> = {
  favs: Star,
  mykv: Archive,
  stegva: Sparkles,
  projections: Eye,
  comms: MessageSquare,
  workspace: Waypoints,
  stegbrowser: Globe,
  store: ShoppingBag,
  shared: Settings,
};

export function HomeScreen() {
  const handle = useKv((s) => s.handle);
  const kvId = useKv((s) => s.kvId);
  const available = useKv((s) => s.available);
  const roles = useKv((s) => s.roles);
  const openApp = useKv((s) => s.openApp);
  const setOpenApp = useKv((s) => s.setOpenApp);
  const switchKV = useKv((s) => s.switchKV);
  const signOut = useKv((s) => s.signOut);
  const favs = useKv((s) => s.favs);
  const toggleFav = useKv((s) => s.toggleFav);
  const assistantNewCount = useKv((s) => s.assistantNewCount);
  const role = kvId ? roles[kvId] : undefined;

  const scroller = useRef<HTMLDivElement>(null);
  const [page, setPage] = useState(0);
  const [chrome, setChrome] = useState(true);
  const [sheet, setSheet] = useState<string | null>(null);
  const hideTimer = useRef<number | null>(null);
  const option = readAssistantOption(kvId);
  const assistantVisible = openApp !== "stegva" && option !== "Off";

  useEffect(() => {
    function onKey(event: KeyboardEvent) {
      const target = event.target as HTMLElement | null;
      if (
        target &&
        (target.tagName === "INPUT" ||
          target.tagName === "TEXTAREA" ||
          target.tagName === "SELECT" ||
          target.isContentEditable)
      ) {
        return;
      }
      if (openApp) return;
      if (event.key === "ArrowRight") go(page + 1);
      if (event.key === "ArrowLeft") go(page - 1);
    }
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [page, openApp]);

  function go(next: number) {
    const index = Math.max(0, Math.min(DECK.length - 1, next));
    const node = scroller.current;
    if (!node) return;
    node.scrollTo({ left: index * node.clientWidth, behavior: "smooth" });
    setPage(index);
  }

  function onScroll() {
    const node = scroller.current;
    if (!node || node.clientWidth === 0) return;
    const index = Math.round(node.scrollLeft / node.clientWidth);
    if (index !== page) setPage(index);
    setChrome(false);
    if (hideTimer.current) window.clearTimeout(hideTimer.current);
    hideTimer.current = window.setTimeout(() => setChrome(true), 800);
  }

  const title = openApp ? DECK_META[openApp].title : DECK_META[DECK[page]].title;
  const location = phraseFor(openApp ?? DECK[page]);

  return (
    <div className="relative mx-auto flex h-dvh max-h-dvh w-full max-w-md flex-col overflow-hidden bg-bg">
      <div className="h-0.5 shrink-0 bg-brass" />
      <header
        className={`shrink-0 overflow-hidden px-4 transition-all duration-200 ${chrome ? "py-3" : "h-0 py-0 opacity-0"}`}
      >
        <p className="font-serif text-2xl leading-tight">Welcome @{handle}</p>
        <div className="mt-1 flex items-baseline gap-3">
          <Menu.Root>
            <Menu.Trigger className="inline-flex min-h-11 items-center gap-1 text-sm text-muted">
              <span className="max-w-48 truncate">{kvId}</span>
              <ChevronsUpDown className="size-3.5" />
            </Menu.Trigger>
            <Menu.Portal>
              <Menu.Content
                className="z-40 max-h-80 w-72 overflow-auto rounded-xl border border-line bg-raised p-1 shadow-xl"
                sideOffset={6}
              >
                {available.map((kv) => (
                  <Menu.Item
                    key={kv.kv_id}
                    disabled={!kv.storage_connected || kv.kv_id === kvId}
                    onSelect={() => switchKV(kv)}
                    className="flex cursor-pointer flex-col rounded-lg px-3 py-2 text-sm outline-none data-[disabled]:opacity-40 data-[highlighted]:bg-surface"
                  >
                    <span>
                      {kv.kv_id}
                      {kv.kv_id === kvId ? " · open" : ""}
                    </span>
                    <span className="text-xs text-muted">
                      {kv.kv_class}
                      {roles[kv.kv_id] ? ` · ${roles[kv.kv_id]}` : ""}
                    </span>
                  </Menu.Item>
                ))}
                <Menu.Separator className="my-1 h-px bg-line" />
                <Menu.Item
                  onSelect={() => signOut()}
                  className="cursor-pointer rounded-lg px-3 py-2 text-sm text-bad outline-none data-[highlighted]:bg-surface"
                >
                  Enter a different name
                </Menu.Item>
              </Menu.Content>
            </Menu.Portal>
          </Menu.Root>
          <span className="ml-auto text-sm font-medium text-fg">{role}</span>
        </div>
      </header>

      <div className="flex min-h-0 flex-1 flex-col">
        {openApp ? (
          <AppBody app={openApp} />
        ) : (
          <div
            ref={scroller}
            onScroll={onScroll}
            className="deck-scroll flex h-full snap-x snap-mandatory overflow-x-auto"
          >
            {DECK.map((app, index) => (
              <div key={app} className="h-full w-full shrink-0 snap-center p-3">
                <Card
                  app={app}
                  index={index}
                  pinned={favs.includes(app)}
                  reports={app === "stegva" ? assistantNewCount : 0}
                  onOpen={() => setOpenApp(app)}
                  onPin={() => toggleFav(app)}
                />
              </div>
            ))}
          </div>
        )}
      </div>

      <footer
        className={`flex shrink-0 items-center gap-3 border-t border-line px-4 transition-all duration-200 ${chrome ? "py-2" : "h-0 overflow-hidden border-transparent py-0 opacity-0"}`}
      >
        <Button
          variant="ghost"
          className="px-2"
          disabled={openApp === null}
          onClick={() => setOpenApp(null)}
        >
          {openApp ? "Minimize" : "Deck"}
        </Button>
        {!openApp ? (
          <div className="flex items-center gap-1">
            <button
              type="button"
              aria-label="Previous card"
              className="inline-flex size-11 items-center justify-center text-muted"
              onClick={() => go(page - 1)}
            >
              <ChevronLeft className="size-4" />
            </button>
            <button
              type="button"
              aria-label="Next card"
              className="inline-flex size-11 items-center justify-center text-muted"
              onClick={() => go(page + 1)}
            >
              <ChevronRight className="size-4" />
            </button>
          </div>
        ) : null}
        <p className="ml-auto truncate text-sm text-muted">{title}</p>
        {assistantVisible ? (
          <button
            type="button"
            aria-label="Ask the KV Assistant"
            onClick={() => setSheet(location)}
            className="inline-flex size-11 shrink-0 items-center justify-center rounded-full bg-brass text-ink"
          >
            <MessageSquare className="size-5" />
          </button>
        ) : null}
      </footer>

      {sheet ? (
        <div className="absolute inset-0 z-30 flex flex-col bg-bg">
          <div className="flex items-center justify-between border-b border-line px-4 py-2">
            <p className="font-serif text-lg">KV Assistant</p>
            <Button variant="ghost" onClick={() => setSheet(null)}>
              Done
            </Button>
          </div>
          <AssistantChat greeting={`Can I help you with ${sheet}?`} />
        </div>
      ) : null}
    </div>
  );
}

function Card({
  app,
  index,
  pinned,
  reports,
  onOpen,
  onPin,
}: {
  app: DeckAppId;
  index: number;
  pinned: boolean;
  reports: number;
  onOpen: () => void;
  onPin: () => void;
}) {
  const meta = DECK_META[app];
  const Icon = ICONS[app];
  const pinnable = !meta.fixed && app !== "favs";
  return (
    <article className="flex h-full flex-col rounded-3xl border border-line bg-surface p-6">
      <div className="flex items-start justify-between">
        <span className="font-serif text-sm text-faint">
          {String(index + 1).padStart(2, "0")}
        </span>
        {pinnable ? (
          <button
            type="button"
            aria-label={pinned ? "Unpin from Favs" : "Pin to Favs"}
            onClick={onPin}
            className="inline-flex size-11 items-center justify-center rounded-full text-brass"
          >
            {pinned ? <PinOff className="size-4" /> : <Pin className="size-4" />}
          </button>
        ) : (
          <span className="size-11" />
        )}
      </div>
      <div className="flex flex-1 flex-col items-start justify-center gap-4">
        <span className="inline-flex size-16 items-center justify-center rounded-2xl border border-line bg-raised text-brass">
          <Icon className="size-7" />
        </span>
        <h2 className="font-serif text-4xl leading-none">{meta.title}</h2>
        <div className="h-px w-12 bg-brass" />
        <p className="max-w-xs text-base text-muted">{meta.blurb}</p>
        {reports > 0 ? (
          <p className="rounded-full bg-raised px-3 py-1 text-sm font-medium text-brass">
            {reports} new report{reports === 1 ? "" : "s"}
          </p>
        ) : null}
        {app === "favs" ? <FavPreview /> : null}
      </div>
      {app !== "favs" ? (
        <Button className="mt-4 w-full" onClick={onOpen}>
          Open
        </Button>
      ) : null}
    </article>
  );
}

function FavPreview() {
  const favs = useKv((s) => s.favs);
  const pins = useKv((s) => s.mykvPins);
  const setOpenApp = useKv((s) => s.setOpenApp);
  const setPending = useKv((s) => s.setPendingMyKVApp);
  if (favs.length === 0 && pins.length === 0) {
    return (
      <p className="text-sm text-muted">Pin any app card, and it stands here.</p>
    );
  }
  return (
    <div className="flex w-full flex-col gap-2">
      {favs.map((fav) => (
        <Button key={fav} variant="quiet" className="w-full justify-start" onClick={() => setOpenApp(fav)}>
          {DECK_META[fav].title}
        </Button>
      ))}
      {pins.map((pin) => (
        <Button
          key={pin}
          variant="quiet"
          className="w-full justify-start"
          onClick={() => {
            setPending(pin);
            setOpenApp("mykv");
          }}
        >
          {CONTAINER_META[pin as keyof typeof CONTAINER_META]?.title ?? pin}
        </Button>
      ))}
    </div>
  );
}

function AppBody({ app }: { app: DeckAppId }) {
  switch (app) {
    case "favs":
      return <FavsScreen />;
    case "mykv":
      return <MyKVScreen />;
    case "stegva":
      return <AssistantScreen />;
    case "projections":
      return <ProjectionsScreen />;
    case "comms":
      return <CommsScreen />;
    case "workspace":
      return <WorkspaceScreen />;
    case "stegbrowser":
      return <BrowserScreen />;
    case "store":
      return <StoreScreen />;
    case "shared":
      return <SettingsScreen />;
  }
}
