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
    @State private var installLocation = "ecosystem"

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
                    InstallLocationPicker(selection: $installLocation)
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
                    InstallLocationPicker(selection: $installLocation)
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
        state.noteRecognized([kv])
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
                let r = try await KVClient.shared.enter(handle: handle, kvClass: "MyKV", locationId: installLocation)
                state.kvId = r.kvId
                state.standing = r.standing
                state.handle = handle
                state.noteHolder(r.kvId)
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

// MARK: - Install location
//
// Where a KV lives is chosen at install: a dropdown of the
// providers StegVerse has built a connection for. A connected
// location can be picked; an unconnected provider names its own
// sign-in as the way in - its credentials are its own, and the
// install waits for the connection like every location. Custom
// locations are a developer option, qualified by the service at
// the act. The KV installs at the root of the chosen location.

struct InstallLocationPicker: View {
    @Binding var selection: String
    @State private var locations: [LocationItem] = []
    @State private var providers: [ProviderItem] = []
    @State private var showCustom = false
    @State private var customLabel = ""
    @State private var customRoot = ""
    @State private var note: String?

    var body: some View {
        Section {
            Picker("Storage location", selection: $selection) {
                ForEach(locations.filter(\.connected),
                        id: \.locationId) { loc in
                    Text("\(loc.label) (\(providerName(loc.providerId)))")
                        .tag(loc.locationId)
                }
            }
            ForEach(providers.filter { !$0.connected },
                    id: \.providerId) { p in
                Text("\(p.label) is not connected. Sign in to \(p.label) to use it as a location.")
                    .font(.footnote)
                    .foregroundStyle(.secondary)
            }
            Button(showCustom ? "Hide developer options"
                              : "Developer: custom location") {
                showCustom.toggle()
            }
            if showCustom {
                TextField("Location name", text: $customLabel)
                    .textInputAutocapitalization(.never)
                    .autocorrectionDisabled()
                TextField("Full path on the host", text: $customRoot)
                    .textInputAutocapitalization(.never)
                    .autocorrectionDisabled()
                Button("Register custom location") { registerCustom() }
                    .disabled(customLabel.isEmpty || customRoot.isEmpty)
            }
            if let note {
                Text(note).font(.footnote)
            }
        } header: {
            Text("Where your KV lives")
        } footer: {
            Text("Your KV is installed at the root of the location you choose, and guarded by that location's own credentials.")
        }
        .task { await load() }
    }

    private func providerName(_ id: String) -> String {
        providers.first { $0.providerId == id }?.label ?? id
    }

    private func load() async {
        if let r = try? await KVClient.shared.locations() {
            locations = r.locations
            providers = r.providers
            if !locations.contains(where: {
                $0.locationId == selection && $0.connected }) {
                selection = locations.first(where: \.connected)?
                    .locationId ?? "ecosystem"
            }
        }
    }

