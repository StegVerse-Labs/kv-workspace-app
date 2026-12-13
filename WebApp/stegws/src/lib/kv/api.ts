import { createServerFn } from "@tanstack/react-start";
import { z } from "zod";
import type {
  Affiliation,
  FilePayload,
  ImportedFile,
  KnockItem,
  LocationItem,
  NotificationItem,
  PostItem,
  ProjectionItem,
  ProviderItem,
  RecognizedKV,
  RundownItem,
  Standing,
  WorkspaceModel,
} from "@/lib/kv/types";

const BASE = "https://mykv.stegverse.org";

const PATHS = [
  "api/recognize",
  "api/enter",
  "api/locations",
  "api/locations/custom",
  "api/assistant/rundown",
  "api/device/signal",
  "api/files",
  "api/files/import",
  "api/files/rebuild",
  "api/files/download",
  "api/kvs",
  "api/record",
  "api/ask",
  "api/projections",
  "api/project",
  "api/workspace",
  "api/ask_across",
  "api/workspace/express",
  "api/posts",
  "api/posts/all",
  "api/notifications",
  "api/affiliations",
  "api/knocks",
  "api/posts/publish",
  "api/posts/interact",
  "api/posts/admit",
  "api/posts/copy",
] as const;

const READS = new Set<string>([
  "api/locations",
  "api/assistant/rundown",
  "api/files",
  "api/files/download",
  "api/kvs",
  "api/projections",
  "api/workspace",
  "api/posts",
  "api/posts/all",
  "api/notifications",
  "api/affiliations",
  "api/knocks",
]);

const proxyInput = z.object({
  path: z.enum(PATHS),
  method: z.enum(["GET", "POST"]),
  query: z
    .object({
      kv_id: z.string().min(1).max(180).optional(),
      since_seq: z.string().regex(/^\d{1,12}$/).optional(),
      act_id: z.string().min(1).max(180).optional(),
      viewer: z.string().min(1).max(180).optional(),
      include_org_company: z.enum(["0", "1"]).optional(),
    })
    .optional(),
  body: z.record(z.string(), z.unknown()).optional(),
});

type ProxyInput = z.infer<typeof proxyInput>;

type Json = null | boolean | number | string | Json[] | { [key: string]: Json };

type ProxyResult = {
  ok: boolean;
  status: number;
  body: Json;
};

function asJson(value: unknown): Json {
  if (value == null) return null;
  return JSON.parse(JSON.stringify(value)) as Json;
}

const MAX_JSON = 6_000_000;
const MAX_BIN = 8_000_000;

function bytesToBase64(bytes: Uint8Array): string {
  let binary = "";
  for (let i = 0; i < bytes.length; i += 1) binary += String.fromCharCode(bytes[i]!);
  return btoa(binary);
}

export const kvProxy = createServerFn({ method: "POST" })
  .validator(proxyInput)
  .handler(async ({ data }): Promise<ProxyResult> => {
    const isRead = READS.has(data.path);
    if (data.method === "GET" && !isRead) {
      return { ok: false as const, status: 400, body: { error: "That read is not available." } };
    }
    if (data.method === "POST" && isRead) {
      return { ok: false as const, status: 400, body: { error: "That act is not available." } };
    }

    const url = new URL(`${BASE}/${data.path}`);
    if (url.origin !== BASE) {
      return { ok: false as const, status: 400, body: { error: "Refused." } };
    }
    if (data.query) {
      for (const [key, value] of Object.entries(data.query)) {
        if (value) url.searchParams.set(key, value);
      }
    }

    let payload: string | undefined;
    if (data.method === "POST") {
      payload = JSON.stringify(data.body ?? {});
      if (payload.length > MAX_JSON) {
        return {
          ok: false as const,
          status: 413,
          body: { error: "That file is too large to bring in from here." },
        };
      }
    }

    let res: Response;
    try {
      res = await fetch(url, {
        method: data.method,
        headers: payload
          ? { "content-type": "application/json", accept: "*/*" }
          : { accept: "*/*" },
        body: payload,
        redirect: "error",
        signal: AbortSignal.timeout(25_000),
      });
    } catch {
      return {
        ok: false as const,
        status: 0,
        body: { error: "The KV service is unreachable. Nothing is shown in its place." },
      };
    }

    const buf = new Uint8Array(await res.arrayBuffer());
    const contentType = res.headers.get("content-type") ?? "";
    if (data.path === "api/files/download" && res.ok && !contentType.includes("json")) {
      if (buf.byteLength > MAX_BIN) {
        return {
          ok: false as const,
          status: 413,
          body: { error: "That file is too large to view here." },
        };
      }
      return {
        ok: true as const,
        status: res.status,
        body: asJson({
          content_type: contentType || "application/octet-stream",
          base64: bytesToBase64(buf),
          bytes: buf.byteLength,
        }),
      };
    }

    const text = new TextDecoder().decode(buf);
    let parsed: unknown;
    try {
      parsed = text ? JSON.parse(text) : {};
    } catch {
      parsed = { error: text.slice(0, 280) || `The service answered ${res.status}.` };
    }
    if (!res.ok && parsed && typeof parsed === "object" && !("error" in parsed)) {
      parsed = { error: `The service answered ${res.status}.` };
    }
    return { ok: res.ok, status: res.status, body: asJson(parsed) };
  });

