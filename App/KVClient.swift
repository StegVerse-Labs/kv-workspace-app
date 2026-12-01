import Foundation

/// The KV Workspace service client. Every call is a live read or a
/// receipted act against the member's record; the app caches nothing.
final class KVClient {
    static let shared = KVClient()
    var baseURL = URL(string: "https://mykv.stegverse.org")!

    private let decoder: JSONDecoder = {
        let d = JSONDecoder()
        d.keyDecodingStrategy = .convertFromSnakeCase
        return d
    }()

    enum ClientError: LocalizedError {
        case server(String)
        var errorDescription: String? {
            switch self { case .server(let m): return m }
        }
    }

    private func request<T: Decodable>(_ path: String,
                                       method: String = "GET",
                                       body: [String: Any]? = nil) async throws -> T {
        var req = URLRequest(url: baseURL.appendingPathComponent(path))
        req.httpMethod = method
        if let body {
            req.setValue("application/json", forHTTPHeaderField: "Content-Type")
            req.httpBody = try JSONSerialization.data(withJSONObject: body)
        }
        let (data, _) = try await URLSession.shared.data(for: req)
        if let err = try? decoder.decode(APIError.self, from: data),
           (try? decoder.decode(T.self, from: data)) == nil {
            throw ClientError.server(err.error)
        }
        return try decoder.decode(T.self, from: data)
    }

    /// The WorkSpace app's App Store URL. Set when its App Store
    /// Connect record exists; nil until then (the entry flow checks
    /// installation first and only routes here when this is set).
    static let workspaceStoreURL: URL? = nil

    func recognize(handle: String) async throws -> RecognizeResponse {
        try await request("api/recognize", method: "POST",
                          body: ["handle": handle])
    }

    func enter(handle: String, kvClass: String) async throws -> EnterResponse {
        try await request("api/enter", method: "POST",
                          body: ["handle": handle, "kv_class": kvClass])
    }

    func kvs() async throws -> KVsResponse {
        try await request("api/kvs")
    }

    func record(kvId: String, summary: String, kind: String) async throws -> RecordResponse {
        try await request("api/record", method: "POST",
                          body: ["kv_id": kvId, "summary": summary, "kind": kind])
    }

    func ask(kvId: String, question: String) async throws -> AskResponse {
        try await request("api/ask", method: "POST",
                          body: ["kv_id": kvId, "question": question])
    }

    func projections(kvId: String) async throws -> ProjectionsResponse {
        try await request("api/projections?kv_id=\(kvId)")
    }

    func issueProjection(kvId: String, name: String, scope: String,
                         actKinds: String) async throws -> IssueProjectionResponse {
        try await request("api/project", method: "POST",
                          body: ["kv_id": kvId, "name": name, "scope": scope,
                                 "act_kinds": actKinds])
    }

    func workspace() async throws -> WorkspaceViewModel {
        try await request("api/workspace")
    }

    func askAcross(kvIds: [String], question: String,
                   tier: String) async throws -> AskAcrossResponse {
        try await request("api/ask_across", method: "POST",
                          body: ["kv_ids": kvIds, "question": question,
                                 "tier": tier])
    }

    func express() async throws -> ExpressResponse {
        try await request("api/workspace/express", method: "POST", body: [:])
    }
}
