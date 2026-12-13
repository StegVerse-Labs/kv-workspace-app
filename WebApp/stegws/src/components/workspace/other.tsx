import { useEffect, useState } from "react";
import { Globe, MessageSquare, Phone, Video } from "lucide-react";
import { askAcross, expressNecessity, notifications, workspace } from "@/lib/kv/api";
import { useKv } from "@/lib/kv/store";
import {
  CONTAINER_META,
  DECK_META,
  shortTs,
  type DeckAppId,
  type NotificationItem,
  type WorkspaceModel,
} from "@/lib/kv/types";
import { StandingBlock } from "@/components/workspace/mykv";
import { Button, Muted, Panel, controlClass } from "@/components/workspace/ui";

export function FavsScreen() {
  const favs = useKv((s) => s.favs);
  const pins = useKv((s) => s.mykvPins);
  const setOpenApp = useKv((s) => s.setOpenApp);
  const setPending = useKv((s) => s.setPendingMyKVApp);
  return (
    <div className="min-h-0 flex-1 overflow-y-auto p-4">
      <Panel title="Favs">
        {favs.length === 0 && pins.length === 0 ? (
          <Muted>Nothing pinned yet. Pin any app card to keep it here.</Muted>
        ) : null}
        {favs.map((fav) => (
          <Button key={fav} variant="quiet" className="justify-start" onClick={() => setOpenApp(fav)}>
            {DECK_META[fav].title}
          </Button>
        ))}
        {pins.length > 0 ? <p className="text-sm text-muted">From My KV</p> : null}
        {pins.map((pin) => (
          <Button
            key={pin}
            variant="quiet"
            className="justify-start"
            onClick={() => {
              setPending(pin);
              setOpenApp("mykv");
            }}
          >
            {CONTAINER_META[pin as keyof typeof CONTAINER_META]?.title ?? pin}
          </Button>
        ))}
      </Panel>
    </div>
  );
}

export function CommsScreen() {
  const kvId = useKv((s) => s.kvId);
  const [items, setItems] = useState<NotificationItem[]>([]);
  useEffect(() => {
    if (!kvId) return;
    void notifications(kvId)
      .then((result) => setItems(result.notifications))
      .catch(() => setItems([]));
  }, [kvId]);

  return (
    <div className="min-h-0 flex-1 overflow-y-auto p-4">
      <div className="flex flex-col gap-3">
        <Panel title="Reach people">
          <Reach name="StegChat" detail="Texts with other KV users" icon="chat" />
          <Reach name="StegTalk" detail="Voice connections with other KV users" icon="phone" />
          <Reach name="StegVid" detail="Video connections with other KV users" icon="video" />
        </Panel>
        <Panel
          title="Projection notifications"
          footer="These are exactly the acts of other viewers on your projections, read from the record. There is no separate notification system to sync or clear."
        >
          {items.length === 0 ? (
            <Muted>Nothing yet. When other viewers act on your projections, their acts appear here.</Muted>
          ) : null}
          {items.map((item) => (
            <div key={item.act_id}>
              <p>{verb(item)}</p>
              <p className="text-sm text-muted">
                {item.actor_kv}
                {item.ts ? ` · ${shortTs(item.ts)}` : ""}
              </p>
            </div>
          ))}
        </Panel>
      </div>
    </div>
  );
}

function Reach({
  name,
  detail,
  icon,
}: {
  name: string;
  detail: string;
  icon: "chat" | "phone" | "video";
}) {
  const Icon = icon === "chat" ? MessageSquare : icon === "phone" ? Phone : Video;
  return (
    <div className="flex items-start gap-3">
      <Icon className="mt-0.5 size-4 text-muted" />
      <div>
        <p>{name}</p>
        <p className="text-sm text-muted">{detail}</p>
      </div>
    </div>
  );
}

function verb(item: NotificationItem) {
  switch (item.kind) {
    case "view":
      return "Viewed your post";
    case "like":
      return "Liked your post";
    case "comment":
      return `Commented: ${item.note ?? ""}`;
    case "share":
      return "Shared your post";
    case "screenshot":
      return "Took a screenshot of your post, recorded in the chain";
    case "copy":
      return "Copied your post under agreement";
    default:
      return item.summary ?? item.kind;
  }
}