export class KvError extends Error {
  constructor(message: string) {
    super(message);
    this.name = "KvError";
  }
}

async function call<T>(input: ProxyInput): Promise<T> {
  let env: ProxyResult;
  try {
    env = await kvProxy({ data: input });
  } catch (error) {
    throw new KvError(
      error instanceof Error ? error.message : "The KV service is unreachable.",
    );
  }
  if (!env.ok) {
    const body = env.body;
    const message =
      body && typeof body === "object" && "error" in body && typeof body.error === "string"
        ? body.error
        : "The KV service is unreachable. Nothing is shown in its place.";
    throw new KvError(message);
  }
  return env.body as T;
}

export function recognize(handle: string) {
  return call<{ handle: string; recognized: boolean; kvs: RecognizedKV[] }>({
    path: "api/recognize",
    method: "POST",
    body: { handle },
  });
}

export function enter(handle: string, kvClass: string, deviceId: string, locationId: string) {
  return call<{
    kv_id: string;
    kv_class: string;
    reentry: boolean;
    standing: Standing;
    storage_connected?: boolean | null;
    device?: unknown;
  }>({
    path: "api/enter",
    method: "POST",
    body: {
      handle,
      kv_class: kvClass,
      device_id: deviceId,
      location_id: locationId,
    },
  });
}

export function locations() {
  return call<{ locations: LocationItem[]; providers: ProviderItem[] }>({
    path: "api/locations",
    method: "GET",
  });
}

export function customLocation(label: string, root: string) {
  return call<{
    registered: boolean;
    failure_code?: string | null;
    message?: string | null;
    location?: LocationItem | null;
  }>({
    path: "api/locations/custom",
    method: "POST",
    body: { label, root, developer: true },
  });
}

export function rundown(kvId: string, sinceSeq: number) {
  return call<{ kv_id: string; items: RundownItem[]; head_seq: number; new_count: number }>({
    path: "api/assistant/rundown",
    method: "GET",
    query: { kv_id: kvId, since_seq: String(sinceSeq) },
  });
}

export function signalInstall(kvId: string, deviceId: string, deviceAnchor: string | null) {
  const body: Record<string, unknown> = {
    kv_id: kvId,
    signal: "install",
    device_id: deviceId,
  };
  if (deviceAnchor) body.device_anchor = deviceAnchor;
  return call<{ standing: Standing }>({
    path: "api/device/signal",
    method: "POST",
    body,
  });
}

export function files(kvId: string) {
  return call<{ kv_id: string; files: ImportedFile[] }>({
    path: "api/files",
    method: "GET",
    query: { kv_id: kvId },
  });
}

export function importFile(kvId: string, filename: string, contentB64: string, source: string) {
  return call<{
    imported: string;
    idempotent_replay: boolean;
    sha256: string;
    bytes: number;
    evident?: string | null;
    dissolved?: string | null;
    rebuild_offer?: string | null;
    standing: Standing;
  }>({
    path: "api/files/import",
    method: "POST",
    body: {
      kv_id: kvId,
      filename,
      content_b64: contentB64,
      source,
      mode: "copy",
    },
  });
}

export function rebuildFile(kvId: string, actId: string) {
  return call<{
    imported: string;
    evident?: string | null;
    standing: Standing;
  }>({
    path: "api/files/rebuild",
    method: "POST",
    body: { kv_id: kvId, act_id: actId },
  });
}

export function downloadFile(kvId: string, actId: string) {
  return call<FilePayload>({
    path: "api/files/download",
    method: "GET",
    query: { kv_id: kvId, act_id: actId },
  });
}

