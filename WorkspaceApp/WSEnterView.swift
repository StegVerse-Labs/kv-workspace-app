import SwiftUI

// MARK: - Enter (WorkSpace app)
//
// Entry is a name, and nothing else - the same law as the single-KV
// app. The name is a lookup, never a credential: it elicits the
// check that each KV's storage location is connected. Connected is
// the verification; a KV whose storage is not connected cannot
// open, and the answer says so. This app opens any KV the name
// stands over: a single standing KV opens directly, several are
// offered for choice, and the header switches across them from
// then on.

struct WSEnterView: View {
    @EnvironmentObject var state: AppState
    @State private var handle = ""
    @State private var searched = false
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
                    Text("Your name only. This app opens any of your KVs.")
                }
                Button(busy ? "Checking..." : "Enter") { lookup() }
                    .disabled(busy || handle.trimmingCharacters(in: .whitespaces).isEmpty)
                if searched {
                    if state.available.isEmpty {
                        InstallLocationPicker(selection: $installLocation)
                        Section {
                            Text("No KV stands under that name yet.")
                            Button("Download your first KV") { download() }
                        }
                    } else {
                        Section("Your KVs") {
                            ForEach(state.available, id: \.kvId) { kv in
                                Button { open(kv) } label: {
                                    HStack {
                                        VStack(alignment: .leading, spacing: 2) {
                                            Text(kv.kvId)
                                            Text(kv.kvClass)
                                                .font(.footnote)
                                                .foregroundStyle(.secondary)
                                        }
                                        Spacer()
                                        Text(kv.storageConnected ? "connected" : "connect storage")
                                            .font(.footnote)
                                            .foregroundStyle(kv.storageConnected ? .green : .orange)
                                    }
                                }
                                .disabled(!kv.storageConnected)
                            }
                        }
                        if state.available.contains(where: { !$0.storageConnected }) {
                            Text("A KV whose storage location is not connected cannot open. Please connect your KV storage location.")
                                .font(.footnote)
                                .foregroundStyle(.secondary)
                        }
                    }
                }
                if let message { Text(message) }
            }
            .navigationTitle("StegWS")
        }
        .task {
            if handle.isEmpty,
               let saved = UserDefaults.standard.string(forKey: "last_handle"),
               !saved.isEmpty {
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
                state.noteRecognized(r.kvs)
                searched = true
                let openable = r.kvs.filter { $0.storageConnected }
                if openable.count == 1, r.kvs.count == 1 {
                    open(openable[0])
                }
            } catch { message = error.localizedDescription }
        }
    }

    private func open(_ kv: RecognizedKV) {
        state.kvId = kv.kvId
        state.standing = kv.standing
        state.handle = handle
        UserDefaults.standard.set(handle, forKey: "last_handle")
        message = "Your KV stands."
        // The same install signal as the single-KV app: opening a
        // KV on this device is receipted in that KV's record.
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
                UserDefaults.standard.set(handle, forKey: "last_handle")
                if let a = r.standing.terminalAnchor {
                    UserDefaults.standard.set(
                        a, forKey: "anchor_\(r.kvId)")
                }
                message = "Your KV stands."
            } catch { message = error.localizedDescription }
        }
    }
}
