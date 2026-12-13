import { useEffect, useState } from "react";
import {
  ChevronLeft,
  Clapperboard,
  Download,
  FileText,
  Folder,
  IdCard,
  Image as ImageIcon,
  Music,
  Sparkles,
  Users,
  type LucideIcon,
} from "lucide-react";
import { KvError, downloadFile, files as loadFiles, importFile, rebuildFile, recordAct } from "@/lib/kv/api";
import { useKv } from "@/lib/kv/store";
import {
  CONTAINER,
  CONTAINER_META,
  shortTs,
  type ContainerAppId,
  type FilePayload,
  type ImportedFile,
} from "@/lib/kv/types";
import { Button, EmptyMark, Field, Muted, Note, Panel, controlClass } from "@/components/workspace/ui";

const ICONS: Record<ContainerAppId, LucideIcon> = {
  info: IdCard,
  contacts: Users,
  photos: ImageIcon,
  music: Music,
  videos: Clapperboard,
  documents: FileText,
  files: Folder,
  transfer: Download,
  myva: Sparkles,
};

export function MyKVScreen() {
  const standing = useKv((s) => s.standing);
  const kvId = useKv((s) => s.kvId);
  const pending = useKv((s) => s.pendingMyKVApp);
  const setPending = useKv((s) => s.setPendingMyKVApp);
  const [open, setOpen] = useState<ContainerAppId | null>(null);
  const [items, setItems] = useState<ImportedFile[]>([]);
  const [preview, setPreview] = useState<{ file: ImportedFile; payload: FilePayload } | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!kvId) return;
    void refresh();
  }, [kvId]);

  useEffect(() => {
    if (pending && (CONTAINER as readonly string[]).includes(pending)) {
      setOpen(pending as ContainerAppId);
      setPending(null);
    }
  }, [pending, setPending]);

  async function refresh() {
    if (!kvId) return;
    try {
      const result = await loadFiles(kvId);
      setItems(result.files);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Files could not be read.");
    }
  }

  async function openFile(file: ImportedFile) {
    if (!kvId) return;
    setError(null);
    try {
      const payload = await downloadFile(kvId, file.act_id);
      setPreview({ file, payload });
    } catch (err) {
      setError(err instanceof Error ? err.message : "That file could not be opened.");
    }
  }

  if (!standing) return <EmptyMark title="No KV open" detail="Enter a KV first." />;

  if (!open) {
    return (
      <div className="min-h-0 flex-1 overflow-y-auto">
        <div className="grid grid-cols-3 gap-3 p-4">
          {CONTAINER.map((id) => {
            const Icon = ICONS[id];
            return (
              <button
                key={id}
                type="button"
                onClick={() => setOpen(id)}
                onContextMenu={(event) => {
                  event.preventDefault();
                  useKv.getState().toggleMyKVPin(id);
                }}
                className="flex flex-col items-center gap-2 rounded-2xl px-2 py-3 text-center"
              >
                <span className="inline-flex size-14 items-center justify-center rounded-2xl bg-raised text-brass">
                  <Icon className="size-6" />
                </span>
                <span className="text-xs text-fg">{CONTAINER_META[id].title}</span>
              </button>
            );
          })}
        </div>
        <Muted>
          <span className="block px-4 pb-6">
            Long-press an app to pin it to Favs. The container itself is never pinned.
          </span>
        </Muted>
      </div>
    );
  }

  return (
    <div className="flex min-h-0 flex-1 flex-col">
      <div className="flex items-center gap-2 border-b border-line px-2 py-1">
        <Button variant="ghost" className="px-2" onClick={() => setOpen(null)}>
          <ChevronLeft className="size-4" />
          My KV
        </Button>
        <p className="ml-auto pr-3 text-sm font-medium">{CONTAINER_META[open].title}</p>
      </div>
      {error ? (
        <div className="px-4 pt-3">
          <Note>{error}</Note>
        </div>
      ) : null}
      <div className="min-h-0 flex-1 overflow-y-auto">
        {open === "info" ? <MyInfo /> : null}
        {open === "myva" ? <MyVA /> : null}
        {open === "transfer" ? (
          <Transfer files={items} onChanged={refresh} />
        ) : null}
        {open !== "info" && open !== "myva" && open !== "transfer" ? (
          <KindFiles
            app={open}
            files={
              open === "files"
                ? items
                : items.filter((file) => file.content_kind === CONTAINER_META[open].kind)
            }
            onOpen={openFile}
            onChanged={refresh}
          />
        ) : null}
      </div>
      {preview ? (
        <FilePreview
          name={preview.file.filename ?? "file"}
          payload={preview.payload}
          onClose={() => setPreview(null)}
        />
      ) : null}
    </div>
  );
}

