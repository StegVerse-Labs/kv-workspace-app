export type DeviceStanding = {
  device_id: string;
  installs: number;
  backups: number;
  rollbacks: number;
  open_expectation?: string | null;
  last_known_anchor?: string | null;
  freshness: string;
};

export type Continuity = {
  devices: Record<string, DeviceStanding>;
  device_count: number;
  total_backups: number;
  total_installs: number;
  total_rollbacks: number;
};

export type Standing = {
  kv_id: string;
  receipts: number;
  followups_open: number;
  chain_verdict?: string | null;
  chain_entries?: number | null;
  terminal_anchor?: string | null;
  continuity?: Continuity | null;
  location_id?: string | null;
  location_label?: string | null;
  as_of?: string | null;
};

export type RecognizedKV = {
  kv_id: string;
  kv_class: string;
  storage_connected: boolean;
  standing?: Standing | null;
  viewer_role?: string | null;
  viewer_role_label?: string | null;
  location_id?: string | null;
  location_label?: string | null;
};

export type LocationItem = {
  location_id: string;
  label: string;
  provider_id: string;
  connected: boolean;
};

export type ProviderItem = {
  provider_id: string;
  label: string;
  connected: boolean;
  locations: LocationItem[];
};

export type ImportedFile = {
  act_id: string;
  filename?: string | null;
  sha256?: string | null;
  bytes?: number | null;
  source?: string | null;
  mode?: string | null;
  content_kind?: string | null;
  content_format?: string | null;
  evident?: string | null;
  dissolved?: string | null;
  rebuild_offer?: string | null;
  ts?: string | null;
};

export type RundownItem = {
  act_id: string;
  seq?: number | null;
  ts?: string | null;
  act_kind: string;
  category: string;
  headline: string;
};

export type Affiliation = {
  kv_id: string;
  role: string;
  role_label: string;
  kv_class?: string | null;
  storage_connected?: boolean | null;
  standing?: Standing | null;
};

export type ProjectionItem = {
  name?: string | null;
  scope: string;
  rule_hash: string;
  content_hash: string;
  parts: number;
  state: string;
  stands?: boolean | null;
  fresh?: boolean | null;
};

export type PostInteractions = {
  view: number;
  like: number;
  comment: number;
  share: number;
  screenshot: number;
  copy: number;
};

export type PostItem = {
  post_act_id?: string | null;
  owner_kv?: string | null;
  filename?: string | null;
  file_act_id?: string | null;
  rule_hash: string;
  expires_at?: string | null;
  copy_price_microusd?: number | null;
  stands?: boolean | null;
  expired?: boolean | null;
  state: string;
  frame_head?: string | null;
  interactions?: PostInteractions | null;
  posted_ts?: string | null;
};

export type NotificationItem = {
  actor_kv: string;
  kind: string;
  act_id: string;
  post_act_id?: string | null;
  projection_rule_hash?: string | null;
  note?: string | null;
  file_act_id?: string | null;
  summary?: string | null;
  ts?: string | null;
};

export type KnockItem = {
  actor_kv: string;
  act_id: string;
  attempted_kind?: string | null;
  post_act_id?: string | null;
  projection_rule_hash?: string | null;
  note?: string | null;
  ts?: string | null;
};

export type Necessity = {
  request_act_id: string;
  expressed_by: string;
  kvs: string[];
  evidence_hash: string;
};

export type WorkspaceModel = {
  kvs: string[];
  eos_standing: boolean;
  necessities: Necessity[];
  fee_tiers_microusd: Record<string, number>;
  replay: {
    interface: string;
    workspace: string;
    kvs: Record<string, string>;
  };
};

export type FilePayload = {
  content_type: string;
  base64: string;
  bytes: number;
};

export const DECK = [
  "favs",
  "mykv",
  "stegva",
  "projections",
  "comms",
  "workspace",
  "stegbrowser",
  "store",
  "shared",
] as const;

export type DeckAppId = (typeof DECK)[number];

export const DECK_META: Record<
  DeckAppId,
  { title: string; blurb: string; fixed?: boolean }
> = {
  favs: { title: "Favs", blurb: "The apps you live in, pinned by you." },
  mykv: { title: "My KV", blurb: "Your vault's standing, and recording what happens." },
  stegva: {
    title: "KV Assistant",
    blurb: "Your vault's own assistant, as an app: off, free, or upgraded, on your terms.",
  },
  projections: {
    title: "Projections",
    blurb: "Views of your record that stand while they replay to it.",
  },
  comms: {
    title: "Communications",
    blurb: "Texts, phone, video, and the acts of other viewers on your projections.",
  },
  workspace: {
    title: "StegWS",
    blurb: "Coordination across your KVs: necessity, EOS, and the fee split across branches.",
  },
  stegbrowser: {
    title: "StegBrowser",
    blurb: "The native browser. Its open pages are its working set.",
  },
  store: {
    title: "KV App Store",
    blurb: "Where apps join your deck. The store sells apps, and nothing else.",
    fixed: true,
  },
  shared: {
    title: "Settings & More",
    blurb: "Settings, terms, and answers — the same for every vault.",
    fixed: true,
  },
};

export const CONTAINER = [
  "info",
  "contacts",
  "photos",
  "music",
  "videos",
  "documents",
  "files",
  "transfer",
  "myva",
] as const;

export type ContainerAppId = (typeof CONTAINER)[number];

export const CONTAINER_META: Record<
  ContainerAppId,
  { title: string; kind?: string; empty: string }
> = {
  info: { title: "My Info", empty: "Nothing here yet." },
  contacts: {
    title: "Contacts",
    kind: "contact",
    empty: "No contacts in your KV yet. Contact cards you bring in will stand here.",
  },
  photos: {
    title: "Photos",
    kind: "photo",
    empty: "No photos in your KV yet. Photos you bring in will stand here.",
  },
  music: {
    title: "Music",
    kind: "audio",
    empty: "No music in your KV yet. Songs and recordings you bring in will stand here.",
  },
  videos: {
    title: "Videos",
    kind: "video",
    empty: "No videos in your KV yet. Videos you bring in will stand here.",
  },
  documents: {
    title: "Documents",
    kind: "document",
    empty: "No documents in your KV yet. Documents you bring in will stand here.",
  },
  files: {
    title: "Files",
    empty: "No files in your KV yet. Bring one in with Transfer, and it will stand here.",
  },
  transfer: { title: "Transfer", empty: "Nothing here yet." },
  myva: { title: "MyVA", empty: "Nothing here yet." },
};

export function phraseFor(app: DeckAppId): string {
  switch (app) {
    case "mykv":
      return "your KV";
    case "projections":
      return "your projections";
    case "comms":
      return "your communications";
    case "stegbrowser":
      return "the browser";
    case "store":
      return "the store";
    case "shared":
      return "settings";
    case "favs":
      return "your pinned apps";
    case "workspace":
      return "your workspace";
    default:
      return "your KV";
  }
}

export function shortTs(iso?: string | null): string {
  if (!iso) return "";
  return iso.slice(0, 16).replace("T", " ");
}

export function money(microusd: number): string {
  return `$${(microusd / 1_000_000).toFixed(2)}`;
}

export function isDeckApp(value: string): value is DeckAppId {
  return (DECK as readonly string[]).includes(value);
}

export function isContainerApp(value: string): value is ContainerAppId {
  return (CONTAINER as readonly string[]).includes(value);
}
