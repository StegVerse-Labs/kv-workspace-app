import SwiftUI

@main
struct KVWorkspaceApp: App {
    @StateObject private var state = AppState()

    var body: some Scene {
        WindowGroup {
            Group {
                if state.hasKV {
                    HomeView()
                } else {
                    EnterView()
                }
            }
            .environmentObject(state)
            .preferredColorScheme(.dark)
        }
    }
}

/// The member's session: which KV is open, which app in its deck is
/// open, and which apps are pinned to Favs. The record itself lives
/// at the KV's storage location; the app holds only this.
final class AppState: ObservableObject {
    @Published var kvId: String?
    @Published var standing: Standing?
    @Published var handle: String = ""
    @Published var openApp: DeckApp?
    @Published var favs: [DeckApp] {
        didSet {
            UserDefaults.standard.set(favs.map(\.rawValue),
                                      forKey: "deck_favs")
        }
    }

    var hasKV: Bool { kvId != nil }

    init() {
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

    func signOut() {
        kvId = nil
        standing = nil
        openApp = nil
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