export function recordAct(kvId: string, summary: string, kind: string) {
  return call<{ recorded: string; standing: Standing }>({
    path: "api/record",
    method: "POST",
    body: { kv_id: kvId, summary, kind },
  });
}

export function ask(kvId: string, question: string) {
  return call<{
    kv_id?: string | null;
    answered: boolean;
    answer: string;
    price_microusd: number;
    eos_born: boolean;
    source_act?: string | null;
    source_hash?: string | null;
  }>({
    path: "api/ask",
    method: "POST",
    body: { kv_id: kvId, question },
  });
}

export function projections(kvId: string) {
  return call<{ kv_id: string; projections: ProjectionItem[] }>({
    path: "api/projections",
    method: "GET",
    query: { kv_id: kvId },
  });
}

export function issueProjection(kvId: string, name: string, scope: string, actKinds: string) {
  return call<ProjectionItem>({
    path: "api/project",
    method: "POST",
    body: { kv_id: kvId, name, scope, act_kinds: actKinds },
  });
}

export function workspace() {
  return call<WorkspaceModel>({ path: "api/workspace", method: "GET" });
}

export function askAcross(kvIds: string[], question: string, tier: string) {
  return call<{
    answered: boolean;
    eos_born: boolean;
    expressed?: string[] | null;
    fee_shares_microusd?: Record<string, number> | null;
    reason?: string | null;
    workspace?: WorkspaceModel | null;
  }>({
    path: "api/ask_across",
    method: "POST",
    body: { kv_ids: kvIds, question, tier },
  });
}

export function expressNecessity() {
  return call<{ expressed?: string[] | null; workspace: WorkspaceModel }>({
    path: "api/workspace/express",
    method: "POST",
    body: {},
  });
}

export function postsAll(viewerKvId: string, includeOrgCompany: boolean) {
  return call<{ posts: PostItem[] }>({
    path: "api/posts/all",
    method: "GET",
    query: {
      viewer: viewerKvId,
      include_org_company: includeOrgCompany ? "1" : undefined,
    },
  });
}

export function notifications(kvId: string) {
  return call<{ kv_id: string; notifications: NotificationItem[] }>({
    path: "api/notifications",
    method: "GET",
    query: { kv_id: kvId },
  });
}

export function affiliations(kvId: string) {
  return call<{ kv_id: string; affiliations: Affiliation[] }>({
    path: "api/affiliations",
    method: "GET",
    query: { kv_id: kvId },
  });
}

export function knocks(kvId: string) {
  return call<{ kv_id: string; knocks: KnockItem[] }>({
    path: "api/knocks",
    method: "GET",
    query: { kv_id: kvId },
  });
}

export function admit(kvId: string, orgKvId: string) {
  return call<{ admitted: string; recorded: string; standing: Standing }>({
    path: "api/posts/admit",
    method: "POST",
    body: { kv_id: kvId, org_kv_id: orgKvId },
  });
}

export function publishPost(
  kvId: string,
  fileActId: string,
  expiresHours: number,
  copyPriceMicrousd: number,
) {
  return call<{ published: string; rule_hash: string; post?: PostItem | null }>({
    path: "api/posts/publish",
    method: "POST",
    body: {
      kv_id: kvId,
      file_act_id: fileActId,
      expires_hours: expiresHours,
      copy_price_microusd: copyPriceMicrousd,
    },
  });
}

export function interact(
  kvId: string,
  ownerKvId: string,
  ruleHash: string,
  postActId: string,
  kind: string,
  note?: string,
) {
  const body: Record<string, unknown> = {
    kv_id: kvId,
    owner_kv_id: ownerKvId,
    rule_hash: ruleHash,
    post_act_id: postActId,
    kind,
  };
  if (note) body.note = note;
  return call<{ recorded?: string | null; refused?: string | null; knocked?: boolean | null; standing: Standing }>({
    path: "api/posts/interact",
    method: "POST",
    body,
  });
}

export function copyPost(kvId: string, ownerKvId: string, ruleHash: string) {
  return call<{
    copy: {
      copied: boolean;
      reason?: string | null;
      expires_at?: string | null;
      price_microusd?: number | null;
    };
    standing: Standing;
  }>({
    path: "api/posts/copy",
    method: "POST",
    body: { kv_id: kvId, owner_kv_id: ownerKvId, rule_hash: ruleHash },
  });
}
