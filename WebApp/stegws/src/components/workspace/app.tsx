import { useEffect } from "react";
import { EnterScreen } from "@/components/workspace/enter";
import { HomeScreen } from "@/components/workspace/home";
import { useKv } from "@/lib/kv/store";

export function WorkspaceApp() {
  const booted = useKv((s) => s.booted);
  const boot = useKv((s) => s.boot);
  const kvId = useKv((s) => s.kvId);

  useEffect(() => {
    boot();
  }, [boot]);

  if (!booted || !kvId) return <EnterScreen />;
  return <HomeScreen />;
}
