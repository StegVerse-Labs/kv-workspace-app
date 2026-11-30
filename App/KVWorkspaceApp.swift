import SwiftUI

@main
struct KVWorkspaceApp: App {
    @StateObject private var state = AppState()

    var body: some Scene {
        WindowGroup {
            TabView {
                EnterView()
                    .tabItem { Label("Enter", systemImage: "key") }
                KVView()
                    .tabItem { Label("My KV", systemImage: "archivebox") }
                ProjectionsView()
                    .tabItem { Label("Projections", systemImage: "eye") }
                WorkspaceView()
                    .tabItem { Label("Workspace", systemImage: "point.3.connected.trianglepath.dotted") }
            }
            .environmentObject(state)
            .preferredColorScheme(.dark)
        }
    }
}

/// The member's current KV, chosen at entry. The record itself lives
/// server-side; the app holds only which KV is open.
final class AppState: ObservableObject {
    @Published var kvId: String?
    @Published var standing: Standing?

    var hasKV: Bool { kvId != nil }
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