    private func registerCustom() {
        Task {
            do {
                let r = try await KVClient.shared.customLocation(
                    label: customLabel, root: customRoot)
                if r.registered, let loc = r.location {
                    note = "Registered. Your KV can install there."
                    selection = loc.locationId
                    await load()
                    selection = loc.locationId
                } else {
                    note = r.message ?? "That location does not qualify."
                }
            } catch { note = error.localizedDescription }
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

// MARK: - The My KV container
//
// My KV is a container, the way a phone's home screen is: it
// maintains the member's own apps - My Info, Contacts, Photos,
// Music, Videos, Documents, Files, Transfer, MyVA - each an app
// to open, each doing what is fundamental to its kind. The file
// apps gather the KV's files by what their content actually is,
// read from the content itself at the door, never from a name.
// These apps can be pinned to Favs; the container itself cannot.

enum ContainerApp: String, CaseIterable, Identifiable {
    case info, contacts, photos, music, videos, documents, files,
         transfer, myva

    var id: String { rawValue }

    var title: String {
        switch self {
        case .info: return "My Info"
        case .contacts: return "Contacts"
        case .photos: return "Photos"
        case .music: return "Music"
        case .videos: return "Videos"
        case .documents: return "Documents"
        case .files: return "Files"
        case .transfer: return "Transfer"
        case .myva: return "MyVA"
        }
    }

    var icon: String {
        switch self {
        case .info: return "person.text.rectangle"
        case .contacts: return "person.2"
        case .photos: return "photo"
        case .music: return "music.note"
        case .videos: return "video"
        case .documents: return "doc.text"
        case .files: return "folder"
        case .transfer: return "square.and.arrow.down"
        case .myva: return "sparkles"
        }
    }

    /// The content kind this app gathers; nil for the apps that
    /// are not a gathering of files.
    var contentKind: String? {
        switch self {
        case .contacts: return "contact"
        case .photos: return "photo"
        case .music: return "audio"
        case .videos: return "video"
        case .documents: return "document"
        default: return nil
        }
    }

    var emptyText: String {
        switch self {
        case .contacts:
            return "No contacts in your KV yet. Contact cards you bring in will stand here."
        case .photos:
            return "No photos in your KV yet. Photos you bring in will stand here."
        case .music:
            return "No music in your KV yet. Songs and recordings you bring in will stand here."
        case .videos:
            return "No videos in your KV yet. Videos you bring in will stand here."
        case .documents:
            return "No documents in your KV yet. Documents you bring in will stand here."
        default:
            return "Nothing here yet."
        }
    }
}

struct KVHomeView: View {
    @EnvironmentObject var state: AppState
    @State private var files: [ImportedFile] = []
    @State private var previewItem: PreviewFile?
    @State private var open: ContainerApp?
    @State private var openError: String?

    private let columns = [GridItem(.adaptive(minimum: 96),
                                    spacing: 16)]

    var body: some View {
        Group {
            if let s = state.standing {
                if let app = open {
                    VStack(spacing: 0) {
                        HStack {
                            Button {
                                open = nil
                            } label: {
                                Label("My KV",
                                      systemImage: "chevron.left")
                            }
                            Spacer()
                            Text(app.title).font(.headline)
                            Spacer()
                            Color.clear.frame(width: 70)
                        }
                        .padding(.horizontal)
                        .padding(.vertical, 8)
                        if let openError {
                            Text(openError)
                                .font(.footnote)
                                .foregroundStyle(.secondary)
                                .padding(.horizontal)
                        }
                        Divider()
                        containerScreen(app, standing: s)
                    }
                } else {
                    homeScreen
                }
            } else {
                NoKVOpenView(systemImage: "archivebox")
            }
        }
        .task { await loadFiles() }
        .onAppear { consumePending() }
        .onChange(of: state.pendingMyKVApp) { _ in consumePending() }
        .sheet(item: $previewItem) { item in
            QuickLookPreview(url: item.url)
        }
    }

    private var homeScreen: some View {
        ScrollView {
            LazyVGrid(columns: columns, spacing: 20) {
                ForEach(ContainerApp.allCases) { app in
                    Button {
                        open = app
                    } label: {
                        VStack(spacing: 6) {
                            Image(systemName: app.icon)
                                .font(.system(size: 26))
                                .frame(width: 58, height: 58)
                                .background(
                                    Color.secondary.opacity(0.15))
                                .clipShape(RoundedRectangle(
                                    cornerRadius: 14))
                            Text(app.title)
                                .font(.footnote)
                                .foregroundStyle(.primary)
                        }
                    }
                    .contextMenu {
                        Button {
                            state.toggleMyKVPin(app.rawValue)
                        } label: {
                            Label(state.mykvPins.contains(app.rawValue)
                                  ? "Unpin from Favs" : "Pin to Favs",
                                  systemImage: state.mykvPins
                                      .contains(app.rawValue)
                                      ? "pin.slash" : "pin")
                        }
                    }
                }
            }
            .padding()
        }
    }

    @ViewBuilder
    private func containerScreen(_ app: ContainerApp,
                                 standing: Standing) -> some View {
        switch app {
        case .info:
            MyInfoView(standing: standing)
        case .myva:
            MyVAView()
        case .transfer:
            TransferView(files: files,
                         onChanged: { await loadFiles() })
        case .files:
            KindFilesView(app: app, files: files,
                          onOpen: openFile,
                          onChanged: { await loadFiles() })
        default:
            KindFilesView(
                app: app,
                files: files.filter {
                    $0.contentKind == app.contentKind
                },
                onOpen: openFile,
                onChanged: { await loadFiles() })
        }
    }

    private func consumePending() {
        if let p = state.pendingMyKVApp,
           let app = ContainerApp(rawValue: p) {
            open = app
            state.pendingMyKVApp = nil
        }
    }

    private func loadFiles() async {
        guard let kvId = state.kvId else { return }
        if let r = try? await KVClient.shared.files(kvId: kvId) {
            files = r.files
        }
    }

    private func openFile(_ f: ImportedFile) {
        guard let kvId = state.kvId else { return }
        Task {
            do {
                let url = try await KVClient.shared.downloadFile(
                    kvId: kvId, file: f)
                previewItem = PreviewFile(url: url)
            } catch {
                openError = error.localizedDescription
            }
        }
    }
}

// MARK: - My Info: the KV's standing, this device, recording

struct MyInfoView: View {
    @EnvironmentObject var state: AppState
    let standing: Standing
    @State private var summary = ""
    @State private var kind = ""
    @State private var output: String?

    var body: some View {
        Form {
            Section("Standing") { StandingView(standing: standing) }
            if let c = standing.continuity,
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
                    .disabled(summary.trimmingCharacters(
                        in: .whitespaces).isEmpty)
            }
            if let output { Section { Text(output) } }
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

// MARK: - A gathering of files, by what their content is

struct KindFilesView: View {
    @EnvironmentObject var state: AppState
    let app: ContainerApp
    let files: [ImportedFile]
    let onOpen: (ImportedFile) -> Void
    let onChanged: () async -> Void
    @State private var note: String?

    var body: some View {
        Form {
            if files.isEmpty {
                Text(app == .files
                     ? "No files in your KV yet. Bring one in with Transfer, and it will stand here."
                     : app.emptyText)
                    .foregroundStyle(.secondary)
            }
            ForEach(files) { f in
                VStack(alignment: .leading, spacing: 3) {
                    Button { onOpen(f) } label: {
                        VStack(alignment: .leading, spacing: 3) {
                            Text(f.filename ?? "file")
                                .foregroundStyle(.primary)
                            Text("\(f.evident ?? "A file") - \(f.bytes ?? 0) bytes")
                                .font(.footnote)
                                .foregroundStyle(.secondary)
                            Text("Tap to view")
                                .font(.footnote)
                        }
                    }
                    if let d = f.dissolved {
                        Text("It arrived inside \(d); the content itself is what stands here.")
                            .font(.footnote)
                            .foregroundStyle(.secondary)
                    }
                    if let offer = f.rebuildOffer {
                        Text(offer)
                            .font(.footnote)
                            .foregroundStyle(.secondary)
                        Button("Rebuild it") { rebuild(f) }
                    }
                }
            }
            if let note { Section { Text(note) } }
        }
    }

    private func rebuild(_ f: ImportedFile) {
        guard let kvId = state.kvId else { return }
        Task {
            do {
                let r = try await KVClient.shared.rebuildFile(
                    kvId: kvId, actId: f.actId)
                note = "Rebuilt and receipted: \(r.imported). The original stands untouched."
                await onChanged()
            } catch { note = error.localizedDescription }
        }
    }
}

// MARK: - Transfer: bringing files in is its own app
//
// A file can come from anywhere - chosen from the device, or
// copied somewhere and pasted here. However it arrives, the KV
// reads what it actually is, dissolves any wrapper around it,
// and receipts the content itself.

struct TransferView: View {
    @EnvironmentObject var state: AppState
    let files: [ImportedFile]
    let onChanged: () async -> Void
    @State private var choosing = false
    @State private var output: String?

    var body: some View {
        Form {
            Section {
                Button("Choose a file to bring in") { choosing = true }
                Button("Paste a copied file") { paste() }
                if let output { Text(output) }
            } header: {
                Text("Bring files into your KV")
            } footer: {
                Text("Bringing a file in is receipted, like everything else here.")
            }
            if !files.isEmpty {
                Section("Recently brought in") {
                    ForEach(Array(files.suffix(5).reversed())) { f in
                        VStack(alignment: .leading, spacing: 2) {
                            Text(f.filename ?? "file")
                            Text(f.evident ?? "")
                                .font(.footnote)
                                .foregroundStyle(.secondary)
                        }
                    }
                }
            }
        }
        .fileImporter(isPresented: $choosing,
                      allowedContentTypes: [.item]) { result in
            importPicked(result)
        }
    }

    private func importPicked(_ result: Result<URL, Error>) {
        guard case .success(let url) = result else { return }
        let scoped = url.startAccessingSecurityScopedResource()
        defer {
            if scoped { url.stopAccessingSecurityScopedResource() }
        }
        guard let data = try? Data(contentsOf: url) else { return }
        let name = url.lastPathComponent
        Task {
            await doImport(data: data, name: name,
                           source: "device files")
        }
    }

    private func paste() {
        let board = UIPasteboard.general
        if !board.itemProviders.isEmpty {
            output = "Bringing in what you copied..."
            for provider in board.itemProviders {
                provider.loadFileRepresentation(
                    forTypeIdentifier: UTType.data.identifier
                ) { url, _ in
                    guard let url,
                          let data = try? Data(contentsOf: url)
                    else { return }
                    let name = provider.suggestedName
                        ?? url.lastPathComponent
                    Task {
                        await doImport(data: data, name: name,
                                       source: "paste")
                    }
                }
            }
        } else if let text = board.string, !text.isEmpty {
            Task {
                await doImport(data: Data(text.utf8),
                               name: "Pasted text.txt",
                               source: "paste")
            }
        } else {
            output = "Nothing is copied right now. Copy a file or some text, then paste it here."
        }
    }

    private func doImport(data: Data, name: String,
                          source: String) async {
        guard let kvId = state.kvId else { return }
        do {
            let r = try await KVClient.shared.importFile(
                kvId: kvId, filename: name, data: data,
                source: source)
            state.standing = r.standing
            var line = r.idempotentReplay
                ? "That file already stands in your KV."
                : "Brought in: \(r.evident ?? "a file") - receipted \(r.imported)."
            if let d = r.dissolved {
                line += " It arrived inside \(d); the content itself is what stands."
            }
            if let offer = r.rebuildOffer {
                line += " \(offer) You can rebuild it from its place among your files."
            }
            output = line
            await onChanged()
        } catch { output = error.localizedDescription }
    }
}

// MARK: - MyVA

struct MyVAView: View {
    var body: some View {
        VStack(spacing: 12) {
            Image(systemName: "sparkles").font(.system(size: 40))
            Text("MyVA").font(.title2.weight(.semibold))
            Text("MyVA stands here in your KV.")
                .foregroundStyle(.secondary)
        }
        .padding()
        .frame(maxWidth: .infinity, maxHeight: .infinity)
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
    @State private var rundown: [RundownItem] = []
    @State private var rundownNew = 0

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
            if !rundown.isEmpty {
                rundownBlock
                Divider()
            }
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
            await loadRundown()
        }
    }

    // The rundown leads: the Assistant's own receipted acts,
    // read back from this KV's chain - finished work, reports,
    // and blockers, in the plain words they were receipted
    // with. Opening the Assistant is what reads it; looking
    // marks it seen on this device, and the record itself is
    // untouched by the looking.
    private var rundownBlock: some View {
        VStack(alignment: .leading, spacing: 8) {
            HStack {
                Text("Latest reports").font(.headline)
                Spacer()
                if rundownNew > 0 {
                    Text("\(rundownNew) new")
                        .font(.caption.weight(.semibold))
                        .padding(.horizontal, 8)
                        .padding(.vertical, 3)
                        .background(Color.accentColor.opacity(0.2))
                        .clipShape(Capsule())
                }
            }
            ScrollView {
                VStack(alignment: .leading, spacing: 10) {
                    ForEach(rundown.prefix(12)) { item in
                        VStack(alignment: .leading, spacing: 2) {
                            Text(item.headline)
                                .font(.subheadline)
                                .lineLimit(3)
                            HStack(spacing: 6) {
                                Text(categoryLabel(item.category))
                                    .font(.caption.weight(.medium))
                                    .foregroundStyle(
                                        item.category == "blocked"
                                            ? .orange : .secondary)
                                if let ts = item.ts {
                                    Text(shortTs(ts))
                                        .font(.caption)
                                        .foregroundStyle(.secondary)
                                }
                            }
                        }
                    }
                    if rundown.count > 12 {
                        Text("And \(rundown.count - 12) earlier reports, standing in your record.")
                            .font(.caption)
                            .foregroundStyle(.secondary)
                    }
                }
                .frame(maxWidth: .infinity, alignment: .leading)
            }
            .frame(maxHeight: 190)
        }
        .padding()
    }

    private func categoryLabel(_ category: String) -> String {
        switch category {
        case "blocked": return "Blocked"
        case "report": return "Report"
        default: return "Done"
        }
    }

    private func shortTs(_ iso: String) -> String {
        String(iso.prefix(16)).replacingOccurrences(of: "T",
                                                    with: " ")
    }

    private func loadRundown() async {
        guard let kvId = state.kvId else { return }
        let seenKey = "assistant_seen_\(kvId)"
        let seen = UserDefaults.standard.integer(forKey: seenKey)
        if let r = try? await KVClient.shared.rundown(
            kvId: kvId, sinceSeq: seen) {
            rundown = r.items
            rundownNew = r.newCount
            UserDefaults.standard.set(r.headSeq, forKey: seenKey)
            state.assistantNewCount = 0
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

struct CommunicationsView: View {
    @EnvironmentObject var state: AppState
    @State private var notifs: [NotificationItem] = []

    var body: some View {
        Group {
            if state.hasKV {
                Form {
                    Section("Reach people") {
                        commRow("StegChat", "Texts with other KV users",
                                "text.bubble")
                        commRow("StegTalk",
                                "Voice connections with other KV users",
                                "phone")
                        commRow("StegVid",
                                "Video connections with other KV users",
                                "video")
                    }
                    Section {
                        if notifs.isEmpty {
                            Text("Nothing yet. When other viewers act on your projections, their acts appear here.")
                                .foregroundStyle(.secondary)
                        }
                        ForEach(notifs) { n in
                            VStack(alignment: .leading, spacing: 2) {
                                Text(verbLine(n))
                                Text(detailLine(n))
                                    .font(.footnote)
                                    .foregroundStyle(.secondary)
                            }
                        }
                    } header: {
                        Text("Projection notifications")
                    } footer: {
                        Text("These are exactly the acts of other viewers on your projections, read from the record. There is no separate notification system to sync or clear.")
                    }
                }
            } else {
                NoKVOpenView(systemImage: "bubble.left.and.bubble.right")
            }
        }
        .task { await load() }
    }

    private func commRow(_ name: String, _ desc: String,
                         _ icon: String) -> some View {
        HStack(spacing: 12) {
            Image(systemName: icon).foregroundStyle(.secondary)
            VStack(alignment: .leading, spacing: 2) {
                Text(name)
                Text(desc).font(.footnote)
                    .foregroundStyle(.secondary)
            }
        }
    }

    private func verbLine(_ n: NotificationItem) -> String {
        switch n.kind {
        case "view": return "Viewed your post"
        case "like": return "Liked your post"
        case "comment": return "Commented: \(n.note ?? "")"
        case "share": return "Shared your post"
        case "screenshot":
            return "Took a screenshot of your post, recorded in the chain"
        case "copy": return "Copied your post under agreement"
        default: return n.summary ?? n.kind
        }
    }

    private func detailLine(_ n: NotificationItem) -> String {
        var parts = [n.actorKv]
        if let ts = n.ts {
            parts.append(String(ts.prefix(16))
                .replacingOccurrences(of: "T", with: " "))
        }
        return parts.joined(separator: "  |  ")
    }

    private func load() async {
        guard let kvId = state.kvId else { return }
        if let r = try? await KVClient.shared.notifications(
            kvId: kvId) {
            notifs = r.notifications
        }
    }
}

struct ProjectionsView: View {
    @EnvironmentObject var state: AppState
    @State private var items: [ProjectionItem] = []
    @State private var name = ""
    @State private var scope = "public"
    @State private var actKinds = ""
    @State private var output: String?
    @State private var posts: [PostItem] = []
    @State private var ownFiles: [ImportedFile] = []
    @State private var expiryHours = 168.0
    @State private var copyPrice = 50000
    @State private var drafts: [String: String] = [:]
    @State private var socialOutput: String?
    @State private var showOrgCompany = false
    @State private var knocks: [KnockItem] = []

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
                        Section {
                            Toggle("Include org and company posts",
                                   isOn: $showOrgCompany)
                                .onChange(of: showOrgCompany) { _ in
                                    Task { await load() }
                                }
                            if posts.isEmpty {
                                Text("No public posts yet.")
                                    .foregroundStyle(.secondary)
                            }
                            ForEach(posts) { post in
                                postRow(post)
                            }
                        } header: {
                            Text("Public posts")
                        } footer: {
                            Text("A public post is for viewing. What viewers leave on it - a comment, a photo - stands in their own KV and appears here by reference.")
                        }
                        if !knocks.isEmpty {
                            Section {
                                ForEach(knocks) { k in
                                    HStack {
                                        VStack(alignment: .leading,
                                               spacing: 2) {
                                            Text(k.actorKv)
                                                .font(.subheadline)
                                            Text(knockCaption(k))
                                                .font(.footnote)
                                                .foregroundStyle(.secondary)
                                        }
                                        Spacer()
                                        Button("Admit") { admit(k) }
                                    }
                                }
                            } header: {
                                Text("Knocks at your door")
                            } footer: {
                                Text("An organization with no affiliation to you tried to take part on your post. It is held off the page, recorded in its own KV. Admitting it is receipted in your record.")
                            }
                        }
                        Section {
                            Picker("Posts expire after",
                                   selection: $expiryHours) {
                                Text("24 hours").tag(24.0)
                                Text("7 days").tag(168.0)
                                Text("30 days").tag(720.0)
                            }
                            Picker("A copy costs",
                                   selection: $copyPrice) {
                                Text("Free").tag(0)
                                Text("$0.05").tag(50000)
                            }
                            if ownFiles.isEmpty {
                                Text("No files in this KV yet. Bring one in from My KV first.")
                                    .foregroundStyle(.secondary)
                            }
                            ForEach(ownFiles) { f in
                                HStack {
                                    Text(f.filename ?? f.actId)
                                    Spacer()
                                    Button("Post") { publish(f) }
                                }
                            }
                        } header: {
                            Text("Publish a post")
                        } footer: {
                            Text("Every public post is posted with an expiry. Anything copied from it carries the same expiry and pays you under an agreement, tracked in the record.")
                        }
                        if let socialOutput {
                            Section { Text(socialOutput) }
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
        if let r = try? await KVClient.shared.postsAll(
            viewerKvId: kvId, includeOrgCompany: showOrgCompany) {
            posts = r.posts
        }
        if let r = try? await KVClient.shared.knocks(kvId: kvId) {
            knocks = r.knocks
        }
        if let r = try? await KVClient.shared.files(kvId: kvId) {
            ownFiles = r.files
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

    // MARK: - Public posts

    private func postRow(_ post: PostItem) -> some View {
        VStack(alignment: .leading, spacing: 4) {
            Text(post.filename ?? "Post")
            Text(postCaption(post))
                .font(.footnote)
                .foregroundStyle(.secondary)
            if post.state == "STANDING" {
                HStack(spacing: 8) {
                    Button("Like") { act(post, "like") }
                    Button("Share") { act(post, "share") }
                    if post.ownerKv != state.kvId {
                        Button(copyLabel(post)) { copy(post) }
                    }
                }
                .buttonStyle(.bordered)
                .controlSize(.small)
                HStack {
                    TextField("Add a comment",
                              text: draftBinding(post.ruleHash))
                        .textInputAutocapitalization(.sentences)
                    Button("Post") { comment(post) }
                        .disabled((drafts[post.ruleHash] ?? "")
                            .trimmingCharacters(
                                in: .whitespaces).isEmpty)
                }
            }
        }
    }

    private func postCaption(_ post: PostItem) -> String {
        var parts: [String] = []
        if let owner = post.ownerKv, owner != state.kvId {
            parts.append("by \(owner)")
        }
        parts.append(post.state.lowercased())
        if let exp = post.expiresAt {
            parts.append("expires \(shortTime(exp))")
        }
        if let price = post.copyPriceMicrousd, price > 0 {
            parts.append("copies \(money(price))")
        }
        if let n = post.interactions {
            var counts: [String] = []
            if n.like > 0 { counts.append("\(n.like) likes") }
            if n.comment > 0 { counts.append("\(n.comment) comments") }
            if n.share > 0 { counts.append("\(n.share) shares") }
            if n.screenshot > 0 {
                counts.append("\(n.screenshot) screenshots")
            }
            if n.copy > 0 { counts.append("\(n.copy) copies") }
            if !counts.isEmpty {
                parts.append(counts.joined(separator: " · "))
            }
        }
        return parts.joined(separator: "  |  ")
    }

    private func copyLabel(_ post: PostItem) -> String {
        if let price = post.copyPriceMicrousd, price > 0 {
            return "Copy (\(money(price)))"
        }
        return "Copy"
    }

    private func money(_ microusd: Int) -> String {
        String(format: "$%.2f", Double(microusd) / 1_000_000)
    }

    private func shortTime(_ iso: String) -> String {
        String(iso.prefix(16)).replacingOccurrences(of: "T",
                                                    with: " ")
    }

    private func draftBinding(_ id: String) -> Binding<String> {
        Binding(get: { drafts[id] ?? "" },
                set: { drafts[id] = $0 })
    }

    private func knockCaption(_ k: KnockItem) -> String {
        var s = "Tried to \(k.attemptedKind ?? "interact") on your post"
        if let note = k.note, !note.isEmpty {
            s += ": \(note)"
        }
        if let ts = k.ts {
            s += "  |  \(shortTime(ts))"
        }
        return s
    }

    private func admit(_ k: KnockItem) {
        guard let kvId = state.kvId else { return }
        Task {
            do {
                _ = try await KVClient.shared.admit(
                    kvId: kvId, orgKvId: k.actorKv)
                socialOutput = "Admitted \(k.actorKv). The admission is recorded in your KV; it can take part on your projections now."
                await load()
            } catch { socialOutput = error.localizedDescription }
        }
    }

    private func act(_ post: PostItem, _ kind: String) {
        guard let kvId = state.kvId,
              let owner = post.ownerKv,
              let postAct = post.postActId else { return }
        Task {
            do {
                let r = try await KVClient.shared.interact(
                    kvId: kvId, ownerKvId: owner,
                    ruleHash: post.ruleHash, postActId: postAct,
                    kind: kind)
                if r.knocked == true {
                    socialOutput = "Knocked. This KV has no affiliation with the post's owner, so the attempt stands recorded in its own KV and held for the owner's admission. Nothing was posted."
                } else if r.refused != nil {
                    socialOutput = "That interaction is not available."
                }
                await load()
            } catch { socialOutput = error.localizedDescription }
        }
    }

    private func comment(_ post: PostItem) {
        guard let kvId = state.kvId,
              let owner = post.ownerKv,
              let postAct = post.postActId else { return }
        let note = (drafts[post.ruleHash] ?? "")
            .trimmingCharacters(in: .whitespaces)
        guard !note.isEmpty else { return }
        Task {
            do {
                let r = try await KVClient.shared.interact(
                    kvId: kvId, ownerKvId: owner,
                    ruleHash: post.ruleHash, postActId: postAct,
                    kind: "comment", note: note)
                if r.knocked == true {
                    socialOutput = "Knocked. This KV has no affiliation with the post's owner, so the attempt stands recorded in its own KV and held for the owner's admission. Nothing was posted."
                } else if r.refused != nil {
                    socialOutput = "That interaction is not available."
                }
                drafts[post.ruleHash] = ""
                await load()
            } catch { socialOutput = error.localizedDescription }
        }
    }

    private func copy(_ post: PostItem) {
        guard let kvId = state.kvId,
              let owner = post.ownerKv else { return }
        Task {
            do {
                let r = try await KVClient.shared.copyPost(
                    kvId: kvId, ownerKvId: owner,
                    ruleHash: post.ruleHash)
                if r.copy.copied {
                    socialOutput = "Copied under agreement. The copy carries the post's expiry: \(shortTime(r.copy.expiresAt ?? ""))."
                } else {
                    socialOutput = "Copy refused: \(r.copy.reason ?? "not available")."
                }
                await load()
            } catch { socialOutput = error.localizedDescription }
        }
    }

    private func publish(_ file: ImportedFile) {
        guard let kvId = state.kvId else { return }
        Task {
            do {
                let r = try await KVClient.shared.publishPost(
                    kvId: kvId, fileActId: file.actId,
                    expiresHours: expiryHours,
                    copyPriceMicrousd: copyPrice)
                socialOutput = "Posted: \(file.filename ?? file.actId). Rule \(String(r.ruleHash.prefix(12)))…, state \(r.post?.state ?? "unknown")."
                await load()
            } catch { socialOutput = error.localizedDescription }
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
