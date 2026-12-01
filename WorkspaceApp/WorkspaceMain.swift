import SwiftUI

@main
struct StegWorkspaceApp: App {
    @StateObject private var state = AppState(multiKV: true)

    var body: some Scene {
        WindowGroup {
            Group {
                if state.hasKV {
                    HomeView()
                } else {
                    WSEnterView()
                }
            }
            .environmentObject(state)
            .preferredColorScheme(.dark)
        }
    }
}
