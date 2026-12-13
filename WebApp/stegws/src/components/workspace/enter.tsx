import { useEffect, useRef, useState } from "react";
import { KvError, customLocation, enter, locations, recognize } from "@/lib/kv/api";
import { useKv } from "@/lib/kv/store";
import type { LocationItem, ProviderItem, RecognizedKV } from "@/lib/kv/types";
import { Button, Field, Muted, Note, controlClass } from "@/components/workspace/ui";

const DEFAULT_HANDLE = "Demo";

export function EnterScreen() {
  const booted = useKv((s) => s.booted);
  const savedHandle = useKv((s) => s.savedHandle);
  const deviceId = useKv((s) => s.deviceId);
  const noteRecognized = useKv((s) => s.noteRecognized);
  const openKv = useKv((s) => s.openKv);
  const adoptEntered = useKv((s) => s.adoptEntered);

  const [handle, setHandle] = useState(DEFAULT_HANDLE);
  const [busy, setBusy] = useState(false);
  const [searched, setSearched] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [installLocation, setInstallLocation] = useState("ecosystem");
  const [locs, setLocs] = useState<LocationItem[]>([]);
  const [providers, setProviders] = useState<ProviderItem[]>([]);
  const [showCustom, setShowCustom] = useState(false);
  const [customLabel, setCustomLabel] = useState("");
  const [customRoot, setCustomRoot] = useState("");
  const [locNote, setLocNote] = useState<string | null>(null);
  const auto = useRef(false);

  const available = useKv((s) => s.available);

  useEffect(() => {
    if (!booted || auto.current) return;
    auto.current = true;
    const name = savedHandle.trim() || DEFAULT_HANDLE;
    setHandle(name);
    void lookup(name);
  }, [booted, savedHandle]);

  useEffect(() => {
    if (!searched || available.length > 0) return;
    void loadLocations();
  }, [searched, available.length]);

  async function loadLocations() {
    try {
      const result = await locations();
      setLocs(result.locations);
      setProviders(result.providers);
      setInstallLocation((current) => {
        const still = result.locations.some(
          (loc) => loc.location_id === current && loc.connected,
        );
        return still
          ? current
          : (result.locations.find((loc) => loc.connected)?.location_id ?? "ecosystem");
      });
    } catch (error) {
      setLocNote(error instanceof KvError ? error.message : "Locations could not be read.");
    }
  }

  async function lookup(name = handle) {
    const trimmed = name.trim();
    if (!trimmed) return;
    setBusy(true);
    setMessage(null);
    try {
      const result = await recognize(trimmed);
      noteRecognized(result.kvs);
      setSearched(true);
      const openable = result.kvs.filter((kv) => kv.storage_connected);
      if (openable.length === 1 && result.kvs.length === 1) {
        openKv(openable[0], trimmed);
      }
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "The service is unreachable.");
    } finally {
      setBusy(false);
    }
  }

  function open(kv: RecognizedKV) {
    openKv(kv, handle.trim());
  }

  async function download() {
    const trimmed = handle.trim();
    if (!trimmed || !deviceId) return;
    setBusy(true);
    setMessage(null);
    try {
      const result = await enter(trimmed, "MyKV", deviceId, installLocation);
      adoptEntered(result.kv_id, result.standing, trimmed);
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "The service is unreachable.");
    } finally {
      setBusy(false);
    }
  }

  async function registerCustom() {
    setLocNote(null);
    try {
      const result = await customLocation(customLabel.trim(), customRoot.trim());
      if (result.registered && result.location) {
        setLocNote("Registered. Your KV can install there.");
        setInstallLocation(result.location.location_id);
        await loadLocations();
        setInstallLocation(result.location.location_id);
      } else {
        setLocNote(result.message ?? "That location does not qualify.");
      }
    } catch (error) {
      setLocNote(error instanceof Error ? error.message : "That location does not qualify.");
    }
  }

  const connected = locs.filter((loc) => loc.connected);
  const disconnected = providers.filter((provider) => !provider.connected);

  return (
    <div className="mx-auto flex min-h-dvh w-full max-w-md flex-col bg-bg">
      <div className="h-0.5 bg-brass" />
      <div className="flex flex-1 flex-col gap-6 px-5 py-8">
        <header className="flex flex-col gap-2">
          <p className="text-xs font-medium tracking-widest text-brass uppercase">
            KnowledgeVault
          </p>
          <h1 className="font-serif text-5xl leading-none font-medium text-fg">StegWS</h1>
          <p className="max-w-sm text-base text-muted">
            Your name only. This window opens any of your KVs. Connected storage is the
            verification.
          </p>
        </header>

        <form
          className="flex flex-col gap-3 rounded-2xl border border-line bg-surface p-4"
          onSubmit={(event) => {
            event.preventDefault();
            void lookup();
          }}
        >
          <Field label="Your name">
            <input
              className={controlClass}
              value={handle}
              autoCapitalize="none"
              autoCorrect="off"
              spellCheck={false}
              placeholder="The name the vault knows"
              onChange={(event) => setHandle(event.target.value)}
            />
          </Field>
          <Button type="submit" disabled={busy || handle.trim().length === 0}>
            {busy ? "Checking…" : "Enter"}
          </Button>
          <Muted>The name is a lookup, never a key. The record stays at the vault.</Muted>
        </form>

        {searched && available.length === 0 ? (
          <section className="flex flex-col gap-3 rounded-2xl border border-line bg-surface p-4">
            <h2 className="font-serif text-lg">Where your KV lives</h2>
            <Field label="Storage location">
              <select
                className={controlClass}
                value={installLocation}
                onChange={(event) => setInstallLocation(event.target.value)}
              >
                {connected.map((loc) => (
                  <option key={loc.location_id} value={loc.location_id}>
                    {loc.label}
                  </option>
                ))}
              </select>
            </Field>
            {disconnected.map((provider) => (
              <Muted key={provider.provider_id}>
                {provider.label} is not connected. Sign in to {provider.label} to use it as a
                location.
              </Muted>
            ))}
            <Button variant="quiet" type="button" onClick={() => setShowCustom((value) => !value)}>
              {showCustom ? "Hide developer options" : "Developer: custom location"}
            </Button>
            {showCustom ? (
              <div className="flex flex-col gap-3">
                <input
                  className={controlClass}
                  placeholder="Location name"
                  value={customLabel}
                  onChange={(event) => setCustomLabel(event.target.value)}
                />
                <input
                  className={controlClass}
                  placeholder="Full path on the host"
                  value={customRoot}
                  onChange={(event) => setCustomRoot(event.target.value)}
                />
                <Button
                  variant="quiet"
                  type="button"
                  disabled={!customLabel.trim() || !customRoot.trim()}
                  onClick={() => void registerCustom()}
                >
                  Register custom location
                </Button>
              </div>
            ) : null}
            {locNote ? <Muted>{locNote}</Muted> : null}
            <Muted>
              Your KV is installed at the root of the location you choose, and guarded by that
              location's own credentials.
            </Muted>
            <p className="text-sm text-fg">No KV stands under that name yet.</p>
            <Button type="button" disabled={busy} onClick={() => void download()}>
              Download your first KV
            </Button>
          </section>
        ) : null}

        {searched && available.length > 0 ? (
          <section className="flex flex-col gap-2">
            <h2 className="font-serif text-lg">Your KVs</h2>
            {available.map((kv) => (
              <button
                key={kv.kv_id}
                type="button"
                disabled={!kv.storage_connected}
                onClick={() => open(kv)}
                className="flex min-h-14 items-center justify-between gap-3 rounded-2xl border border-line bg-surface px-4 py-3 text-left disabled:opacity-50"
              >
                <span>
                  <span className="block font-medium text-fg">{kv.kv_id}</span>
                  <span className="block text-sm text-muted">{kv.kv_class}</span>
                </span>
                <span className={kv.storage_connected ? "text-sm text-ok" : "text-sm text-warn"}>
                  {kv.storage_connected ? "connected" : "connect storage"}
                </span>
              </button>
            ))}
            {available.some((kv) => !kv.storage_connected) ? (
              <Muted>
                A KV whose storage location is not connected cannot open. Please connect your KV
                storage location.
              </Muted>
            ) : null}
          </section>
        ) : null}

        {message ? <Note>{message}</Note> : null}
        <p className="mt-auto text-xs tracking-wide text-faint">mykv.stegverse.org</p>
      </div>
    </div>
  );
}
