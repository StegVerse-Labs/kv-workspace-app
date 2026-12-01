import SwiftUI
import UIKit
import UniformTypeIdentifiers
import QuickLook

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
// gets that stated plainly, with Continue or the StegWS app.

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
                        Text("This app opens only a personal KV. Your name also stands over \(others.map(\.kvClass).joined(separator: ", ")). For all of your KVs, use the StegWS app.")
                        Button("Continue with your personal KV") { open(personal) }
                        WorkspaceAppButton()
                    }
                case .noPersonal(let others):
                    Section {
                        Text("This app opens only a personal KV. Your name stands over \(others.map(\.kvClass).joined(separator: ", ")), which need the StegWS app.")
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
        // Opening a KV on this device is an install in the KV's
        // record: the device presents the last anchor it saw, and
        // the signal is read against the node's standing - an open
        // backup expectation, a continuation, or an unmatched
        // install, recorded either way.
        let presented = UserDefaults.standard.string(
            forKey: "anchor_\(kv.kvId)")
        Task {
            if let r = try? await KVClient.shared.signalInstall(
                kvId: kv.kvId, deviceAnchor: presented) {
                state.standing = r.standing
                if let a = r.standing.terminalAnchor {
                    UserDefaults.standard.set(
                        a, forKey: "anchor_\(kv.kvId)")
                }
            }
        }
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
                if let a = r.standing.terminalAnchor {
                    UserDefaults.standard.set(
                        a, forKey: "anchor_\(r.kvId)")
                }
                phase = .idle
                message = "Your KV stands."
            } catch { message = error.localizedDescription }
        }
    }
}

// MARK: - The StegWS app route
//
// Checks first whether the StegWS app is installed on this
// device: installed, it opens; not installed, it routes to the
// install - and only once the StegWS app's store record exists.

struct WorkspaceAppButton: View {
    @State private var note: String?

    private var installed: Bool {
        guard let u = URL(string: "stegworkspace://") else { return false }
        return UIApplication.shared.canOpenURL(u)
    }

    var body: some View {
        Button(installed ? "Open the StegWS app" : "Install the StegWS app") { act() }
        if let note { Text(note) }
    }

    private func act() {
        if installed, let u = URL(string: "stegworkspace://") {
            UIApplication.shared.open(u)
        } else if let store = KVClient.workspaceStoreURL {
            UIApplication.shared.open(store)
        } else {
            note = "The StegWS app is not installed on this device, and is not available to install yet."
        }
    }
}

// MARK: - My KV: standing + record

/// A downloaded file ready to be shown by the system viewer.
struct PreviewFile: Identifiable {
    let id = UUID()
    let url: URL
}

/// The system preview (QuickLook): PDFs render, images show,
/// text reads - the viewer suited to the file's own kind.
struct QuickLookPreview: UIViewControllerRepresentable {
    let url: URL

    func makeUIViewController(context: Context) -> QLPreviewController {
        let controller = QLPreviewController()
        controller.dataSource = context.coordinator
        return controller
    }

    func updateUIViewController(_ controller: QLPreviewController,
                                context: Context) {}

    func makeCoordinator() -> Coordinator { Coordinator(url: url) }

    final class Coordinator: NSObject, QLPreviewControllerDataSource {
        let url: URL
        init(url: URL) { self.url = url }
        func numberOfPreviewItems(
            in controller: QLPreviewController) -> Int { 1 }
        func previewController(_ controller: QLPreviewController,
                               previewItemAt index: Int) -> QLPreviewItem {
            url as NSURL
        }
    }
}

struct KVHomeView: View {
    @EnvironmentObject var state: AppState
    @State private var summary = ""
    @State private var kind = ""
    @State private var output: String?
    @State private var files: [ImportedFile] = []
    @State private var importing = false
    @State private var fileOutput: String?
    @State private var previewItem: PreviewFile?

