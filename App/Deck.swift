import SwiftUI

// MARK: - The deck
//
// The home is a deck of cards under a pinned header. Each card is an
// app within the app - one capability the open KV stands behind.
// Cards are screen-sized; the deck moves one card at a time, never
// roll-scrolls. The header (who you are, which KV is open) and the
// bottom bar retract while a screen is moving and return when it
// stops. The bottom bar minimizes an open app back to the deck.

enum DeckApp: String, CaseIterable, Identifiable {
    case favs, mykv, stegva, projections, comms, workspace, stegbrowser, store, shared

    var id: String { rawValue }

    var title: String {
        switch self {
        case .favs: return "Favs"
        case .mykv: return "My KV"
        case .stegva: return "KV AI Assistant"
        case .projections: return "Projections"
        case .comms: return "Communications"
        case .workspace: return "StegWS"
        case .stegbrowser: return "StegBrowser"
        case .store: return "KV App Store"
        case .shared: return "Settings & More"
        }
    }

    var icon: String {
        switch self {
        case .favs: return "star.fill"
        case .mykv: return "archivebox"
        case .stegva: return "sparkles"
        case .projections: return "eye"
        case .comms: return "bubble.left.and.bubble.right.fill"
        case .workspace: return "point.3.connected.trianglepath.dotted"
        case .stegbrowser: return "globe"
        case .store: return "bag"
        case .shared: return "gearshape"
        }
    }

    var blurb: String {
        switch self {
        case .favs: return "The apps you live in, pinned by you."
        case .mykv: return "Your vault's standing, and recording what happens."
        case .stegva: return "Your vault's own assistant, as an app: off, free, or upgraded, on your terms."
        case .projections: return "Views of your record that stand while they replay to it."
        case .comms: return "Texts, phone, video, and the acts of other viewers on your projections."
        case .workspace: return "Coordination across your KVs: necessity, EOS, and the fee split across branches."
        case .stegbrowser: return "The native browser. Its open pages are its working set."
        case .store: return "Where apps join your deck. The store sells apps, and nothing else."
        case .shared: return "Settings, terms, and answers - the same for every vault."
        }
    }

    /// The store and the shared card are the house's: not adjustable.
    var fixed: Bool { self == .store || self == .shared }

    static var deckOrder: [DeckApp] {
        [.favs, .mykv, .stegva, .projections, .comms, .stegbrowser,
         .store, .shared]
    }
}

struct HomeView: View {
    @EnvironmentObject var state: AppState
    @State private var page = 0
    @State private var chrome = true
    @State private var chromeTimer: DispatchWorkItem?
    @State private var assistantShown = false
    @State private var assistantLocation = "your KV"

    private var deck: [DeckApp] {
        state.multiKV
            ? [.favs, .mykv, .stegva, .projections, .comms, .workspace,
               .stegbrowser, .store, .shared]
            : DeckApp.deckOrder
    }

    /// The Assistant stands at the lower right, the way the
    /// message icon does on many surfaces: one tap from inside
    /// anything, opening its conversation as an overlay. Its card
    /// stays its home; this is the same Assistant, present where
    /// the member already is. A choice of Off means no icon, and
    /// inside the Assistant's own app the icon would be redundant.
    private var assistantVisible: Bool {
        guard state.openApp != .stegva else { return false }
        let optionKey = "assistant_option_" + (state.kvId ?? "none")
        let choice = UserDefaults.standard.string(forKey: optionKey)
            ?? "Free"
        return choice != "Off"
    }

    private func phrase(for app: DeckApp) -> String {
        switch app {
        case .mykv: return "your KV"
        case .projections: return "your projections"
        case .comms: return "your communications"
        case .stegbrowser: return "the browser"
        case .store: return "the store"
        case .shared: return "settings"
        case .favs: return "your pinned apps"
        case .workspace: return "your workspace"
        case .stegva: return "your KV"
        }
    }