export function WorkspaceScreen() {
  const [model, setModel] = useState<WorkspaceModel | null>(null);
  const [failed, setFailed] = useState<string | null>(null);
  const [selected, setSelected] = useState<string[]>([]);
  const [question, setQuestion] = useState("");
  const [tier, setTier] = useState("E1");
  const [output, setOutput] = useState<string | null>(null);

  async function load() {
    try {
      setModel(await workspace());
      setFailed(null);
    } catch (error) {
      setFailed(error instanceof Error ? error.message : "The workspace could not be read.");
    }
  }

  useEffect(() => {
    void load();
  }, []);

  async function ask() {
    try {
      const result = await askAcross(selected, question.trim(), tier);
      if (result.answered) {
        const shares = Object.entries(result.fee_shares_microusd ?? {})
          .map(([key, value]) => `${key}: ${value}`)
          .sort()
          .join(", ");
        setOutput(
          `Necessity expressed: ${(result.expressed ?? []).join(", ")}\nEOS born: ${result.eos_born}\nFee split (microUSD): ${shares}`,
        );
      } else {
        setOutput(`No necessity stood: ${result.reason ?? ""}`);
      }
      await load();
    } catch (error) {
      setOutput(error instanceof Error ? error.message : "The question was not accepted.");
    }
  }

  async function express() {
    try {
      const result = await expressNecessity();
      setOutput(
        result.expressed
          ? `Expressed: ${result.expressed.join(", ")}`
          : "No uncovered necessity stands. Silence is the correct answer.",
      );
      setModel(result.workspace);
    } catch (error) {
      setOutput(error instanceof Error ? error.message : "Nothing was expressed.");
    }
  }

  return (
    <div className="min-h-0 flex-1 overflow-y-auto p-4">
      <div className="flex flex-col gap-3">
        <Panel footer="A question spanning two or more KVs submits a coordination request. The workspace evaluates the necessity from the record, the Assistant expresses it, EOS is born by the expression, and the crossing fee is charged once and split across the branches.">
          {failed ? <Muted>{failed}</Muted> : null}
          {!model && !failed ? <Muted>Loading workspace…</Muted> : null}
          {model ? (
            <>
              <p>KVs: {model.kvs.join(", ")}</p>
              <p>EOS: {model.eos_standing ? "standing" : "not born"}</p>
              <p>
                Chains: interface {model.replay.interface}, workspace {model.replay.workspace}
              </p>
              {model.necessities.length === 0 ? (
                <Muted>Necessity uncovered: none standing</Muted>
              ) : (
                model.necessities.map((item) => (
                  <p key={item.request_act_id}>
                    Necessity: {item.request_act_id} spans {item.kvs.join(", ")}
                  </p>
                ))
              )}
            </>
          ) : null}
        </Panel>
        {model && model.kvs.length > 0 ? (
          <Panel title="Ask across KVs">
            {model.kvs.map((kv) => (
              <label key={kv} className="flex min-h-11 items-center justify-between gap-3 text-sm">
                <span className="truncate">{kv}</span>
                <input
                  type="checkbox"
                  checked={selected.includes(kv)}
                  onChange={(event) =>
                    setSelected((current) =>
                      event.target.checked ? [...current, kv] : current.filter((item) => item !== kv),
                    )
                  }
                />
              </label>
            ))}
            <textarea
              className={`${controlClass} min-h-20 py-2`}
              placeholder="A question no single KV can answer alone"
              value={question}
              onChange={(event) => setQuestion(event.target.value)}
            />
            <label className="text-sm text-muted">
              Coordination tier
              <select
                className={`${controlClass} mt-1`}
                value={tier}
                onChange={(event) => setTier(event.target.value)}
              >
                {["E0", "E1", "E2"].map((item) => (
                  <option key={item}>{item}</option>
                ))}
              </select>
            </label>
            <Button disabled={selected.length < 2 || !question.trim()} onClick={() => void ask()}>
              Ask across
            </Button>
            <Button variant="quiet" onClick={() => void express()}>
              Express standing necessity
            </Button>
          </Panel>
        ) : null}
        {output ? (
          <Panel>
            <p className="whitespace-pre-wrap text-sm">{output}</p>
          </Panel>
        ) : null}
      </div>
    </div>
  );
}

export function BrowserScreen() {
  const [pages, setPages] = useState(["https://stegverse.org"]);
  const [current, setCurrent] = useState(0);
  const [address, setAddress] = useState("https://stegverse.org");

  function go() {
    let next = address.trim();
    if (!next.startsWith("http")) next = `https://${next}`;
    setPages((list) => list.map((page, index) => (index === current ? next : page)));
    setAddress(next);
  }

  return (
    <div className="flex min-h-0 flex-1 flex-col">
      <form
        className="flex gap-2 border-b border-line p-3"
        onSubmit={(event) => {
          event.preventDefault();
          go();
        }}
      >
        <input className={controlClass} value={address} onChange={(event) => setAddress(event.target.value)} />
        <Button type="submit">Go</Button>
      </form>
      <iframe title={`Page ${current + 1}`} src={pages[current]} className="min-h-0 w-full flex-1 bg-field" />
      <div className="flex items-center gap-2 overflow-x-auto border-t border-line p-2">
        {pages.map((_, index) => (
          <Button
            key={index}
            variant={index === current ? "primary" : "quiet"}
            onClick={() => {
              setCurrent(index);
              setAddress(pages[index]);
            }}
          >
            Page {index + 1}
          </Button>
        ))}
        <Button
          variant="quiet"
          aria-label="New page"
          onClick={() => {
            const next = [...pages, "https://stegverse.org"];
            setPages(next);
            setCurrent(next.length - 1);
            setAddress("https://stegverse.org");
          }}
        >
          <Globe className="size-4" />
        </Button>
        {pages.length > 1 ? (
          <Button
            variant="danger"
            onClick={() => {
              const next = pages.filter((_, index) => index !== current);
              const index = Math.max(0, current - 1);
              setPages(next);
              setCurrent(index);
              setAddress(next[index]);
            }}
          >
            Close
          </Button>
        ) : null}
        <a
          className="ml-auto inline-flex min-h-11 items-center px-2 text-sm text-brass"
          href={pages[current]}
          target="_blank"
          rel="noreferrer"
        >
          Open outside
        </a>
      </div>
    </div>
  );
}

