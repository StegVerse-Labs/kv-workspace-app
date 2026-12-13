import { useEffect, useState } from "react";
import {
  admit,
  copyPost,
  files as loadFiles,
  interact,
  issueProjection,
  knocks as loadKnocks,
  postsAll,
  projections as loadProjections,
  publishPost,
} from "@/lib/kv/api";
import { useKv } from "@/lib/kv/store";
import { money, shortTs, type ImportedFile, type KnockItem, type PostItem, type ProjectionItem } from "@/lib/kv/types";
import { Button, Muted, Note, Panel, controlClass } from "@/components/workspace/ui";

export function ProjectionsScreen() {
  const kvId = useKv((s) => s.kvId);
  const [items, setItems] = useState<ProjectionItem[]>([]);
  const [posts, setPosts] = useState<PostItem[]>([]);
  const [ownFiles, setOwnFiles] = useState<ImportedFile[]>([]);
  const [door, setDoor] = useState<KnockItem[]>([]);
  const [name, setName] = useState("");
  const [scope, setScope] = useState("public");
  const [actKinds, setActKinds] = useState("");
  const [output, setOutput] = useState<string | null>(null);
  const [social, setSocial] = useState<string | null>(null);
  const [expiry, setExpiry] = useState(168);
  const [price, setPrice] = useState(50000);
  const [includeOrg, setIncludeOrg] = useState(false);
  const [drafts, setDrafts] = useState<Record<string, string>>({});

  useEffect(() => {
    void reload();
  }, [kvId, includeOrg]);

  async function reload() {
    if (!kvId) return;
    const [projectionResult, postResult, knockResult, fileResult] = await Promise.allSettled([
      loadProjections(kvId),
      postsAll(kvId, includeOrg),
      loadKnocks(kvId),
      loadFiles(kvId),
    ]);
    if (projectionResult.status === "fulfilled") setItems(projectionResult.value.projections);
    if (postResult.status === "fulfilled") setPosts(postResult.value.posts);
    if (knockResult.status === "fulfilled") setDoor(knockResult.value.knocks);
    if (fileResult.status === "fulfilled") setOwnFiles(fileResult.value.files);
  }

  async function issue() {
    if (!kvId) return;
    try {
      const result = await issueProjection(
        kvId,
        name.trim() || "Projection",
        scope,
        actKinds.trim(),
      );
      setOutput(`Issued: ${result.name ?? "Projection"} (${result.scope}), ${result.parts} parts, state ${result.state}.`);
      await reload();
    } catch (error) {
      setOutput(error instanceof Error ? error.message : "The projection was not issued.");
    }
  }

  async function act(post: PostItem, kind: string, note?: string) {
    if (!kvId || !post.owner_kv || !post.post_act_id) return;
    try {
      const result = await interact(kvId, post.owner_kv, post.rule_hash, post.post_act_id, kind, note);
      if (result.knocked) {
        setSocial(
          "Knocked. This KV has no affiliation with the post's owner, so the attempt stands recorded in its own KV and held for the owner's admission. Nothing was posted.",
        );
      } else if (result.refused) {
        setSocial("That interaction is not available.");
      } else {
        setSocial(null);
      }
      if (note) setDrafts((current) => ({ ...current, [post.rule_hash]: "" }));
      await reload();
    } catch (error) {
      setSocial(error instanceof Error ? error.message : "That interaction is not available.");
    }
  }

  async function copy(post: PostItem) {
    if (!kvId || !post.owner_kv) return;
    try {
      const result = await copyPost(kvId, post.owner_kv, post.rule_hash);
      setSocial(
        result.copy.copied
          ? `Copied under agreement. The copy carries the post's expiry: ${shortTs(result.copy.expires_at)}.`
          : `Copy refused: ${result.copy.reason ?? "not available"}.`,
      );
      await reload();
    } catch (error) {
      setSocial(error instanceof Error ? error.message : "Copy refused.");
    }
  }

  async function publish(file: ImportedFile) {
    if (!kvId) return;
    try {
      const result = await publishPost(kvId, file.act_id, expiry, price);
      setSocial(
        `Posted: ${file.filename ?? file.act_id}. Rule ${result.rule_hash.slice(0, 12)}…, state ${result.post?.state ?? "unknown"}.`,
      );
      await reload();
    } catch (error) {
      setSocial(error instanceof Error ? error.message : "The post was not published.");
    }
  }

  async function admitKnock(knock: KnockItem) {
    if (!kvId) return;
    try {
      await admit(kvId, knock.actor_kv);
      setSocial(
        `Admitted ${knock.actor_kv}. The admission is recorded in your KV; it can take part on your projections now.`,
      );
      await reload();
    } catch (error) {
      setSocial(error instanceof Error ? error.message : "The admission was refused.");
    }
  }

  return (
    <div className="min-h-0 flex-1 overflow-y-auto">
      <div className="flex flex-col gap-3 p-4">
        <Panel footer="A projection stands while it replays to your record. State is recomputed on every read.">
          {items.length === 0 ? <Muted>No projections yet in this KV.</Muted> : null}
          {items.map((item) => (
            <div key={item.rule_hash}>
              <p>
                {item.name ?? "Projection"} ({item.scope})
              </p>
              <p
                className={`text-sm ${item.state === "FRESH" ? "text-ok" : item.state === "STALE" ? "text-warn" : "text-bad"}`}
              >
                {item.parts} parts · state: {item.state}
              </p>
            </div>
          ))}
        </Panel>

        <Panel
          title="Public posts"
          footer="A public post is for viewing. What viewers leave on it stands in their own KV and appears here by reference."
        >
          <label className="flex min-h-11 items-center justify-between gap-3 text-sm">
            Include org and company posts
            <input
              type="checkbox"
              checked={includeOrg}
              onChange={(event) => setIncludeOrg(event.target.checked)}
            />
          </label>
          {posts.length === 0 ? <Muted>No public posts yet.</Muted> : null}
          {posts.map((post) => (
            <article key={post.rule_hash} className="rounded-xl bg-raised p-3">
              <p className="font-medium">{post.filename ?? "Post"}</p>
              <p className="text-sm text-muted">{caption(post, kvId)}</p>
              {post.state === "STANDING" ? (
                <div className="mt-2 flex flex-col gap-2">
                  <div className="flex flex-wrap gap-2">
                    <Button variant="quiet" onClick={() => void act(post, "like")}>
                      Like
                    </Button>
                    <Button variant="quiet" onClick={() => void act(post, "share")}>
                      Share
                    </Button>
                    {post.owner_kv !== kvId ? (
                      <Button variant="quiet" onClick={() => void copy(post)}>
                        {post.copy_price_microusd && post.copy_price_microusd > 0
                          ? `Copy (${money(post.copy_price_microusd)})`
                          : "Copy"}
                      </Button>
                    ) : null}
                  </div>
                  <div className="flex gap-2">
                    <input
                      className={controlClass}
                      placeholder="Add a comment"
                      value={drafts[post.rule_hash] ?? ""}
                      onChange={(event) =>
                        setDrafts((current) => ({ ...current, [post.rule_hash]: event.target.value }))
                      }
                    />
                    <Button
                      variant="quiet"
                      disabled={!(drafts[post.rule_hash] ?? "").trim()}
                      onClick={() => void act(post, "comment", (drafts[post.rule_hash] ?? "").trim())}
                    >
                      Post
                    </Button>
                  </div>
                </div>
              ) : null}
            </article>
          ))}
        </Panel>

        {door.length > 0 ? (
          <Panel
            title="Knocks at your door"
            footer="An organization with no affiliation to you tried to take part on your post. It is held off the page, recorded in its own KV. Admitting it is receipted in your record."
          >
            {door.map((knock) => (
              <div key={knock.act_id} className="flex items-center justify-between gap-3">
                <div>
                  <p className="text-sm">{knock.actor_kv}</p>
                  <p className="text-sm text-muted">
                    Tried to {knock.attempted_kind ?? "interact"} on your post
                    {knock.note ? `: ${knock.note}` : ""}
                    {knock.ts ? ` · ${shortTs(knock.ts)}` : ""}
                  </p>
                </div>
                <Button variant="quiet" onClick={() => void admitKnock(knock)}>
                  Admit
                </Button>
              </div>
            ))}
          </Panel>
        ) : null}

        <Panel
          title="Publish a post"
          footer="Every public post is posted with an expiry. Anything copied from it carries the same expiry and pays you under an agreement, tracked in the record."
        >
          <label className="text-sm text-muted">
            Posts expire after
            <select
              className={`${controlClass} mt-1`}
              value={expiry}
              onChange={(event) => setExpiry(Number(event.target.value))}
            >
              <option value={24}>24 hours</option>
              <option value={168}>7 days</option>
              <option value={720}>30 days</option>
            </select>
          </label>
          <label className="text-sm text-muted">
            A copy costs
            <select
              className={`${controlClass} mt-1`}
              value={price}
              onChange={(event) => setPrice(Number(event.target.value))}
            >
              <option value={0}>Free</option>
              <option value={50000}>$0.05</option>
            </select>
          </label>
          {ownFiles.length === 0 ? (
            <Muted>No files in this KV yet. Bring one in from My KV first.</Muted>
          ) : null}
          {ownFiles.map((file) => (
            <div key={file.act_id} className="flex items-center justify-between gap-3">
              <p className="truncate text-sm">{file.filename ?? file.act_id}</p>
              <Button variant="quiet" onClick={() => void publish(file)}>
                Post
              </Button>
            </div>
          ))}
        </Panel>

        {social ? <Note>{social}</Note> : null}

        <Panel title="Issue a projection">
          <input
            className={controlClass}
            placeholder="Name"
            value={name}
            onChange={(event) => setName(event.target.value)}
          />
          <select className={controlClass} value={scope} onChange={(event) => setScope(event.target.value)}>
            {["public", "private", "scoped", "compensable"].map((item) => (
              <option key={item}>{item}</option>
            ))}
          </select>
          <input
            className={controlClass}
            placeholder="Only these act kinds (optional)"
            value={actKinds}
            onChange={(event) => setActKinds(event.target.value)}
          />
          <Button onClick={() => void issue()}>Issue projection</Button>
          {output ? <Muted>{output}</Muted> : null}
        </Panel>
      </div>
    </div>
  );
}

function caption(post: PostItem, kvId: string | null) {
  const parts: string[] = [];
  if (post.owner_kv && post.owner_kv !== kvId) parts.push(`by ${post.owner_kv}`);
  parts.push(post.state.toLowerCase());
  if (post.expires_at) parts.push(`expires ${shortTs(post.expires_at)}`);
  if (post.copy_price_microusd && post.copy_price_microusd > 0) {
    parts.push(`copies ${money(post.copy_price_microusd)}`);
  }
  const counts = post.interactions;
  if (counts) {
    const bits: string[] = [];
    if (counts.like) bits.push(`${counts.like} likes`);
    if (counts.comment) bits.push(`${counts.comment} comments`);
    if (counts.share) bits.push(`${counts.share} shares`);
    if (counts.screenshot) bits.push(`${counts.screenshot} screenshots`);
    if (counts.copy) bits.push(`${counts.copy} copies`);
    if (bits.length) parts.push(bits.join(" · "));
  }
  return parts.join(" · ");
}