    var body: some View {
        ZStack(alignment: .bottomTrailing) {
            VStack(spacing: 0) {
                if chrome { header }
                Group {
                    if let app = state.openApp {
                        appContent(app)
                    } else {
                        deckView
                    }
                }
                .frame(maxWidth: .infinity, maxHeight: .infinity)
                if chrome { bottomBar }
            }
            if assistantVisible {
                Button {
                    assistantLocation = phrase(
                        for: state.openApp ?? deck[page])
                    assistantShown = true
                } label: {
                    Image(systemName: "message.fill")
                        .font(.title3)
                        .foregroundStyle(.white)
                        .padding(15)
                        .background(Circle().fill(Color.accentColor))
                        .shadow(radius: 4)
                }
                .padding(.trailing, 16)
                .padding(.bottom, 58)
            }
        }
        .animation(.easeInOut(duration: 0.25), value: chrome)
        .sheet(isPresented: $assistantShown) {
            AssistantSheetView(location: assistantLocation)
                .environmentObject(state)
        }
    }

    private func menuLabel(_ kv: RecognizedKV) -> String {
        var s = "\(kv.kvId) (\(kv.kvClass))"
        if let role = state.roles[kv.kvId] {
            s += " · \(role)"
        }
        return s
    }

    private var header: some View {
        VStack(alignment: .leading, spacing: 2) {
            Text("Welcome @\(state.handle)")
                .font(.title2.weight(.semibold))
            HStack(alignment: .firstTextBaseline) {
                Menu {
                    if state.multiKV {
                        ForEach(state.available, id: \.kvId) { kv in
                            Button {
                                state.switchKV(kv)
                            } label: {
                                Label(menuLabel(kv),
                                      systemImage: kv.kvId == state.kvId
                                          ? "checkmark" : "archivebox")
                            }
                            .disabled(!kv.storageConnected
                                      || kv.kvId == state.kvId)
                        }
                    } else {
                        Button { } label: {
                            Label(state.kvId ?? "",
                                  systemImage: "checkmark")
                        }
                    }
                    Button(role: .destructive) {
                        state.signOut()
                    } label: {
                        Label("Enter a different name",
                              systemImage: "person.crop.circle.badge.plus")
                    }
                } label: {
                    HStack(spacing: 4) {
                        Text(state.kvId ?? "")
                            .font(.subheadline)
                            .foregroundStyle(.secondary)
                        Image(systemName: "chevron.up.chevron.down")
                            .font(.caption2)
                            .foregroundStyle(.secondary)
                    }
                }
                Spacer()
                // The role in force for the open KV, on the right:
                // the role belongs to the relationship, and the
                // header never leaves which one you are acting
                // under to inference.
                if let role = state.currentRoleLabel {
                    Text(role)
                        .font(.subheadline.weight(.medium))
                }
            }
        }
        .frame(maxWidth: .infinity, alignment: .leading)
        .padding(.horizontal)
        .padding(.vertical, 8)
    }

    private var deckView: some View {
        GeometryReader { geo in
            TabView(selection: $page) {
                ForEach(Array(deck.enumerated()), id: \.offset) {
                    idx, app in
                    CardFace(app: app)
                        .frame(width: geo.size.height,
                               height: geo.size.width)
                        .rotationEffect(.degrees(-90))
                        .tag(idx)
                }
            }
            .tabViewStyle(.page(indexDisplayMode: .never))
            .frame(width: geo.size.height, height: geo.size.width)
            .rotationEffect(.degrees(90))
            .frame(width: geo.size.width, height: geo.size.height)
            .onChange(of: page) { _ in poke() }
        }
    }

    private var bottomBar: some View {
        HStack {
            Button {
                state.openApp = nil
            } label: {
                Label(state.openApp == nil ? "Deck" : "Minimize",
                      systemImage: "rectangle.stack")
            }
            .disabled(state.openApp == nil)
            Spacer()
            Text(state.openApp?.title ?? deck[page].title)
                .font(.footnote)
                .foregroundStyle(.secondary)
        }
        .padding(.horizontal)
        .padding(.vertical, 8)
    }

