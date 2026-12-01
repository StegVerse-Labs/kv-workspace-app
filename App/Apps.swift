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
// The store is an app in a card, and it is not adjustable. The
// store sells apps, and nothing else: an app joins the deck only
// through the store, and only when the capability behind it is
// real. It manages no subscriptions - an app's own tiers, pricing,
// and options live in that app itself.

struct StoreView: View {
    @EnvironmentObject var state: AppState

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
