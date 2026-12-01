import SwiftUI
import UIKit

// The app supports iOS 16; ContentUnavailableView requires iOS 17.
private struct NoKVOpenView: View {
    let systemImage: String

    var body: some View {
        VStack(spacing: 12) {
            Image(systemName: systemImage)
                .font(.largeTitle)
                .foregroundStyle(.secondary)
            Text("No KV open")
                .font(.title2.weight(.semibold))
            Text("Enter a KV first.")
                .foregroundStyle(.secondary)
        }
        .multilineTextAlignment(.center)
        .padding()
    }
}


// MARK: - Enter
//
// Entry is a name, and nothing else. The name is a lookup, never a
// credential: it elicits the check that the KV's storage location is
// connected. Connected is the verification. Not connected, the answer
// is "Please connect your KV storage location." and nothing opens.
// This app opens only a personal KV; a name standing over more KVs
// gets that stated plainly, with Continue or the WorkSpace app.

enum EntryPhase {
    case idle
    case connectStorage
    case download
    case multiKV(personal: RecognizedKV, others: [RecognizedKV])
    case noPersonal(others: [RecognizedKV])
}

struct EnterView: View {
    @EnvironmentObject var state: AppState
    @State private var handle = ""
    @State private var phase: EntryPhase = .idle
    @State private var message: String?
    @State private var busy = false

    var body: some View {
        NavigationStack {
            Form {
                Section {
                    TextField("Your name", text: $handle)
                        .textInputAutocapitalization(.never)
                        .autocorrectionDisabled()
                } footer: {
                    Text("Your name only. This app opens your personal KV.")
                }
                Button(busy ? "Checking..." : "Enter") { lookup() }
                    .disabled(busy || handle.trimmingCharacters(in: .whitespaces).isEmpty)
                switch phase {
                case .idle:
                    EmptyView()
                case .connectStorage:
                    Section {
                        Text("Please connect your KV storage location.")
                    }
                case .download:
                    Section {
                        Button("Download your KV") { download() }
                    }
                case .multiKV(let personal, let others):
                    Section {
                        Text("This app opens only a personal KV. Your name also stands over \(others.map(\.kvClass).joined(separator: ", ")). For all of your KVs, use the WorkSpace app.")
                        Button("Continue with your personal KV") { open(personal) }
                        WorkspaceAppButton()
                    }
                case .noPersonal(let others):
                    Section {
                        Text("This app opens only a personal KV. Your name stands over \(others.map(\.kvClass).joined(separator: ", ")), which need the WorkSpace app.")
                        WorkspaceAppButton()
                        Button("Download your KV") { download() }
                    }
                }
                if let message { Text(message) }
                if let s = state.standing {
                    Section("Standing") { StandingView(standing: s) }
                }
            }
            .navigationTitle("KV Workspace")
        }
        .task {
            if handle.isEmpty,
               let saved = UserDefaults.standard.string(
                   forKey: "last_handle"), !saved.isEmpty {
                handle = saved
                lookup()
            }
        }
    }

    private func lookup() {
        busy = true
        message = nil
        Task {
            defer { busy = false }
            do {
                let r = try await KVClient.shared.recognize(handle: handle)
                let personal = r.kvs.first { $0.kvClass == "MyKV" }
                let others = r.kvs.filter { $0.kvClass != "MyKV" }
                if let personal {
                    if !personal.storageConnected {
                        phase = .connectStorage
                    } else if others.isEmpty {
                        open(personal)
                    } else {
                        phase = .multiKV(personal: personal, others: others)
                    }
                } else if others.isEmpty {
                    phase = .download
                } else {
                    phase = .noPersonal(others: others)
                }
            } catch { message = error.localizedDescription }
        }
    }

    private func open(_ kv: RecognizedKV) {
        state.kvId = kv.kvId
        state.standing = kv.standing
        state.handle = handle
        UserDefaults.standard.set(handle, forKey: "last_handle")
        phase = .idle
        message = "Your KV stands."
    }

    private func download() {
        busy = true
        Task {
            defer { busy = false }
            do {
                let r = try await KVClient.shared.enter(handle: handle, kvClass: "MyKV")
                state.kvId = r.kvId
                state.standing = r.standing
                state.handle = handle
                UserDefaults.standard.set(handle, forKey: "last_handle")
                phase = .idle
                message = "Your KV stands."
            } catch { message = error.localizedDescription }
        }
    }
}

