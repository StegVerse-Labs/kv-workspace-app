import SwiftUI

// MARK: - Favs, opened
//
// The Favs card opened full-screen: the member's pinned apps, each
// one tap from opening. Pin and unpin live on the cards' long-press.

struct FavsDetailView: View {
    @EnvironmentObject var state: AppState

    var body: some View {
        Form {
            if state.favs.isEmpty && state.mykvPins.isEmpty {
                Text("Nothing pinned yet. Long-press any app card to pin it here.")
                    .foregroundStyle(.secondary)
            }
            if !state.favs.isEmpty {
                Section {
                    ForEach(state.favs) { fav in
                        Button {
                            state.openApp = fav
                        } label: {
                            Label(fav.title, systemImage: fav.icon)
                        }
                    }
                }
            }
            if !state.mykvPins.isEmpty {
                Section("From My KV") {
                    ForEach(state.mykvPins, id: \.self) { pin in
                        Button {
                            state.pendingMyKVApp = pin
                            state.openApp = .mykv
                        } label: {
                            Label(ContainerApp(rawValue: pin)?.title
                                  ?? pin,
                                  systemImage: ContainerApp(
                                      rawValue: pin)?.icon ?? "app")
                        }
                    }
                }
            }
        }
    }
}

// MARK: - KV App Store
//
// The store is an app in a card, and it is not adjustable. The
// store sells apps, and nothing else: an app joins the deck only
// through the store, and only when the capability behind it is
// real. It manages no subscriptions - an app's own tiers, pricing,
// and options live in that app itself.

struct StoreView: View {
    @EnvironmentObject var state: AppState

    private let inDeck: [DeckApp] = [.mykv, .stegva, .projections,
                                     .comms, .stegbrowser]
    private let coming: [(String, String)] = [
        ("StegChat", "Messaging with other KV users"),
        ("StegTalk", "Voice connections with other KV users"),
        ("StegVid", "Video connections with other KV users"),
    ]
    private let kvFiles: [(String, String)] = [
        ("StegWord", "Documents"),
        ("StegExcel", "Sheets"),
    ]

    var body: some View {
        Form {
            Section("In your deck") {
                ForEach(inDeck) { app in
                    Label(app.title, systemImage: app.icon)
                }
            }
            Section {
                ForEach(coming, id: \.0) { item in
                    VStack(alignment: .leading, spacing: 2) {
                        Text(item.0)
                        Text(item.1)
                            .font(.footnote)
                            .foregroundStyle(.secondary)
                    }
                }
            } header: {
                Text("Coming to the store")
            } footer: {
                Text("These apps join the store when the capability behind them stands in the SDK. An app appears here as available only when it is real.")
            }
            Section {
                ForEach(kvFiles, id: \.0) { item in
                    VStack(alignment: .leading, spacing: 2) {
                        Text(item.0)
                        Text(item.1)
                            .font(.footnote)
                            .foregroundStyle(.secondary)
                    }
                }
            } header: {
                Text("These create and use your KV files")
            } footer: {
                Text("Files can also be brought into your KV from any other location - that option lives in the My KV app.")
            }
        }
    }

}

// MARK: - Settings & More (the shared card)
//
// The stuff all items share: a settings app, a terms app, an FAQ
// app, in one card. This card is not adjustable either.

struct SharedView: View {
    @EnvironmentObject var state: AppState

    var body: some View {
        Form {
            Section("Settings") {
                LabeledContent("Name", value: "@\(state.handle)")
                LabeledContent("Open KV", value: state.kvId ?? "")
                LabeledContent("Service", value: "mykv.stegverse.org")
                Button("Clear Favs") { state.favs = [] }
                Button(role: .destructive) {
                    state.signOut()
                } label: {
                    Text("Enter a different name")
                }
            }
            Section("Terms") {
                Text("Your vault, your record. The platform holds no funds and keeps no copy of your receipts: the chained record at your KV's storage location is the original, and every surface over it stands only while it replays to that record.")
                    .font(.footnote)
                Text("Apps join your deck only through the KV App Store, and only when the capability behind them is real.")
                    .font(.footnote)
            }
            Section("FAQ") {
                faq("What is a KV?",
                    "Your KnowledgeVault: a chained, receipted record that belongs to you, kept at its own storage location.")
                faq("Why did the app ask me to connect my storage?",
                    "Your name is a lookup, not a key. Entry checks that your vault's storage location is connected; that connection is the verification.")
                faq("What is a projection?",
                    "A view derived from your record. It stands while it replays to the record, and says so when it is stale.")
                faq("How many tokens does an Assistant tier include?",
                    "A tier is a monthly spend window, not a token pack: K0 Basic $10, K1 Standard $100, K2 Pro $500, K3 Developer $2,500, K4 Ecosystem $10,000. At the ecosystem's blended price of $3.875 per million tokens, those windows cover roughly 2.6 million, 26 million, 129 million, 645 million, and 2.6 billion tokens a month. Each tier also carries KV API keys: 1, 3, 5, 10, and up to 25. The tiers govern limits only, never what the Assistant can do.")
                faq("What happens to my KV when I get a new phone?",
                    "Your KV does not live in the phone; it stands at its storage location, and the app is a window into it. Your installs and backups are recorded in your KV, so an install after a backup is recognized as the continuation it is. Nothing about your record is lost with a device.")
            }
        }
    }

    private func faq(_ q: String, _ a: String) -> some View {
        VStack(alignment: .leading, spacing: 2) {
            Text(q).font(.subheadline.weight(.semibold))
            Text(a).font(.footnote).foregroundStyle(.secondary)
        }
    }
}