function MyInfo() {
  const standing = useKv((s) => s.standing);
  const kvId = useKv((s) => s.kvId);
  const deviceId = useKv((s) => s.deviceId);
  const setStanding = useKv((s) => s.setStanding);
  const [summary, setSummary] = useState("");
  const [kind, setKind] = useState("");
  const [output, setOutput] = useState<string | null>(null);
  if (!standing) return null;
  const device = standing.continuity?.devices?.[deviceId];

  async function record() {
    if (!kvId) return;
    try {
      const result = await recordAct(kvId, summary.trim(), kind.trim() || "member_act");
      setStanding(result.standing);
      setSummary("");
      setKind("");
      setOutput(`Recorded as a receipt pair: ${result.recorded}`);
    } catch (error) {
      setOutput(error instanceof Error ? error.message : "The act was not recorded.");
    }
  }

  return (
    <div className="flex flex-col gap-3 p-4">
      <Panel title="Standing">
        <StandingBlock />
      </Panel>
      {device ? (
        <Panel title="This device">
          <p>Backups recorded: {device.backups}</p>
          <p>Installs recorded: {device.installs}</p>
          <p>This device's view: {device.freshness.toLowerCase()}</p>
          {device.open_expectation ? (
            <Muted>
              A backup stands with no install after it yet — expected, not required.
            </Muted>
          ) : null}
        </Panel>
      ) : null}
      <Panel title="Record an act">
        <input
          className={controlClass}
          placeholder="What happened, in one line"
          value={summary}
          onChange={(event) => setSummary(event.target.value)}
        />
        <input
          className={controlClass}
          placeholder="Kind (optional)"
          value={kind}
          onChange={(event) => setKind(event.target.value)}
        />
        <Button disabled={!summary.trim()} onClick={() => void record()}>
          Record act
        </Button>
        {output ? <Muted>{output}</Muted> : null}
      </Panel>
    </div>
  );
}

export function StandingBlock() {
  const standing = useKv((s) => s.standing);
  if (!standing) return null;
  return (
    <div className="flex flex-col gap-1 text-sm">
      <p className="font-medium text-fg">{standing.kv_id}</p>
      <p>
        Receipts: {standing.receipts} · Open follow-ups: {standing.followups_open}
      </p>
      {standing.chain_verdict ? (
        <p className={standing.chain_verdict === "MATCH" ? "text-ok" : "text-warn"}>
          Chain: {standing.chain_verdict} ({standing.chain_entries ?? 0} entries)
        </p>
      ) : null}
      {standing.terminal_anchor ? (
        <p className="font-mono text-xs text-muted">{standing.terminal_anchor.slice(0, 16)}…</p>
      ) : null}
      {standing.location_label ? <p className="text-muted">Location: {standing.location_label}</p> : null}
      {standing.as_of ? <p className="text-faint">As of {shortTs(standing.as_of)}</p> : null}
    </div>
  );
}

function KindFiles({
  app,
  files,
  onOpen,
  onChanged,
}: {
  app: ContainerAppId;
  files: ImportedFile[];
  onOpen: (file: ImportedFile) => void;
  onChanged: () => Promise<void>;
}) {
  const kvId = useKv((s) => s.kvId);
  const [note, setNote] = useState<string | null>(null);

  async function rebuild(file: ImportedFile) {
    if (!kvId) return;
    try {
      const result = await rebuildFile(kvId, file.act_id);
      setNote(`Rebuilt and receipted: ${result.imported}. The original stands untouched.`);
      await onChanged();
    } catch (error) {
      setNote(error instanceof KvError ? error.message : "The rebuild was refused.");
    }
  }

  return (
    <div className="flex flex-col gap-3 p-4">
      {files.length === 0 ? <Muted>{CONTAINER_META[app].empty}</Muted> : null}
      {files.map((file) => (
        <article key={file.act_id} className="rounded-2xl border border-line bg-surface p-4">
          <button type="button" className="w-full text-left" onClick={() => onOpen(file)}>
            <p className="font-medium">{file.filename ?? "file"}</p>
            <p className="text-sm text-muted">
              {file.evident ?? "A file"} — {file.bytes ?? 0} bytes
            </p>
            <p className="text-sm text-faint">Tap to view</p>
          </button>
          {file.dissolved ? (
            <Muted>It arrived inside {file.dissolved}; the content itself is what stands here.</Muted>
          ) : null}
          {file.rebuild_offer ? (
            <div className="mt-2 flex flex-col items-start gap-2">
              <Muted>{file.rebuild_offer}</Muted>
              <Button variant="quiet" onClick={() => void rebuild(file)}>
                Rebuild it
              </Button>
            </div>
          ) : null}
        </article>
      ))}
      {note ? <Muted>{note}</Muted> : null}
    </div>
  );
}