// MARK: - The WorkSpace app route
//
// Checks first whether the WorkSpace app is installed on this
// device: installed, it opens; not installed, it routes to the
// install - and only once the WorkSpace app's store record exists.

struct WorkspaceAppButton: View {
    @State private var note: String?

    private var installed: Bool {
        guard let u = URL(string: "stegworkspace://") else { return false }
        return UIApplication.shared.canOpenURL(u)
    }

    var body: some View {
        Button(installed ? "Open the WorkSpace app" : "Install the WorkSpace app") { act() }
        if let note { Text(note) }
    }

    private func act() {
        if installed, let u = URL(string: "stegworkspace://") {
            UIApplication.shared.open(u)
        } else if let store = KVClient.workspaceStoreURL {
            UIApplication.shared.open(store)
        } else {
            note = "The WorkSpace app is not installed on this device, and is not available to install yet."
        }
    }
}

// MARK: - My KV: standing + record

struct KVHomeView: View {
    @EnvironmentObject var state: AppState
    @State private var summary = ""
    @State private var kind = ""
    @State private var output: String?

    var body: some View {
        Group {
            if let s = state.standing {
                Form {
                    Section("Standing") { StandingView(standing: s) }
                    Section("Record an act") {
                        TextField("What happened, in one line", text: $summary)
                        TextField("Kind (optional)", text: $kind)
                            .textInputAutocapitalization(.never)
                            .autocorrectionDisabled()
                        Button("Record act") { record() }
                            .disabled(summary.trimmingCharacters(in: .whitespaces).isEmpty)
                    }
                    if let output { Section { Text(output) } }
                }
            } else {
                NoKVOpenView(systemImage: "archivebox")
            }
        }
    }

    private func record() {
        guard let kvId = state.kvId else { return }
        Task {
            do {
                let r = try await KVClient.shared.record(
                    kvId: kvId, summary: summary,
                    kind: kind.isEmpty ? "member_act" : kind)
                state.standing = r.standing
                summary = ""; kind = ""
                output = "Recorded as a receipt pair: \(r.recorded)"
            } catch { output = error.localizedDescription }
        }
    }
}

// MARK: - StegVA: ask over the KV's own record

struct AskView: View {
    @EnvironmentObject var state: AppState
    @State private var question = ""
    @State private var output: String?

    var body: some View {
        Form {
            Section {
                Text("StegVA is your vault's own assistant. It answers from this KV's record, and from nowhere else; a question the record does not hold is answered at price zero, and says so.")
                    .font(.footnote)
                    .foregroundStyle(.secondary)
            }
            Section("Ask") {
                TextField("What does my record hold about...", text: $question, axis: .vertical)
                Button("Ask") { ask() }
                    .disabled(question.trimmingCharacters(in: .whitespaces).isEmpty)
            }
            if let output { Section { Text(output) } }
        }
    }

    private func ask() {
        guard let kvId = state.kvId else { return }
        Task {
            do {
                let r = try await KVClient.shared.ask(kvId: kvId, question: question)
                output = "\(r.answer)\n(price: \(r.priceMicrousd) microUSD)"
            } catch { output = error.localizedDescription }
        }
    }
}

// MARK: - Projections

struct ProjectionsView: View {
    @EnvironmentObject var state: AppState
    @State private var items: [ProjectionItem] = []
    @State private var name = ""
    @State private var scope = "public"
    @State private var actKinds = ""
    @State private var output: String?

    var body: some View {
        Group {
            if state.hasKV {
                    Form {
                        Section {
                            if items.isEmpty {
                                Text("No projections yet in this KV.")
                                    .foregroundStyle(.secondary)
                            }
                            ForEach(items) { p in
                                VStack(alignment: .leading, spacing: 2) {
                                    Text("\(p.name ?? "Projection") (\(p.scope))")
                                    Text("\(p.parts) parts  |  state: \(p.state)")
                                        .font(.footnote)
                                        .foregroundStyle(p.state == "FRESH" ? .green
                                            : p.state == "STALE" ? .yellow : .red)
                                }
                            }
                        } footer: {
                            Text("A projection stands while it replays to your record. State is recomputed on every read.")
                        }
                        Section("Issue a projection") {
                            TextField("Name", text: $name)
                            Picker("Scope", selection: $scope) {
                                ForEach(["public", "private", "scoped", "compensable"], id: \.self) { Text($0) }
                            }
                            TextField("Only these act kinds (optional)", text: $actKinds)
                                .textInputAutocapitalization(.never)
                                .autocorrectionDisabled()
                            Button("Issue projection") { issue() }
                        }
                        if let output { Section { Text(output) } }
                    }
                } else {
                    NoKVOpenView(systemImage: "eye")
                }
        }
        .task { await load() }
    }

