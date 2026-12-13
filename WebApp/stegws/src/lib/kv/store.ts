import { create } from "zustand";
import * as api from "@/lib/kv/api";
import {
  isContainerApp,
  isDeckApp,
  type DeckAppId,
  type RecognizedKV,
  type Standing,
} from "@/lib/kv/types";

function read(key: string): string | null {
  if (typeof window === "undefined") return null;
  try {
    return localStorage.getItem(key);
  } catch {
    return null;
  }
}

function write(key: string, value: string) {
  try {
    localStorage.setItem(key, value);
  } catch {
    /* the window still works; pins just will not survive a reload */
  }
}

function readList(key: string): string[] {
  const raw = read(key);
  if (!raw) return [];
  try {
    const parsed = JSON.parse(raw) as unknown;
    return Array.isArray(parsed) ? parsed.filter((item) => typeof item === "string") : [];
  } catch {
    return [];
  }
}

type KvState = {
  booted: boolean;
  deviceId: string;
  savedHandle: string;
  handle: string;
  kvId: string | null;
  standing: Standing | null;
  available: RecognizedKV[];
  roles: Record<string, string>;
  holderKvId: string | null;
  openApp: DeckAppId | null;
  favs: DeckAppId[];
  mykvPins: string[];
  pendingMyKVApp: string | null;
  assistantNewCount: number;
  boot: () => void;
  noteRecognized: (kvs: RecognizedKV[]) => void;
  openKv: (kv: RecognizedKV, handle: string) => void;
  adoptEntered: (kvId: string, standing: Standing, handle: string) => void;
  switchKV: (kv: RecognizedKV) => void;
  signOut: () => void;
  setOpenApp: (app: DeckAppId | null) => void;
  toggleFav: (app: DeckAppId) => void;
  toggleMyKVPin: (id: string) => void;
  setPendingMyKVApp: (id: string | null) => void;
  setStanding: (standing: Standing) => void;
  clearAssistantBadge: () => void;
};

async function refreshReports(kvId: string) {
  const seen = Number(read(`assistant_seen_${kvId}`) || 0);
  try {
    const report = await api.rundown(kvId, Number.isFinite(seen) ? seen : 0);
    if (useKv.getState().kvId === kvId) {
      useKv.setState({ assistantNewCount: report.new_count });
    }
  } catch {
    /* a missed rundown leaves the badge at zero rather than inventing reports */
  }
}

async function signal(kvId: string) {
  const { deviceId } = useKv.getState();
  if (!deviceId) return;
  const anchor = read(`anchor_${kvId}`);
  try {
    const result = await api.signalInstall(kvId, deviceId, anchor);
    if (useKv.getState().kvId !== kvId) return;
    useKv.setState({ standing: result.standing });
    if (result.standing.terminal_anchor) {
      write(`anchor_${kvId}`, result.standing.terminal_anchor);
    }
  } catch {
    /* the standing already in hand stays; the install is receipted when the service answers */
  }
}

async function mergeAffiliations(holder: string) {
  try {
    const result = await api.affiliations(holder);
    const state = useKv.getState();
    if (state.holderKvId !== holder) return;
    const roles = { ...state.roles };
    const available = [...state.available];
    for (const affiliation of result.affiliations) {
      roles[affiliation.kv_id] = affiliation.role_label;
      if (!available.some((kv) => kv.kv_id === affiliation.kv_id) && affiliation.standing) {
        available.push({
          kv_id: affiliation.kv_id,
          kv_class: affiliation.kv_class ?? "",
          storage_connected: affiliation.storage_connected ?? false,
          standing: affiliation.standing,
          viewer_role: affiliation.role,
          viewer_role_label: affiliation.role_label,
          location_id: affiliation.standing.location_id,
          location_label: affiliation.standing.location_label,
        });
      }
    }
    useKv.setState({ roles, available });
  } catch {
    /* the recognized list still stands if affiliations cannot be read */
  }
}