    var body: some View {
        Group {
            if let s = state.standing {
                Form {
                    Section("Standing") { StandingView(standing: s) }
                    if let c = s.continuity,
                       let d = c.devices[KVClient.deviceId] {
                        Section("This device") {
                            Text("Backups recorded: \(d.backups)")
                            Text("Installs recorded: \(d.installs)")
                            Text("This device's view: \(d.freshness.lowercased())")
                            if d.openExpectation != nil {
                                Text("A backup stands with no install after it yet - expected, not required.")
                                    .font(.footnote)
                                    .foregroundStyle(.secondary)
                            }
                        }
                    }
                    Section("Record an act") {
                        TextField("What happened, in one line", text: $summary)
                        TextField("Kind (optional)", text: $kind)
                            .textInputAutocapitalization(.never)
                            .autocorrectionDisabled()
                        Button("Record act") { record() }
                            .disabled(summary.trimmingCharacters(in: .whitespaces).isEmpty)
                    }
                    Section {
                        if files.isEmpty {
                            Text("No files in your KV yet.")
                                .foregroundStyle(.secondary)
                        }
                        ForEach(files) { f in
                            Button { openFile(f) } label: {
                                VStack(alignment: .leading, spacing: 2) {
                                    Text(f.filename ?? "file")
                                        .foregroundStyle(.primary)
                                    Text("\(f.bytes ?? 0) bytes, brought in from \(f.source ?? "another location")")
                                        .font(.footnote)
                                        .foregroundStyle(.secondary)
                                    Text("Tap to view")
                                        .font(.footnote)
                                }
                            }
                        }
                        Button("Move or copy a file into your KV") {
                            importing = true
                        }
                        if let fileOutput { Text(fileOutput) }
                    } header: {
                        Text("Files in your KV")
                    } footer: {
                        Text("Files can come into your KV from any other location. Bringing one in is receipted, like everything else here.")
                    }
                    if let output { Section { Text(output) } }
                }
            } else {
                NoKVOpenView(systemImage: "archivebox")
            }
        }
        .task { await loadFiles() }
        .fileImporter(isPresented: $importing,
                      allowedContentTypes: [.item]) { result in
            importPicked(result)
        }
        .sheet(item: $previewItem) { item in
            QuickLookPreview(url: item.url)
        }
    }

    private func openFile(_ f: ImportedFile) {
        guard let kvId = state.kvId else { return }
        Task {
            do {
                let url = try await KVClient.shared.downloadFile(
                    kvId: kvId, file: f)
                previewItem = PreviewFile(url: url)
            } catch { fileOutput = error.localizedDescription }
        }
    }

    private func loadFiles() async {
        guard let kvId = state.kvId else { return }
        if let r = try? await KVClient.shared.files(kvId: kvId) {
            files = r.files
        }
    }