    private func load() async {
        guard let kvId = state.kvId else { return }
        if let r = try? await KVClient.shared.projections(kvId: kvId) {
            items = r.projections
        }
    }

    private func issue() {
        guard let kvId = state.kvId else { return }
        Task {
            do {
                let r = try await KVClient.shared.issueProjection(
                    kvId: kvId, name: name.isEmpty ? "Projection" : name,
                    scope: scope, actKinds: actKinds)
                output = "Issued: \(r.name) (\(r.scope)), \(r.parts) parts, state \(r.state)."
                await load()
            } catch { output = error.localizedDescription }
        }
    }
}

// MARK: - Workspace

struct WorkspaceView: View {
    @State private var ws: WorkspaceViewModel?
    @State private var selected: Set<String> = []
    @State private var question = ""
    @State private var tier = "E1"
    @State private var output: String?

    var body: some View {
        NavigationStack {
            Form {
                Section {
                    if let ws {
                        Text("KVs: \(ws.kvs.joined(separator: ", "))")
                        Text("EOS: \(ws.eosStanding ? "standing" : "not born")")
                        Text("Chains: interface \(ws.replay.interface), workspace \(ws.replay.workspace)")
                        if ws.necessities.isEmpty {
                            Text("Necessity uncovered: none standing")
                        } else {
                            ForEach(ws.necessities) { n in
                                Text("Necessity: \(n.requestActId) spans \(n.kvs.joined(separator: ", "))")
                            }
                        }
                    } else {
                        Text("Loading workspace...")
                    }
                } footer: {
                    Text("A question spanning two or more KVs submits a coordination request. The workspace evaluates the necessity from the record, the Assistant expresses it, EOS is born by the expression, and the crossing fee is charged once and split across the branches.")
                }
                if let ws, !ws.kvs.isEmpty {
                    Section("Ask across KVs") {
                        ForEach(ws.kvs, id: \.self) { kv in
                            Toggle(kv, isOn: Binding(
                                get: { selected.contains(kv) },
                                set: { on in
                                    if on { selected.insert(kv) } else { selected.remove(kv) }
                                }))
                        }
                        TextField("A question no single KV can answer alone", text: $question, axis: .vertical)
                        Picker("Coordination tier", selection: $tier) {
                            ForEach(["E0", "E1", "E2"], id: \.self) { Text($0) }
                        }
                        Button("Ask across") { askAcross() }
                            .disabled(selected.count < 2 || question.trimmingCharacters(in: .whitespaces).isEmpty)
                        Button("Express standing necessity") { express() }
                    }
                }
                if let output { Section { Text(output) } }
            }
            .navigationTitle("Workspace")
            .task { await load() }
            .refreshable { await load() }
        }
    }

    private func load() async {
        ws = try? await KVClient.shared.workspace()
    }

    private func askAcross() {
        Task {
            do {
                let r = try await KVClient.shared.askAcross(
                    kvIds: Array(selected), question: question, tier: tier)
                if r.answered {
                    let shares = (r.feeSharesMicrousd ?? [:])
                        .map { "\($0.key): \($0.value)" }.sorted().joined(separator: ", ")
                    output = "Necessity expressed: \((r.expressed ?? []).joined(separator: ", "))\nEOS born: \(r.eosBorn)\nFee split (microUSD): \(shares)"
                } else {
                    output = "No necessity stood: \(r.reason ?? "")"
                }
                await load()
            } catch { output = error.localizedDescription }
        }
    }

    private func express() {
        Task {
            do {
                let r = try await KVClient.shared.express()
                output = r.expressed.map { "Expressed: \($0.joined(separator: ", "))" }
                    ?? "No uncovered necessity stands. Silence is the correct answer."
                await load()
            } catch { output = error.localizedDescription }
        }
    }
}
