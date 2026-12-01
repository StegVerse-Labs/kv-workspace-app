import Foundation

// Models for the KV Workspace service API (https://mykv.stegverse.org/api).
// The decoder uses convertFromSnakeCase throughout.

struct Standing: Codable, Identifiable {
    var id: String { kvId }
    let kvId: String
    let receipts: Int
    let followupsOpen: Int
    let chainVerdict: String?
    let chainEntries: Int?
    let terminalAnchor: String?
    let asOf: String?
}

struct EnterResponse: Codable {
    let kvId: String
    let kvClass: String
    let reentry: Bool
    let standing: Standing
    let storageConnected: Bool?
}

struct RecognizedKV: Codable, Identifiable {
    var id: String { kvId }
    let kvId: String
    let kvClass: String
    let storageConnected: Bool
    let standing: Standing?
}

struct RecognizeResponse: Codable {
    let handle: String
    let recognized: Bool
    let kvs: [RecognizedKV]
}

struct KVsResponse: Codable {
    let kvs: [Standing]
}

struct RecordResponse: Codable {
    let recorded: String
    let standing: Standing
}

struct AskResponse: Codable {
    let kvId: String?
    let answered: Bool
    let answer: String
    let priceMicrousd: Int
    let eosBorn: Bool
    let sourceAct: String?
    let sourceHash: String?
}

struct ProjectionItem: Codable, Identifiable {
    var id: String { ruleHash }
    let name: String?
    let scope: String
    let ruleHash: String
    let contentHash: String
    let parts: Int
    let state: String
    let stands: Bool?
    let fresh: Bool?
}

struct ProjectionsResponse: Codable {
    let kvId: String
    let projections: [ProjectionItem]
}

struct IssueProjectionResponse: Codable {
    let name: String
    let scope: String
    let ruleHash: String
    let contentHash: String
    let parts: Int
    let state: String
}

struct Necessity: Codable, Identifiable {
    var id: String { requestActId }
    let requestActId: String
    let expressedBy: String
    let kvs: [String]
    let evidenceHash: String
}

struct ReplayView: Codable {
    let interface: String
    let workspace: String
    let kvs: [String: String]
}

struct WorkspaceViewModel: Codable {
    let kvs: [String]
    let eosStanding: Bool
    let necessities: [Necessity]
    let feeTiersMicrousd: [String: Int]
    let replay: ReplayView
}

struct AskAcrossResponse: Codable {
    let answered: Bool
    let eosBorn: Bool
    let expressed: [String]?
    let feeSharesMicrousd: [String: Int]?
    let reason: String?
    let workspace: WorkspaceViewModel?
}

struct ExpressResponse: Codable {
    let expressed: [String]?
    let workspace: WorkspaceViewModel
}

struct APIError: Codable {
    let error: String
}
