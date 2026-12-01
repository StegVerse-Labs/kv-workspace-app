import SwiftUI

// MARK: - Favs, opened
//
// The Favs card opened full-screen: the member's pinned apps, each
// one tap from opening. Pin and unpin live on the cards' long-press.

struct FavsDetailView: View {
    @EnvironmentObject var state: AppState

    var body: some View {
        Form {
            if state.favs.isEmpty {
                Text("Nothing pinned yet. Long-press any app card to pin it here.")
                    .foregroundStyle(.secondary)
            } else {
                ForEach(state.favs) { fav in
                    Button {
                        state.openApp = fav
                    } label: {
                        Label(fav.title, systemImage: fav.icon)
                    }
                }
            }
        }
    }
}

// MARK: - KV App Store
//
// The store is an app in a card, and it is not adjustable. Free and
// paid apps live here; an app joins the deck only through the store,
// and only when the capability behind it is real. Each subscription
// is an app here too: reviewed in detail, upgraded or downgraded at
// any time, in the app - never in a browser.

struct StoreView: View {
    @EnvironmentObject var state: AppState
    @State private var tier = "K0"
    @State private var output: String?

    private let tiers = ["K0", "K1", "K2", "K3", "K4"]
    private let tierDetail: [String: String] = [
        "K0": "K0 - $10/mo of token use, 1 KV API key.",
        "K1": "K1 - $100/mo of token use, 3 KV API keys.",
        "K2": "K2 - $500/mo of token use, 5 KV API keys.",
        "K3": "K3 Developer - $2,500/mo of token use, 10 KV API keys, programmatic bridge access.",
        "K4": "K4 - $10,000/mo of token use, 25 KV API keys.",
    ]
    private let inDeck: [DeckApp] = [.mykv, .stegva, .projections,
                                     .stegbrowser]
    private let coming: [(String, String)] = [
        ("StegChat", "Conversations over your record"),
        ("StegTalk", "Voice, over your record"),
        ("StegWord", "Documents in your vault"),
        ("StegExcel", "Sheets in your vault"),
    ]

    var body: some View {
        Form {
            Section("In your deck") {
                ForEach(inDeck) { app in
                    Label(app.title, systemImage: app.icon)
                }
            }
            Section {
                Text("Your KV Assistant subscription lives here. Review it in detail, and upgrade or downgrade at any time.")
                    .font(.footnote)
                    .foregroundStyle(.secondary)
                Picker("Assistant tier", selection: $tier) {
                    ForEach(tiers, id: \.self) { Text($0) }
                }
                Text(tierDetail[tier] ?? "")
                    .font(.footnote)
                    .foregroundStyle(.secondary)
                Button("Record this change in my KV") { change() }
                if let output { Text(output) }
            } header: {
                Text("Subscriptions")
            } footer: {
                Text("Tiers govern limits only - spend windows and key counts - never what the Assistant can do. A change is receipted in your KV; nothing is charged here.")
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
        }
    }

    private func change() {
        guard let kvId = state.kvId else { return }
        Task {
            do {
                let r = try await KVClient.shared.record(
                    kvId: kvId,
                    summary: "Assistant subscription set to \(tier)",
                    kind: "subscription_change")
                state.standing = r.standing
                output = "Receipted in your KV: \(r.recorded)"
            } catch { output = error.localizedDescription }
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
