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
// mirror serves) at its public host. Until that host stands in
// DNS, the service shows as unreachable, never as invented
// content.

enum EOSService {
    // A saved override ("eos_service_base") wins over the
    // public default, for staging against a local service.
    static let base: URL = {
        if let saved = UserDefaults.standard.string(
            forKey: "eos_service_base"),
           let url = URL(string: saved) {
            return url
        }
        return URL(string: "https://eos.stegverse.org")!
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

// The flow crossing as the service folds it from its record at
// read time. The app keeps only the crossing id.
struct EOSCrossing: Decodable {
    struct Part: Decodable {
        let partId: String
        let carrier: String
        let state: String

        enum CodingKeys: String, CodingKey {
            case partId = "part_id"
            case carrier, state
        }
    }

    struct Window: Decodable {
        let addressed: Int
        let closed: Int
        let integrityPercent: Int
        let threshold: Int?
        let thresholdReached: Bool
        let outstanding: [String]
        let complete: Bool

        enum CodingKeys: String, CodingKey {
            case addressed, closed, threshold, outstanding, complete
            case integrityPercent = "integrity_percent"
            case thresholdReached = "threshold_reached"
        }
    }

    struct Rendering: Decodable {
        struct Segment: Decodable {
            struct Cite: Decodable {
                let seq: Int
                let hash: String
            }

            let partId: String
            let text: String
            let cite: Cite

            enum CodingKeys: String, CodingKey {
                case partId = "part_id"
                case text, cite
            }
        }

        let integrityPercent: Int
        let segments: [Segment]
        let absent: [String]

        enum CodingKeys: String, CodingKey {
            case segments, absent
            case integrityPercent = "integrity_percent"
        }
    }

    struct Receipt: Decodable {
        let seq: Int
        let kind: String
        let hash: String
    }

    let crossingId: String
    let prompt: String
    let parts: [Part]
    let window: Window
    let response: Rendering?
    let answerNow: Rendering?
    let receipts: [Receipt]

    enum CodingKeys: String, CodingKey {
        case prompt, parts, window, response, receipts
        case crossingId = "crossing_id"
        case answerNow = "answer_now"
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
    @Published var flow = false
    @Published var crossing: EOSCrossing?
    @Published var crossingRefusal: String?

    private let crossingKey = "eos_crossing_id"

    func load() async {
        await readCrossing()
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
        if flow {
            if await crossingAct("crossing",
                                 ["asker": "eos-app", "prompt": q]) {
                question = ""
            }
            return
        }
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

    // Read at the reader's act (open or pull to refresh), never polled.
    func readCrossing() async {
        guard let id = UserDefaults.standard.string(forKey: crossingKey),
              var url = URLComponents(
                url: EOSService.base.appendingPathComponent("crossing.json"),
                resolvingAgainstBaseURL: false) else { return }
        url.queryItems = [URLQueryItem(name: "id", value: id)]
        guard let target = url.url else { return }
        do {
            let (data, _) = try await URLSession.shared.data(from: target)
            _ = show(data)
        } catch {
            crossing = nil
            unreachable = true
        }
    }

    // A reply is either the folded crossing or a refusal naming its
    // failed predicate.
    private func show(_ data: Data) -> Bool {
        crossing = try? JSONDecoder().decode(EOSCrossing.self, from: data)
        let reply = (try? JSONSerialization.jsonObject(with: data))
            as? [String: Any]
        crossingRefusal = crossing != nil ? nil
            : reply?["failed_predicate"] as? String
                ?? "the crossing reply could not be read"
        return crossing != nil
    }

    func answerNow() async {
        guard let id = crossing?.crossingId else { return }
        _ = await crossingAct("crossing/answer-now", ["crossing_id": id])
    }

    private func crossingAct(_ path: String,
                             _ body: [String: String]) async -> Bool {
        do {
            var req = URLRequest(url: EOSService.base.appendingPathComponent(path))
            req.httpMethod = "POST"
            req.setValue("application/json", forHTTPHeaderField: "Content-Type")
            req.httpBody = try JSONSerialization.data(withJSONObject: body)
            let (data, _) = try await URLSession.shared.data(for: req)
            guard show(data), let id = crossing?.crossingId else {
                return false
            }
            UserDefaults.standard.set(id, forKey: crossingKey)
            return true
        } catch {
            unreachable = true
            return false
        }
    }
}

struct EOSCrossingSection: View {
    @ObservedObject var model: EOSModel
    let crossing: EOSCrossing

    var body: some View {
        let window = crossing.window
        Section("Flow crossing") {
            Text("Prompt: \(crossing.prompt)")
                .font(.footnote)
                .foregroundStyle(.secondary)
            Text("\(window.complete ? "Complete" : "Incomplete") · integrity \(window.integrityPercent)% · \(window.closed) of \(window.addressed) closed")
                .font(.headline)
            if let threshold = window.threshold, window.addressed > 0 {
                ProgressView(value: Double(window.closed),
                             total: Double(window.addressed))
                    .overlay {
                        GeometryReader { geometry in
                            Rectangle()
                                .frame(width: 2, height: 14)
                                .position(
                                    x: geometry.size.width * CGFloat(threshold)
                                        / CGFloat(window.addressed) - 1,
                                    y: geometry.size.height / 2)
                        }
                    }
                Text("Threshold \(threshold) of \(window.addressed): \(window.thresholdReached ? "reached" : "not reached")")
                    .font(.footnote)
            }
            ForEach(crossing.parts, id: \.partId) { part in
                Text("\(part.partId) · \(part.carrier) · \(part.state)")
                    .font(.footnote)
            }
            if !window.complete {
                Text("Outstanding: \(window.outstanding.joined(separator: ", "))")
                    .font(.footnote)
            }
            if let out = crossing.response ?? crossing.answerNow {
                Text(crossing.response != nil
                     ? "Response"
                     : "Answer Now (incomplete, \(out.integrityPercent)%)")
                    .font(.headline)
                ForEach(out.segments, id: \.partId) { segment in
                    VStack(alignment: .leading, spacing: 4) {
                        Text(segment.text)
                        DisclosureGroup("\(segment.partId) · receipt \(segment.cite.seq)") {
                            Text(segment.cite.hash)
                                .textSelection(.enabled)
                        }
                        .font(.footnote)
                    }
                }
                if !out.absent.isEmpty {
                    Text("Absent segments: \(out.absent.joined(separator: ", "))")
                        .font(.footnote)
                }
            }
            DisclosureGroup("Crossing record \(crossing.crossingId)") {
                ForEach(crossing.receipts, id: \.seq) { receipt in
                    Text("\(receipt.seq) · \(receipt.kind) · \(receipt.hash)")
                        .textSelection(.enabled)
                }
            }
            .font(.footnote)
            if !window.complete {
                Button("Refresh") { Task { await model.readCrossing() } }
                Button("Answer Now") { Task { await model.answerNow() } }
            }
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
                if let refusal = model.crossingRefusal {
                    Section("Flow crossing") {
                        Text(refusal)
                            .foregroundStyle(.secondary)
                    }
                }
                if let crossing = model.crossing {
                    EOSCrossingSection(model: model, crossing: crossing)
                }
                Section("Ask") {
                    Toggle("Flow crossing", isOn: $model.flow)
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
