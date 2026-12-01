import SwiftUI

/// The member's session: which KV is open, which app in its deck is
/// open, and which apps are pinned to Favs. Shared by both apps: the
/// single-KV app opens only the personal KV; the WorkSpace app opens
/// any KV and carries the recognized list for its header switcher.
/// The record itself lives at the KV's storage location; the app
/// holds only this.
final class AppState: ObservableObject {
    @Published var kvId: String?
    @Published var standing: Standing?
    @Published var handle: String = ""
    @Published var openApp: DeckApp?
    @Published var available: [RecognizedKV] = []
    @Published var favs: [DeckApp] {
        didSet {
            UserDefaults.standard.set(favs.map(\.rawValue),
                                      forKey: "deck_favs")
        }
    }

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
    }

    func toggleFav(_ app: DeckApp) {
        if favs.contains(app) {
            favs.removeAll { $0 == app }
        } else {
            favs.append(app)
        }
    }

    func switchKV(_ kv: RecognizedKV) {
        kvId = kv.kvId
        standing = kv.standing
        openApp = nil
    }

    func signOut() {
        kvId = nil
        standing = nil
        openApp = nil
        available = []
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
        }
    }
}