    @ViewBuilder
    private func appContent(_ app: DeckApp) -> some View {
        switch app {
        case .favs: FavsDetailView()
        case .mykv: KVHomeView()
        case .stegva: AssistantView()
        case .projections: ProjectionsView()
        case .comms: CommunicationsView()
        case .workspace: WorkspaceView()
        case .stegbrowser: BrowserView()
        case .store: StoreView()
        case .shared: SharedView()
        }
    }

    /// Movement retracts the chrome; stillness returns it.
    private func poke() {
        chrome = false
        chromeTimer?.cancel()
        let work = DispatchWorkItem { chrome = true }
        chromeTimer = work
        DispatchQueue.main.asyncAfter(deadline: .now() + 0.8,
                                      execute: work)
    }
}

struct CardFace: View {
    @EnvironmentObject var state: AppState
    let app: DeckApp

    var body: some View {
        VStack(spacing: 14) {
            Image(systemName: app.icon).font(.system(size: 44))
            Text(app.title).font(.title.weight(.semibold))
            Text(app.blurb)
                .font(.body)
                .foregroundStyle(.secondary)
                .multilineTextAlignment(.center)
            if app == .favs {
                favsList
            } else {
                if app == .stegva, state.assistantNewCount > 0 {
                    Text("\(state.assistantNewCount) new report\(state.assistantNewCount == 1 ? "" : "s")")
                        .font(.subheadline.weight(.semibold))
                        .padding(.horizontal, 10)
                        .padding(.vertical, 4)
                        .background(Color.accentColor.opacity(0.2))
                        .clipShape(Capsule())
                }
                Button("Open") { state.openApp = app }
                    .buttonStyle(.borderedProminent)
            }
        }
        .padding(28)
        .frame(maxWidth: .infinity, maxHeight: .infinity)
        .background(Color.secondary.opacity(0.12))
        .clipShape(RoundedRectangle(cornerRadius: 24))
        .padding(12)
        .contentShape(Rectangle())
        .onTapGesture { if app != .favs { state.openApp = app } }
        .contextMenu {
            if app != .favs {
                Button {
                    state.openApp = app
                } label: {
                    Label("Open", systemImage: "arrow.up.forward.app")
                }
            }
            if !app.fixed && app != .favs {
                Button {
                    state.toggleFav(app)
                } label: {
                    Label(state.favs.contains(app)
                          ? "Unpin from Favs" : "Pin to Favs",
                          systemImage: state.favs.contains(app)
                          ? "pin.slash" : "pin")
                }
            }
        }
    }

    private var favsList: some View {
        VStack(spacing: 10) {
            if state.favs.isEmpty && state.mykvPins.isEmpty {
                Text("Long-press any app card to pin it here.")
                    .foregroundStyle(.secondary)
                    .multilineTextAlignment(.center)
            }
            ForEach(state.favs) { fav in
                Button {
                    state.openApp = fav
                } label: {
                    HStack {
                        Image(systemName: fav.icon)
                        Text(fav.title)
                        Spacer()
                        Image(systemName: "chevron.right")
                            .foregroundStyle(.secondary)
                    }
                }
                .buttonStyle(.bordered)
            }
            ForEach(state.mykvPins, id: \.self) { pin in
                Button {
                    state.pendingMyKVApp = pin
                    state.openApp = .mykv
                } label: {
                    HStack {
                        Image(systemName: ContainerApp(
                            rawValue: pin)?.icon ?? "app")
                        Text(ContainerApp(rawValue: pin)?.title
                             ?? pin)
                        Spacer()
                        Image(systemName: "chevron.right")
                            .foregroundStyle(.secondary)
                    }
                }
                .buttonStyle(.bordered)
            }
        }
    }
}
