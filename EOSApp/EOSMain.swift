import SwiftUI

// MARK: - EOS app (the inversion of StegWS)
//
// EOS is the tenant here. The ground floor is the Knowledge
// Chamber's docket: what stands determined, with its basis, and
// what is still open, named as open. The member's vaults are
// cards in this deck. Asking serves a determination or names the
// open matter; nothing here is fluent guesswork.
//
// The face reads the EOS app service (the same surface the web
// mirror serves). Until the service has a public host, the base
// URL below is the staging default and an unreachable service
// shows as unreachable, never as invented content.

enum EOSService {
    // A saved override ("eos_service_base") wins over the
    // staging default, so the face can be pointed at the
    // service's public host when it lands, without a rebuild.
    static let base: URL = {
        if let saved = UserDefaults.standard.string(
            forKey: "eos_service_base"),
           let url = URL(string: saved) {
            return url
        }
        return URL(string: "http://127.0.0.1:8828")!
    }()
}

struct EOSMatter: Decodable {
    struct Determination: Decodable {
        let outcome: String?
        let basisRefs: [String]?
        let determinedBy: String?

        enum CodingKeys: String, CodingKey {
            case outcome
            case basisRefs = "basis_refs"
            case determinedBy = "determined_by"
        }
    }

    struct Position: Decodable {
        let party: String?
        let position: String?
    }

    let matterId: String
    let question: String
    let state: String
    let positions: [Position]?
    let determination: Determination?

    enum CodingKeys: String, CodingKey {
        case matterId = "matter_id"
        case question, state, positions, determination
    }
}

struct EOSDocket: Decodable {
    let matters: [EOSMatter]
    let open: Int
    let determined: Int
}

struct EOSCard: Decodable {
    let kvId: String
    let role: String
    let standing: String
    let entries: Int?

    enum CodingKeys: String, CodingKey {
        case kvId = "kv_id"
        case role, standing, entries
    }
}

struct EOSCards: Decodable {
    let cards: [EOSCard]
}

struct EOSAnswer: Decodable {
    let answer: String
    let standing: String
    let matterId: String?

    enum CodingKeys: String, CodingKey {
        case answer, standing
        case matterId = "matter_id"
    }
}

@MainActor
final class EOSModel: ObservableObject {
    @Published var docket: EOSDocket?
    @Published var cards: [EOSCard] = []
    @Published var unreachable = false
    @Published var question = ""
    @Published var lastAnswer: EOSAnswer?
    @Published var asking = false

    func load() async {
        do {
            let (docketData, _) = try await URLSession.shared.data(
                from: EOSService.base.appendingPathComponent("docket.json"))
            let (cardsData, _) = try await URLSession.shared.data(
                from: EOSService.base.appendingPathComponent("cards.json"))
            docket = try JSONDecoder().decode(EOSDocket.self, from: docketData)
            cards = (try? JSONDecoder().decode(EOSCards.self, from: cardsData))?.cards ?? []
            unreachable = false
        } catch {
            unreachable = true
        }
    }

    func ask() async {
        let q = question.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !q.isEmpty else { return }
        asking = true
        defer { asking = false }
        do {
            var req = URLRequest(url: EOSService.base.appendingPathComponent("ask"))
            req.httpMethod = "POST"
            req.setValue("application/json", forHTTPHeaderField: "Content-Type")
            req.httpBody = try JSONSerialization.data(
                withJSONObject: ["asker": "eos-app", "question": q])
            let (data, _) = try await URLSession.shared.data(for: req)
            lastAnswer = try JSONDecoder().decode(EOSAnswer.self, from: data)
            question = ""
            await load()
        } catch {
            unreachable = true
        }
    }
}

struct EOSRootView: View {
    @StateObject private var model = EOSModel()

    var body: some View {
        NavigationStack {
            List {
                if model.unreachable {
                    Section {
                        Text("The EOS service is unreachable. Nothing is shown in its place.")
                            .foregroundStyle(.secondary)
                    }
                }
                if let docket = model.docket {
                    Section("Determined (\(docket.determined))") {
                        ForEach(docket.matters.filter { $0.state == "DETERMINED" },
                                id: \.matterId) { matter in
                            VStack(alignment: .leading, spacing: 4) {
                                Text(matter.question).font(.headline)
                                Text(matter.determination?.outcome ?? "")
                                    .foregroundStyle(.secondary)
                            }
                        }
                    }
                    Section("Open matters (\(docket.open))") {
                        ForEach(docket.matters.filter { $0.state == "OPEN" },
                                id: \.matterId) { matter in
                            VStack(alignment: .leading, spacing: 4) {
                                Text(matter.question).font(.headline)
                                Text("\(matter.positions?.count ?? 0) positions")
                                    .font(.footnote)
                                    .foregroundStyle(.secondary)
                            }
                        }
                    }
                }
                if !model.cards.isEmpty {
                    Section("Vaults in this deck") {
                        ForEach(model.cards, id: \.kvId) { card in
                            HStack {
                                Text(card.kvId)
                                Spacer()
                                Text(card.standing)
                                    .font(.footnote)
                                    .foregroundStyle(.secondary)
                            }
                        }
                    }
                }
                Section("Ask") {
                    TextField("Ask, and the answer carries its standing",
                              text: $model.question)
                        .textInputAutocapitalization(.never)
                        .autocorrectionDisabled()
                    Button(model.asking ? "Asking..." : "Ask") {
                        Task { await model.ask() }
                    }
                    .disabled(model.asking || model.question
                        .trimmingCharacters(in: .whitespaces).isEmpty)
                    if let answer = model.lastAnswer {
                        VStack(alignment: .leading, spacing: 4) {
                            Text(answer.standing).font(.headline)
                            Text(answer.answer)
                            if let matter = answer.matterId {
                                Text("Matter: \(matter)")
                                    .font(.footnote)
                                    .foregroundStyle(.secondary)
                            }
                        }
                    }
                }
            }
            .navigationTitle("EOS")
            .task { await model.load() }
            .refreshable { await model.load() }
        }
    }
}

@main
struct EOSApp: App {
    @StateObject private var state = AppState(multiKV: true)

    var body: some Scene {
        WindowGroup {
            EOSRootView()
                .environmentObject(state)
                .preferredColorScheme(.dark)
        }
    }
}