function Transfer({
  files,
  onChanged,
}: {
  files: ImportedFile[];
  onChanged: () => Promise<void>;
}) {
  const kvId = useKv((s) => s.kvId);
  const setStanding = useKv((s) => s.setStanding);
  const [output, setOutput] = useState<string | null>(null);
  const [paste, setPaste] = useState("");

  async function bringIn(name: string, bytes: Uint8Array, source: string) {
    if (!kvId) return;
    if (bytes.byteLength > 3_500_000) {
      setOutput("That file is too large to bring in from this window.");
      return;
    }
    const content = toBase64(bytes);
    try {
      const result = await importFile(kvId, name, content, source);
      setStanding(result.standing);
      let line = result.idempotent_replay
        ? "That file already stands in your KV."
        : `Brought in: ${result.evident ?? "a file"} — receipted ${result.imported}.`;
      if (result.dissolved) {
        line += ` It arrived inside ${result.dissolved}; the content itself is what stands.`;
      }
      if (result.rebuild_offer) {
        line += ` ${result.rebuild_offer} You can rebuild it from its place among your files.`;
      }
      setOutput(line);
      await onChanged();
    } catch (error) {
      setOutput(error instanceof Error ? error.message : "The file was not brought in.");
    }
  }

  return (
    <div className="flex flex-col gap-3 p-4">
      <Panel
        title="Bring files into your KV"
        footer="Bringing a file in is receipted, like everything else here."
      >
        <Field label="Choose a file">
          <input
            className="text-sm text-muted file:mr-3 file:min-h-11 file:rounded-xl file:border-0 file:bg-brass file:px-4 file:text-sm file:font-medium file:text-ink"
            type="file"
            onChange={(event) => {
              const file = event.target.files?.[0];
              if (!file) return;
              void file.arrayBuffer().then((buffer) => {
                void bringIn(file.name, new Uint8Array(buffer), "device files");
              });
            }}
          />
        </Field>
        <textarea
          className={`${controlClass} min-h-24 py-2`}
          placeholder="Or paste text to receipt as a file"
          value={paste}
          onChange={(event) => setPaste(event.target.value)}
        />
        <Button
          variant="quiet"
          disabled={!paste.trim()}
          onClick={() => {
            const text = paste;
            setPaste("");
            void bringIn("Pasted text.txt", new TextEncoder().encode(text), "paste");
          }}
        >
          Paste a copied file
        </Button>
        {output ? <Muted>{output}</Muted> : null}
      </Panel>
      {files.length > 0 ? (
        <Panel title="Recently brought in">
          {files.slice(-5).reverse().map((file) => (
            <div key={file.act_id}>
              <p>{file.filename ?? "file"}</p>
              <p className="text-sm text-muted">{file.evident}</p>
            </div>
          ))}
        </Panel>
      ) : null}
    </div>
  );
}

function MyVA() {
  return (
    <div className="flex flex-col items-center gap-3 px-6 py-16 text-center">
      <Sparkles className="size-10 text-brass" />
      <p className="font-serif text-3xl">MyVA</p>
      <Muted>MyVA stands here in your KV.</Muted>
    </div>
  );
}

function FilePreview({
  name,
  payload,
  onClose,
}: {
  name: string;
  payload: FilePayload;
  onClose: () => void;
}) {
  const url = useObjectUrl(payload);
  const image = payload.content_type.startsWith("image/") || /\.(png|jpe?g|gif|webp|svg)$/i.test(name);
  const text = payload.content_type.startsWith("text/") || payload.content_type.includes("json");
  return (
    <div className="absolute inset-0 z-20 flex flex-col bg-bg">
      <div className="flex items-center justify-between border-b border-line px-3 py-2">
        <p className="truncate text-sm">{name}</p>
        <Button variant="ghost" onClick={onClose}>
          Done
        </Button>
      </div>
      <div className="min-h-0 flex-1 overflow-auto p-4">
        {image && url ? <img src={url} alt={name} className="mx-auto max-w-full rounded-xl" /> : null}
        {text ? (
          <pre className="text-sm whitespace-pre-wrap text-fg">{decodeBase64(payload.base64)}</pre>
        ) : null}
        {!image && !text && url ? (
          <a className="text-brass underline" href={url} download={name}>
            Download {name}
          </a>
        ) : null}
      </div>
    </div>
  );
}

function useObjectUrl(payload: FilePayload) {
  const [url, setUrl] = useState<string | null>(null);
  useEffect(() => {
    const binary = atob(payload.base64);
    const bytes = new Uint8Array(binary.length);
    for (let i = 0; i < binary.length; i += 1) bytes[i] = binary.charCodeAt(i);
    const blob = new Blob([bytes], { type: payload.content_type || "application/octet-stream" });
    const next = URL.createObjectURL(blob);
    setUrl(next);
    return () => URL.revokeObjectURL(next);
  }, [payload]);
  return url;
}

function toBase64(bytes: Uint8Array) {
  let binary = "";
  for (let i = 0; i < bytes.length; i += 1) binary += String.fromCharCode(bytes[i]!);
  return btoa(binary);
}

function decodeBase64(value: string) {
  const binary = atob(value);
  const bytes = new Uint8Array(binary.length);
  for (let i = 0; i < binary.length; i += 1) bytes[i] = binary.charCodeAt(i);
  return new TextDecoder().decode(bytes);
}
