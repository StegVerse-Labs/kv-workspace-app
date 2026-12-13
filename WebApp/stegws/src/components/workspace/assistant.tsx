import { useEffect, useState } from "react";
import { ask, recordAct, rundown } from "@/lib/kv/api";
import { readAssistantOption, readSeen, useKv, writeAssistantOption, writeSeen } from "@/lib/kv/store";
import { shortTs, type RundownItem } from "@/lib/kv/types";
import { Button, Muted, controlClass } from "@/components/workspace/ui";

const OPTIONS = ["Off", "Free", "K0", "K1", "K2", "K3", "K4"] as const;

const TIERS: Record<string, string> = {
  K0: "K0 Basic — $10/mo.",
  K1: "K1 Standard — $100/mo.",
  K2: "K2 Pro — $500/mo.",
  K3: "K3 Developer — $2,500/mo.",
  K4: "K4 Ecosystem — $10,000/mo.",
};

function detailFor(option: string) {
  if (option === "Off") {
    return "The Assistant is off for this KV. Your vault and its record stand regardless — the Assistant is yours to use or not.";
  }
  if (option === "Free") {
    return "The free version: this KV's own basic assistant. It answers from this KV's record, and from nowhere else; a question the record does not hold is answered at price zero, and says so.";
  }
  return `${TIERS[option] ?? option} Tiers govern limits only — spend windows and key counts — never what the Assistant can do. The numbers behind each tier are answered in the FAQ, under Settings & More.`;
}

export function AssistantScreen() {
  const kvId = useKv((s) => s.kvId);
  const setStanding = useKv((s) => s.setStanding);
  const clearBadge = useKv((s) => s.clearAssistantBadge);
  const [option, setOption] = useState("Free");
  const [choiceOutput, setChoiceOutput] = useState<string | null>(null);
  const [items, setItems] = useState<RundownItem[]>([]);
  const [fresh, setFresh] = useState(0);

  useEffect(() => {
    setOption(readAssistantOption(kvId));
    if (!kvId) return;
    const seen = readSeen(kvId);
    void rundown(kvId, Number.isFinite(seen) ? seen : 0)
      .then((result) => {
        setItems(result.items);
        setFresh(result.new_count);
        writeSeen(kvId, result.head_seq);
        clearBadge();
      })
      .catch(() => {
        setItems([]);
      });
  }, [kvId, clearBadge]);

  async function recordChoice() {
    if (!kvId) return;
    try {
      const result = await recordAct(kvId, `Assistant option set to ${option}`, "assistant_option");
      setStanding(result.standing);
      writeAssistantOption(kvId, option);
      setChoiceOutput(`Receipted in your KV: ${result.recorded}`);
    } catch (error) {
      setChoiceOutput(error instanceof Error ? error.message : "The choice was not receipted.");
    }
  }

  return (
    <div className="flex min-h-0 flex-1 flex-col">
      {items.length > 0 ? (
        <div className="max-h-48 shrink-0 overflow-y-auto border-b border-line px-4 py-3">
          <div className="mb-2 flex items-center justify-between">
            <p className="font-serif text-lg">Latest reports</p>
            {fresh > 0 ? (
              <span className="rounded-full bg-raised px-2 py-0.5 text-xs font-medium text-brass">
                {fresh} new
              </span>
            ) : null}
          </div>
          <div className="flex flex-col gap-3">
            {items.slice(0, 12).map((item) => (
              <div key={item.act_id}>
                <p className="text-sm">{item.headline}</p>
                <p className="text-xs text-muted">
                  <span className={item.category === "blocked" ? "text-warn" : ""}>
                    {item.category === "blocked" ? "Blocked" : item.category === "report" ? "Report" : "Done"}
                  </span>
                  {item.ts ? ` · ${shortTs(item.ts)}` : ""}
                </p>
              </div>
            ))}
            {items.length > 12 ? (
              <p className="text-xs text-muted">
                And {items.length - 12} earlier reports, standing in your record.
              </p>
            ) : null}
          </div>
        </div>
      ) : null}
      <div className="flex shrink-0 flex-col gap-2 border-b border-line px-4 py-3">
        <div className="flex items-center justify-between gap-3">
          <p className="font-medium">Your choice</p>
          <select
            className="min-h-11 rounded-xl border border-line bg-field px-3 text-sm"
            value={option}
            onChange={(event) => setOption(event.target.value)}
          >
            {OPTIONS.map((item) => (
              <option key={item}>{item}</option>
            ))}
          </select>
        </div>
        <Muted>{detailFor(option)}</Muted>
        <Button variant="quiet" onClick={() => void recordChoice()}>
          Record this choice in my KV
        </Button>
        {choiceOutput ? <Muted>{choiceOutput}</Muted> : null}
        <Muted>
          Upgrade or downgrade here, in the app, at any time. A change is receipted in your KV;
          nothing is charged here.
        </Muted>
      </div>
      {option !== "Off" ? <AssistantChat greeting="Can I help you with your KV?" /> : <div className="flex-1" />}
    </div>
  );
}

type Exchange = { id: number; question: string; answer?: string };

export function AssistantChat({ greeting }: { greeting: string }) {
  const kvId = useKv((s) => s.kvId);
  const [items, setItems] = useState<Exchange[]>([]);
  const [input, setInput] = useState("");

  async function send() {
    const question = input.trim();
    if (!question || !kvId) return;
    setInput("");
    const id = Date.now();
    setItems((current) => [...current, { id, question }]);
    try {
      const result = await ask(kvId, question);
      setItems((current) =>
        current.map((item) =>
          item.id === id
            ? { ...item, answer: `${result.answer}\n(price: ${result.price_microusd} microUSD)` }
            : item,
        ),
      );
    } catch (error) {
      const message = error instanceof Error ? error.message : "The record could not be read.";
      setItems((current) =>
        current.map((item) => (item.id === id ? { ...item, answer: message } : item)),
      );
    }
  }

  return (
    <div className="flex min-h-0 flex-1 flex-col">
      <div className="min-h-0 flex-1 overflow-y-auto px-4 py-4">
        <p className="mb-4 font-medium">{greeting}</p>
        <div className="flex flex-col gap-4">
          {items.map((item) => (
            <div key={item.id} className="flex flex-col gap-2">
              <p className="rounded-xl bg-raised px-3 py-2 text-sm">{item.question}</p>
              {item.answer ? (
                <p className="text-sm whitespace-pre-wrap">{item.answer}</p>
              ) : (
                <p className="text-sm text-muted">Reading your record…</p>
              )}
            </div>
          ))}
        </div>
      </div>
      <form
        className="flex items-end gap-2 border-t border-line p-3"
        onSubmit={(event) => {
          event.preventDefault();
          void send();
        }}
      >
        <textarea
          className={`${controlClass} max-h-32 min-h-11 py-2`}
          rows={1}
          placeholder="Ask about your record"
          value={input}
          onChange={(event) => setInput(event.target.value)}
        />
        <Button type="submit" disabled={!input.trim()}>
          Ask
        </Button>
      </form>
    </div>
  );
}
