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
