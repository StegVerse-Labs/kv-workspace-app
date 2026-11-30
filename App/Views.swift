import SwiftUI

private let kvClasses = ["MyKV", "OrgKV", "CompanyKV", "GovKV", "EDUKV"]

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

struct EnterView: View {
    @EnvironmentObject var state: AppState
    @State private var handle = ""
    @State private var kvClass = "MyKV"
    @State private var message: String?
    @State private var busy = false

    var body: some View {
        NavigationStack {
            Form {
                Section {
                    TextField("Your handle", text: $handle)
                        .textInputAutocapitalization(.never)
                        .autocorrectionDisabled()
                    Picker("Kind of Vault", selection: $kvClass) {
                        ForEach(kvClasses, id: \.self) { Text($0) }
                    }
                } footer: {
                    Text("One card. First entry stands your KV up as a transition. Re-entry returns the same KV.")
                }
                Button(busy ? "Entering..." : "Enter") { enter() }
                    .disabled(busy || handle.trimmingCharacters(in: .whitespaces).isEmpty)
                if let message { Text(message) }
                if let s = state.standing {
                    Section("Standing") { StandingView(standing: s) }
                }
            }
            .navigationTitle("KV Workspace")
        }
    }

    private func enter() {
        busy = true
        Task {
            defer { busy = false }
            do {
                let r = try await KVClient.shared.enter(handle: handle, kvClass: kvClass)
                state.kvId = r.kvId
                state.standing = r.standing
                message = r.reentry ? "Welcome back." : "Your KV stands."
            } catch { message = error.localizedDescription }
        }
    }
}

// MARK: - My KV: record + ask

struct KVView: View {
    @EnvironmentObject var state: AppState
    @State private var summary = ""
    @State private var kind = ""
    @State private var question = ""
    @State private var output: String?

    var body: some View {
        NavigationStack {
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
                        Section("Ask EOS, over this KV's own record only") {
                            TextField("What does my record hold about...", text: $question, axis: .vertical)
                            Button("Ask") { ask() }
                                .disabled(question.trimmingCharacters(in: .whitespaces).isEmpty)
                        }
                        if let output { Section { Text(output) } }
                    }
                } else {
                    NoKVOpenView(systemImage: "archivebox")
                }
            }
            .navigationTitle("My KV")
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
        NavigationStack {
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
            .navigationTitle("Projections")
            .task { await load() }
        }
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