const IN_DECK: DeckAppId[] = ["mykv", "stegva", "projections", "comms", "stegbrowser"];

export function StoreScreen() {
  return (
    <div className="min-h-0 flex-1 overflow-y-auto p-4">
      <div className="flex flex-col gap-3">
        <Panel title="In your deck">
          {IN_DECK.map((app) => (
            <p key={app}>{DECK_META[app].title}</p>
          ))}
        </Panel>
        <Panel
          title="Coming to the store"
          footer="These apps join the store when the capability behind them stands in the SDK. An app appears here as available only when it is real."
        >
          <Listing name="StegChat" detail="Messaging with other KV users" />
          <Listing name="StegTalk" detail="Voice connections with other KV users" />
          <Listing name="StegVid" detail="Video connections with other KV users" />
        </Panel>
        <Panel
          title="These create and use your KV files"
          footer="Files can also be brought into your KV from any other location — that option lives in the My KV app."
        >
          <Listing name="StegWord" detail="Documents" />
          <Listing name="StegExcel" detail="Sheets" />
        </Panel>
      </div>
    </div>
  );
}

function Listing({ name, detail }: { name: string; detail: string }) {
  return (
    <div>
      <p>{name}</p>
      <p className="text-sm text-muted">{detail}</p>
    </div>
  );
}

export function SettingsScreen() {
  const handle = useKv((s) => s.handle);
  const kvId = useKv((s) => s.kvId);
  const signOut = useKv((s) => s.signOut);
  return (
    <div className="min-h-0 flex-1 overflow-y-auto p-4">
      <div className="flex flex-col gap-3">
        <Panel title="Settings">
          <Row label="Name" value={`@${handle}`} />
          <Row label="Open KV" value={kvId ?? ""} />
          <Row label="Service" value="mykv.stegverse.org" />
          <StandingBlock />
          <Button
            variant="quiet"
            onClick={() => {
              localStorage.setItem("deck_favs", "[]");
              useKv.setState({ favs: [] });
            }}
          >
            Clear Favs
          </Button>
          <Button variant="danger" className="justify-start px-0" onClick={() => signOut()}>
            Enter a different name
          </Button>
        </Panel>
        <Panel title="Terms">
          <Muted>
            Your vault, your record. The platform holds no funds and keeps no copy of your receipts:
            the chained record at your KV's storage location is the original, and every surface
            over it stands only while it replays to that record.
          </Muted>
          <Muted>
            Apps join your deck only through the KV App Store, and only when the capability behind
            them is real.
          </Muted>
        </Panel>
        <Panel title="FAQ">
          <Faq
            q="What is a KV?"
            a="Your KnowledgeVault: a chained, receipted record that belongs to you, kept at its own storage location."
          />
          <Faq
            q="Why did the app ask me to connect my storage?"
            a="Your name is a lookup, not a key. Entry checks that your vault's storage location is connected; that connection is the verification."
          />
          <Faq
            q="What is a projection?"
            a="A view derived from your record. It stands while it replays to the record, and says so when it is stale."
          />
          <Faq
            q="How many tokens does an Assistant tier include?"
            a="A tier is a monthly spend window, not a token pack: K0 Basic $10, K1 Standard $100, K2 Pro $500, K3 Developer $2,500, K4 Ecosystem $10,000. At the ecosystem's blended price of $3.875 per million tokens, those windows cover roughly 2.6 million, 26 million, 129 million, 645 million, and 2.6 billion tokens a month. Each tier also carries KV API keys: 1, 3, 5, 10, and up to 25. The tiers govern limits only, never what the Assistant can do."
          />
          <Faq
            q="What happens to my KV when I get a new phone?"
            a="Your KV does not live in the phone; it stands at its storage location, and the app is a window into it. Your installs and backups are recorded in your KV, so an install after a backup is recognized as the continuation it is. Nothing about your record is lost with a device."
          />
        </Panel>
      </div>
    </div>
  );
}

function Row({ label, value }: { label: string; value: string }) {
  return (
    <div className="flex items-baseline justify-between gap-3 text-sm">
      <span className="text-muted">{label}</span>
      <span className="truncate text-right">{value}</span>
    </div>
  );
}

function Faq({ q, a }: { q: string; a: string }) {
  return (
    <div>
      <p className="text-sm font-medium">{q}</p>
      <p className="text-sm text-muted">{a}</p>
    </div>
  );
}
