import SwiftUI

/// The member's session: which KV is open, which app in its deck is
/// open, and which apps are pinned to Favs. Shared by both apps: the
/// single-KV app opens only the personal KV; the WorkSpace app opens
/// any KV and carries the recognized list for its header switcher.
/// The record itself lives at the KV's storage location; the app
/// holds only this.
final class AppState: ObservableObject {
    @Published var kvId: String? {
        didSet { refreshAssistantReports() }
    }
    @Published var standing: Standing?

    /// How many of the Assistant's reports stand newer than the
    /// last time the member opened the Assistant - the badge on
    /// its deck card. Derived from the KV's own chain by the
    /// service; "seen" is only this device's reading mark.
    @Published var assistantNewCount: Int = 0

    func refreshAssistantReports() {
        guard let kvId else { assistantNewCount = 0; return }
        let seen = UserDefaults.standard.integer(
            forKey: "assistant_seen_\(kvId)")
        Task {
            if let r = try? await KVClient.shared.rundown(
                kvId: kvId, sinceSeq: seen) {
                self.assistantNewCount = r.newCount
            }
        }
    }
    @Published var handle: String = ""
    @Published var openApp: DeckApp?
    @Published var available: [RecognizedKV] = []

    /// The holder's own personal KV in this session, and the role
    /// in force for every KV they can open. The role belongs to
    /// the relationship: Owner in their own KV, Co-Owner in the
    /// family KV, Member in an org they belong to. The header
    /// shows the open KV's role, on the right.
    @Published var holderKvId: String?
    @Published var roles: [String: String] = [:]

    var currentRoleLabel: String? {
        guard let kvId else { return nil }
        return roles[kvId]
    }

    /// Take the recognized list from an entry lookup: seed the
    /// roles from it, fix the holder as the personal KV in it,
    /// then merge in every KV the holder is affiliated with, so
    /// the switcher offers any KV they hold a role in.
    func noteRecognized(_ kvs: [RecognizedKV]) {
        available = kvs
        holderKvId = kvs.first { $0.kvClass == "MyKV" }?.kvId
        roles = [:]
        for kv in kvs {
            if let label = kv.viewerRoleLabel {
                roles[kv.kvId] = label
            }
        }
        if let holder = holderKvId {
            roles[holder] = "Owner"
            mergeAffiliations(holder: holder)
        }
    }

    /// A direct open of the holder's own KV, with no recognized
    /// list in hand (the single-KV app's download route).
    func noteHolder(_ kvId: String) {
        holderKvId = kvId
        roles[kvId] = "Owner"
        mergeAffiliations(holder: kvId)
    }

    private func mergeAffiliations(holder: String) {
        Task {
            guard let r = try? await KVClient.shared
                .affiliations(kvId: holder) else { return }
            for a in r.affiliations {
                self.roles[a.kvId] = a.roleLabel
                if !self.available.contains(
                    where: { $0.kvId == a.kvId }),
                   let standing = a.standing {
                    self.available.append(RecognizedKV(
                        kvId: a.kvId,
                        kvClass: a.kvClass ?? "",
                        storageConnected:
                            a.storageConnected ?? false,
                        standing: standing,
                        viewerRole: a.role,
                        viewerRoleLabel: a.roleLabel,
                        locationId: standing.locationId,
                        locationLabel: standing.locationLabel))
                }
            }
        }
    }
    @Published var favs: [DeckApp] {
        didSet {
            UserDefaults.standard.set(favs.map(\.rawValue),
                                      forKey: "deck_favs")
        }
    }

    /// Apps inside the My KV container, pinned to Favs by the
    /// member. The container itself is never pinned; its apps are.
    @Published var mykvPins: [String] {
        didSet {
            UserDefaults.standard.set(mykvPins, forKey: "mykv_pins")
        }
    }

    /// A container app Favs has asked My KV to open at. My KV
    /// consumes it when it appears and clears it.
    @Published var pendingMyKVApp: String?

    /// True in the WorkSpace app: any KV may open, the header
    /// switches across all of them, and the deck carries the
    /// coordination card. False in the single-KV app.
    let multiKV: Bool

    var hasKV: Bool { kvId != nil }

    init(multiKV: Bool = false) {
        self.multiKV = multiKV
        let saved = UserDefaults.standard.stringArray(forKey: "deck_favs")
            ?? []
        favs = saved.compactMap(DeckApp.init(rawValue:))
        mykvPins = UserDefaults.standard.stringArray(
            forKey: "mykv_pins") ?? []
    }

    func toggleFav(_ app: DeckApp) {
        if favs.contains(app) {
            favs.removeAll { $0 == app }
        } else {
            favs.append(app)
        }
    }

    func toggleMyKVPin(_ id: String) {
        if mykvPins.contains(id) {
            mykvPins.removeAll { $0 == id }
        } else {
            mykvPins.append(id)
        }
    }

    func switchKV(_ kv: RecognizedKV) {
        kvId = kv.kvId
        standing = kv.standing
        openApp = nil
        // Switching to a KV on this device is an opening too: the
        // install signal is receipted in that KV's record.
        let presented = UserDefaults.standard.string(
            forKey: "anchor_\(kv.kvId)")
        Task {
            if let r = try? await KVClient.shared.signalInstall(
                kvId: kv.kvId, deviceAnchor: presented) {
                if self.kvId == kv.kvId { self.standing = r.standing }
                if let a = r.standing.terminalAnchor {
                    UserDefaults.standard.set(
                        a, forKey: "anchor_\(kv.kvId)")
                }
            }
        }
    }

    func signOut() {
        kvId = nil
        standing = nil
        openApp = nil
        available = []
        holderKvId = nil
        roles = [:]
    }
}

struct StandingView: View {
    let standing: Standing

    var body: some View {
        VStack(alignment: .leading, spacing: 4) {
            Text(standing.kvId).font(.headline)
            Text("Receipts: \(standing.receipts)  |  Open follow-ups: \(standing.followupsOpen)")
            if let v = standing.chainVerdict {
                Text("Chain: \(v) (\(standing.chainEntries ?? 0) entries)")
            }
            if let a = standing.terminalAnchor {
                Text("Anchor: \(String(a.prefix(16)))...")
                    .font(.footnote.monospaced()).foregroundStyle(.secondary)
            }
            if let loc = standing.locationLabel {
                Text("Location: \(loc)")
                    .font(.footnote).foregroundStyle(.secondary)
            }
        }
    }
}
