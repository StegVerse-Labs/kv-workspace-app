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

    /// This device instance's identity in the KV's record. It
    /// lives in the app's own storage, which is exactly what a
    /// device backup carries: restored to the same or a new device,
    /// the identity continues, and the install it signals matches
    /// the backup's open expectation. A fresh setup with no backup
    /// behind it is a new device, and the record grades it as one.
    static var deviceId: String {
        if let d = UserDefaults.standard.string(forKey: "kv_device_id") {
            return d
        }
        let d = UUID().uuidString
        UserDefaults.standard.set(d, forKey: "kv_device_id")
        return d
    }

    func recognize(handle: String) async throws -> RecognizeResponse {
        try await request("api/recognize", method: "POST",
                          body: ["handle": handle])
    }

    func enter(handle: String, kvClass: String,
               locationId: String? = nil) async throws -> EnterResponse {
        var body: [String: Any] = ["handle": handle,
                                   "kv_class": kvClass,
                                   "device_id": KVClient.deviceId]
        if let locationId { body["location_id"] = locationId }
        return try await request("api/enter", method: "POST",
                                 body: body)
    }

    /// The location catalogue: providers with a built connection,
    /// and which of their locations stand connected right now.
    func locations() async throws -> LocationsResponse {
        try await request("api/locations")
    }

    /// Register a custom location - a developer option. The
    /// service qualifies the root at the act: absolute, standing
    /// or creatable, writable; a failure returns its predicate.
    func customLocation(label: String,
                        root: String) async throws -> CustomLocationResponse {
        try await request("api/locations/custom", method: "POST",
                          body: ["label": label, "root": root,
                                 "developer": true])
    }

    /// The Assistant's rundown for this KV: its own receipted
    /// acts read back - finished work, reports, and blockers -
    /// with how many stand newer than the seq last looked at.
    func rundown(kvId: String,
                 sinceSeq: Int = 0) async throws -> RundownResponse {
        try await request(
            "api/assistant/rundown?kv_id=\(kvId)&since_seq=\(sinceSeq)")
    }

    /// The install signal: this device instance opening a KV is
    /// receipted in the KV, read against the node's standing - a
    /// backup's open expectation, a continuation, or an unmatched
    /// install, recorded either way.
    func signalInstall(kvId: String,
                       deviceAnchor: String?) async throws -> SignalResponse {
        var body: [String: Any] = ["kv_id": kvId, "signal": "install",
                                   "device_id": KVClient.deviceId]
        if let deviceAnchor { body["device_anchor"] = deviceAnchor }
        return try await request("api/device/signal", method: "POST",
                                 body: body)
    }

    func files(kvId: String) async throws -> FilesResponse {
        try await request("api/files?kv_id=\(kvId)")
    }

    func importFile(kvId: String, filename: String,
                    data: Data,
                    source: String = "device files") async throws -> ImportResponse {
        try await request("api/files/import", method: "POST",
                          body: ["kv_id": kvId, "filename": filename,
                                 "content_b64": data.base64EncodedString(),
                                 "source": source, "mode": "copy"])
    }

    /// Rebuild a file in its appropriate form - the same content
    /// under its true extension or plainly re-encoded - as a new
    /// receipted file. The original stands untouched.
    func rebuildFile(kvId: String, actId: String) async throws -> ImportResponse {
        try await request("api/files/rebuild", method: "POST",
                          body: ["kv_id": kvId, "act_id": actId])
    }

    /// Fetch a file's bytes back from the KV so it can be viewed
    /// on this device. The bytes land in the app's temporary
    /// directory for the viewer; the KV's copy is the standing one.
    func downloadFile(kvId: String, file: ImportedFile) async throws -> URL {
        let path = "api/files/download?kv_id=\(kvId)&act_id=\(file.actId)"
        var req = URLRequest(url: baseURL.appendingPathComponent(path))
        req.httpMethod = "GET"
        let (data, resp) = try await URLSession.shared.data(for: req)
        if let http = resp as? HTTPURLResponse, http.statusCode != 200 {
            if let err = try? decoder.decode(APIError.self, from: data) {
                throw ClientError.server(err.error)
            }
            throw ClientError.server("download failed (\(http.statusCode))")
        }
        let name = file.filename ?? "file"
        let url = FileManager.default.temporaryDirectory
            .appendingPathComponent(name)
        try data.write(to: url, options: .atomic)
        return url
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

    // MARK: - Social projections

    func posts(kvId: String) async throws -> PostsResponse {
        try await request("api/posts?kv_id=\(kvId)")
    }

    /// The feed as this viewer may see it. Org and company KVs
    /// never see personal posts on a feed; a personal viewer sees
    /// org and company posts only when they opt in from inside
    /// their own KV.
    func postsAll(viewerKvId: String? = nil,
                  includeOrgCompany: Bool = false) async throws -> PostsResponse {
        guard let viewerKvId else {
            return try await request("api/posts/all")
        }
        var path = "api/posts/all?viewer=\(viewerKvId)"
        if includeOrgCompany { path += "&include_org_company=1" }
        return try await request(path)
    }

    func notifications(kvId: String) async throws -> NotificationsResponse {
        try await request("api/notifications?kv_id=\(kvId)")
    }

    /// Every KV this KV is affiliated with, and its role there,
    /// derived from the record at query time.
    func affiliations(kvId: String) async throws -> AffiliationsResponse {
        try await request("api/affiliations?kv_id=\(kvId)")
    }

    /// Knocks standing at this KV's door: org and company
    /// interaction attempts with no affiliation, awaiting the
    /// owner's admission.
    func knocks(kvId: String) async throws -> KnocksResponse {
        try await request("api/knocks?kv_id=\(kvId)")
    }

    /// Admit an organization to this KV's projections. The
    /// admission is receipted in this KV's own record.
    func admit(kvId: String, orgKvId: String) async throws -> AdmitResponse {
        try await request("api/posts/admit", method: "POST",
                          body: ["kv_id": kvId, "org_kv_id": orgKvId])
    }

    /// Publish one of the KV's files as a public post. Every public
    /// post is posted with an expiry; a copy price of zero makes
    /// copies free under the same agreement.
    func publishPost(kvId: String, fileActId: String,
                     expiresHours: Double,
                     copyPriceMicrousd: Int) async throws -> PublishPostResponse {
        try await request("api/posts/publish", method: "POST",
                          body: ["kv_id": kvId,
                                 "file_act_id": fileActId,
                                 "expires_hours": expiresHours,
                                 "copy_price_microusd": copyPriceMicrousd])
    }

    /// One viewer's act on a post, recorded in the viewer's own KV.
    func interact(kvId: String, ownerKvId: String, ruleHash: String,
                  postActId: String, kind: String,
                  note: String? = nil) async throws -> InteractResponse {
        var body: [String: Any] = ["kv_id": kvId,
                                   "owner_kv_id": ownerKvId,
                                   "rule_hash": ruleHash,
                                   "post_act_id": postActId,
                                   "kind": kind]
        if let note { body["note"] = note }
        return try await request("api/posts/interact", method: "POST",
                                 body: body)
    }

    /// Copy a post's file under agreement: the copy carries the
    /// post's expiry, and the owner is compensated at the post's
    /// copy price.
    func copyPost(kvId: String, ownerKvId: String,
                  ruleHash: String) async throws -> CopyPostResponse {
        try await request("api/posts/copy", method: "POST",
                          body: ["kv_id": kvId,
                                 "owner_kv_id": ownerKvId,
                                 "rule_hash": ruleHash])
    }
}