    private func importPicked(_ result: Result<URL, Error>) {
        guard let kvId = state.kvId,
              case .success(let url) = result else { return }
        Task {
            do {
                let scoped = url.startAccessingSecurityScopedResource()
                defer {
                    if scoped { url.stopAccessingSecurityScopedResource() }
                }
                let data = try Data(contentsOf: url)
                let r = try await KVClient.shared.importFile(
                    kvId: kvId, filename: url.lastPathComponent,
                    data: data)
                state.standing = r.standing
                fileOutput = r.idempotentReplay
                    ? "That file already stands in your KV."
                    : "Brought into your KV and receipted: \(r.imported)"
                await loadFiles()
            } catch { fileOutput = error.localizedDescription }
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

// MARK: - The KV AI Assistant: an app on a card
//
// The Assistant is a specific app, on this card, in every KV. The
// member's choice lives here, in the app itself - not in the store:
// not use it, use the free version, or an upgraded tier. Upgrades,
// downgrades, pricing, and options are the app's own. A choice is
// receipted in the KV; this device keeps only the surface's cache
// of it. Off never touches the record: the vault stands regardless,
// and the resident keeps it whether the member ever opens this app.

struct AssistantView: View {
    @EnvironmentObject var state: AppState
    @State private var option = "Free"
    @State private var choiceOutput: String?

    private let options = ["Off", "Free", "K0", "K1", "K2", "K3", "K4"]
    // A tier's face is its rate and one word. The numbers behind
    // it - token counts, key counts - live in the FAQ, where a
    // person who wants the arithmetic can find it.
    private let tierDetail: [String: String] = [
        "K0": "K0 Basic - $10/mo.",
        "K1": "K1 Standard - $100/mo.",
        "K2": "K2 Pro - $500/mo.",
        "K3": "K3 Developer - $2,500/mo.",
        "K4": "K4 Ecosystem - $10,000/mo.",
    ]

    private var optionKey: String {
        "assistant_option_\(state.kvId ?? "none")"
    }

    private var detail: String {
        switch option {
        case "Off":
            return "The Assistant is off for this KV. Your vault and its record stand regardless - the Assistant is yours to use or not."
        case "Free":
            return "The free version: this KV's own basic assistant. It answers from this KV's record, and from nowhere else; a question the record does not hold is answered at price zero, and says so."
        default:
            return (tierDetail[option] ?? "") + " Tiers govern limits only - spend windows and key counts - never what the Assistant can do. The numbers behind each tier are answered in the FAQ, under Settings & More."
        }
    }

    var body: some View {
        VStack(spacing: 0) {
            VStack(alignment: .leading, spacing: 8) {
                HStack {
                    Text("Your choice")
                        .font(.headline)
                    Spacer()
                    Picker("Assistant", selection: $option) {
                        ForEach(options, id: \.self) { Text($0) }
                    }
                    .pickerStyle(.menu)
                    .labelsHidden()
                }
                Text(detail)
                    .font(.footnote)
                    .foregroundStyle(.secondary)
                Button("Record this choice in my KV") { recordChoice() }
                if let choiceOutput { Text(choiceOutput) }
                Text("Upgrade or downgrade here, in the app, at any time. A change is receipted in your KV; nothing is charged here.")
                    .font(.footnote)
                    .foregroundStyle(.secondary)
            }
            .padding()
            Divider()
            if option != "Off" {
                AssistantChatView(greeting: "Can I help you with your KV?")
            } else {
                Spacer()
            }
        }
        .task(id: state.kvId) {
            option = UserDefaults.standard.string(forKey: optionKey)
                ?? "Free"
        }
    }

    private func recordChoice() {
        guard let kvId = state.kvId else { return }
        let chosen = option
        Task {
            do {
                let r = try await KVClient.shared.record(
                    kvId: kvId,
                    summary: "Assistant option set to \(chosen)",
                    kind: "assistant_option")
                state.standing = r.standing
                UserDefaults.standard.set(chosen, forKey: optionKey)
                choiceOutput = "Receipted in your KV: \(r.recorded)"
            } catch { choiceOutput = error.localizedDescription }
        }
    }

}

// MARK: - The Assistant conversation
//
// The chat layout: the responses live in the window above, which
// scrolls as it grows past the viewable area; the input sits near
// the bottom of the display and grows line by line as needed
// before asking.

struct ChatExchange: Identifiable {
    let id = UUID()
    let question: String
    var answer: String?
}

struct AssistantChatView: View {
    @EnvironmentObject var state: AppState
    let greeting: String
    @State private var exchanges: [ChatExchange] = []
    @State private var input = ""

    var body: some View {
        VStack(spacing: 0) {
            ScrollViewReader { proxy in
                ScrollView {
                    LazyVStack(alignment: .leading, spacing: 12) {
                        Text(greeting)
                            .font(.headline)
                        ForEach(exchanges) { ex in
                            VStack(alignment: .leading, spacing: 8) {
                                Text(ex.question)
                                    .padding(10)
                                    .frame(maxWidth: .infinity,
                                           alignment: .leading)
                                    .background(Color(
                                        uiColor: .secondarySystemBackground))
                                    .clipShape(RoundedRectangle(
                                        cornerRadius: 10))
                                if let a = ex.answer {
                                    Text(a)
                                } else {
                                    Text("Reading your record...")
                                        .foregroundStyle(.secondary)
                                }
                            }
                            .id(ex.id)
                        }
                    }
                    .padding()
                }
                .onChange(of: exchanges.count) { _ in
                    if let last = exchanges.last {
                        withAnimation {
                            proxy.scrollTo(last.id, anchor: .bottom)
                        }
                    }
                }
            }
            Divider()
            HStack(alignment: .bottom, spacing: 8) {
                TextField("Ask about your record", text: $input,
                          axis: .vertical)
                    .lineLimit(1...5)
                    .textFieldStyle(.roundedBorder)
                Button("Ask") { send() }
                    .disabled(input.trimmingCharacters(
                        in: .whitespacesAndNewlines).isEmpty)
            }
            .padding()
        }
    }

    private func send() {
        guard let kvId = state.kvId else { return }
        let q = input.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !q.isEmpty else { return }
        input = ""
        let ex = ChatExchange(question: q)
        exchanges.append(ex)
        let id = ex.id
        Task {
            do {
                let r = try await KVClient.shared.ask(kvId: kvId,
                                                      question: q)
                setAnswer(id: id,
                          "\(r.answer)\n(price: \(r.priceMicrousd) microUSD)")
            } catch {
                setAnswer(id: id, error.localizedDescription)
            }
        }
    }

    private func setAnswer(id: UUID, _ text: String) {
        if let i = exchanges.firstIndex(where: { $0.id == id }) {
            exchanges[i].answer = text
        }
    }
}

// MARK: - The Assistant, opened from where you are
//
// The floating icon's surface: the Assistant's conversation,
// opened as an overlay from inside whatever the member is doing.
// It knows which part of the app it was opened from and opens by
// naming that place - a question asked from Projections is a
// question about projections until the member says otherwise.
// The choice of tier stays on the Assistant's card; this is the
// conversation only.

struct AssistantSheetView: View {
    @Environment(\.dismiss) private var dismiss
    let location: String

    var body: some View {
        NavigationStack {
            AssistantChatView(
                greeting: "Can I help you with \(location)?")
                .navigationTitle("KV AI Assistant")
                .navigationBarTitleDisplayMode(.inline)
                .toolbar {
                    ToolbarItem(placement: .cancellationAction) {
                        Button("Done") { dismiss() }
                    }
                }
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
        .task { await load() }
        .refreshable { await load() }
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