export const useKv = create<KvState>((set, get) => ({
  booted: false,
  deviceId: "",
  savedHandle: "",
  handle: "",
  kvId: null,
  standing: null,
  available: [],
  roles: {},
  holderKvId: null,
  openApp: null,
  favs: [],
  mykvPins: [],
  pendingMyKVApp: null,
  assistantNewCount: 0,

  boot: () => {
    if (get().booted) return;
    let deviceId = read("kv_device_id");
    if (!deviceId) {
      deviceId = crypto.randomUUID();
      write("kv_device_id", deviceId);
    }
    set({
      booted: true,
      deviceId,
      savedHandle: read("last_handle") ?? "",
      favs: readList("deck_favs").filter(isDeckApp),
      mykvPins: readList("mykv_pins").filter(isContainerApp),
    });
  },

  noteRecognized: (kvs) => {
    const holder = kvs.find((kv) => kv.kv_class === "MyKV")?.kv_id ?? null;
    const roles: Record<string, string> = {};
    for (const kv of kvs) {
      if (kv.viewer_role_label) roles[kv.kv_id] = kv.viewer_role_label;
    }
    if (holder) roles[holder] = "Owner";
    set({ available: kvs, holderKvId: holder, roles });
    if (holder) void mergeAffiliations(holder);
  },

  openKv: (kv, handle) => {
    write("last_handle", handle);
    set({
      kvId: kv.kv_id,
      standing: kv.standing ?? null,
      handle,
      openApp: null,
      savedHandle: handle,
      assistantNewCount: 0,
    });
    void signal(kv.kv_id);
    void refreshReports(kv.kv_id);
  },

  adoptEntered: (kvId, standing, handle) => {
    write("last_handle", handle);
    const roles = { ...get().roles, [kvId]: "Owner" };
    set({
      kvId,
      standing,
      handle,
      holderKvId: kvId,
      roles,
      openApp: null,
      savedHandle: handle,
    });
    if (standing.terminal_anchor) write(`anchor_${kvId}`, standing.terminal_anchor);
    void mergeAffiliations(kvId);
    void refreshReports(kvId);
  },

  switchKV: (kv) => {
    set({
      kvId: kv.kv_id,
      standing: kv.standing ?? null,
      openApp: null,
      assistantNewCount: 0,
    });
    void signal(kv.kv_id);
    void refreshReports(kv.kv_id);
  },

  signOut: () => {
    set({
      kvId: null,
      standing: null,
      openApp: null,
      available: [],
      holderKvId: null,
      roles: {},
      handle: "",
      assistantNewCount: 0,
      pendingMyKVApp: null,
    });
  },

  setOpenApp: (app) => set({ openApp: app }),

  toggleFav: (app) => {
    const favs = get().favs.includes(app)
      ? get().favs.filter((item) => item !== app)
      : [...get().favs, app];
    write("deck_favs", JSON.stringify(favs));
    set({ favs });
  },

  toggleMyKVPin: (id) => {
    const mykvPins = get().mykvPins.includes(id)
      ? get().mykvPins.filter((item) => item !== id)
      : [...get().mykvPins, id];
    write("mykv_pins", JSON.stringify(mykvPins));
    set({ mykvPins });
  },

  setPendingMyKVApp: (id) => set({ pendingMyKVApp: id }),
  setStanding: (standing) => set({ standing }),
  clearAssistantBadge: () => set({ assistantNewCount: 0 }),
}));

export function assistantOptionKey(kvId: string | null) {
  return `assistant_option_${kvId ?? "none"}`;
}

export function readAssistantOption(kvId: string | null) {
  return read(assistantOptionKey(kvId)) ?? "Free";
}

export function writeAssistantOption(kvId: string | null, option: string) {
  write(assistantOptionKey(kvId), option);
}

export function readSeen(kvId: string) {
  return Number(read(`assistant_seen_${kvId}`) || 0);
}

export function writeSeen(kvId: string, seq: number) {
  write(`assistant_seen_${kvId}`, String(seq));
}
