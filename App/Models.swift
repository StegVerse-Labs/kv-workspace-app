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
    let continuity: Continuity?
    let locationId: String?
    let locationLabel: String?
    let asOf: String?
}

// Device continuity, derived from the KV's chain at query time:
// the node's installs, the receipted backups, the rollbacks, and
// whether an install is expected (a backup no install has matched).

struct DeviceStanding: Codable {
    let deviceId: String
    let installs: Int
    let backups: Int
    let rollbacks: Int
    let openExpectation: String?
    let lastKnownAnchor: String?
    let freshness: String
}

struct Continuity: Codable {
    let devices: [String: DeviceStanding]
    let deviceCount: Int
    let totalBackups: Int
    let totalInstalls: Int
    let totalRollbacks: Int
}

struct InstallVerdict: Codable {
    let matched: Bool
    let matchedBackup: String?
    let continuation: Bool
}

struct SignalResponse: Codable {
    let actId: String
    let matched: Bool?
    let continuation: Bool?
    let device: DeviceStanding?
    let standing: Standing
}

struct ImportedFile: Codable, Identifiable {
    var id: String { actId }
    let actId: String
    let filename: String?
    let sha256: String?
    let bytes: Int?
    let source: String?
    let mode: String?
    let contentKind: String?
    let contentFormat: String?
    let evident: String?
    let dissolved: String?
    let rebuildOffer: String?
    let ts: String?
}

struct FilesResponse: Codable {
    let kvId: String
    let files: [ImportedFile]
}

struct ImportResponse: Codable {
    let imported: String
    let idempotentReplay: Bool
    let sha256: String
    let bytes: Int
    let evident: String?
    let dissolved: String?
    let rebuildOffer: String?
    let standing: Standing
}

struct EnterResponse: Codable {
    let kvId: String
    let kvClass: String
    let reentry: Bool
    let standing: Standing
    let storageConnected: Bool?
    let device: DeviceStanding?
    let install: InstallVerdict?
}

struct RecognizedKV: Codable, Identifiable {
    var id: String { kvId }
    let kvId: String
    let kvClass: String
    let storageConnected: Bool
    let standing: Standing?
    let viewerRole: String?
    let viewerRoleLabel: String?
    let locationId: String?
    let locationLabel: String?
}

/// A storage location a KV can be installed at: the root of a
/// provider's drive, guarded by that location's own credentials.
/// The catalogue lists only providers with a built connection;
/// a provider stands connected when one of its locations is
/// reachable, and an unconnected provider is connected by that
/// provider's own sign-in, never by StegVerse.
struct LocationItem: Codable, Identifiable {
    var id: String { locationId }
    let locationId: String
    let label: String
    let providerId: String
    let connected: Bool
}

struct ProviderItem: Codable, Identifiable {
    var id: String { providerId }
    let providerId: String
    let label: String
    let connected: Bool
    let locations: [LocationItem]
}

struct LocationsResponse: Codable {
    let locations: [LocationItem]
    let providers: [ProviderItem]
}

struct CustomLocationResponse: Codable {
    let registered: Bool
    let failureCode: String?
    let message: String?
    let location: LocationItem?
}

/// One of the Assistant's reports, read back from the KV's own
/// chain: the assistant side of a receipted act, in the plain
/// words it was receipted with. Category is work done, a report
/// (a question answered from the record), or a blocker.
struct RundownItem: Codable, Identifiable {
    var id: String { actId }
    let actId: String
    let seq: Int?
    let ts: String?
    let actKind: String
    let category: String
    let headline: String
}

struct RundownResponse: Codable {
    let kvId: String
    let items: [RundownItem]
    let headSeq: Int
    let newCount: Int
}

/// One KV the holder is affiliated with, and the role they hold
/// there. The role belongs to the relationship, never to the
/// person: the same holder is Owner in one KV, Co-Owner in the
/// family KV, Member in another's org.
struct Affiliation: Codable, Identifiable {
    var id: String { kvId }
    let kvId: String
    let role: String
    let roleLabel: String
    let kvClass: String?
    let storageConnected: Bool?
    let standing: Standing?
}

struct AffiliationsResponse: Codable {
    let kvId: String
    let affiliations: [Affiliation]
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

// Social projections: a public post is a projection with terms -
// the expiry it was posted with, the price a copy under agreement
// pays, and a pixel receipt frame when the file is an image.
// Interactions are acts in the viewer's own KV; notifications are
// those acts read back.

struct PostInteractions: Codable {
    let view: Int
    let like: Int
    let comment: Int
    let share: Int
    let screenshot: Int
    let copy: Int
}

struct PostItem: Codable, Identifiable {
    var id: String { ruleHash }
    let postActId: String?
    let ownerKv: String?
    let filename: String?
    let fileActId: String?
    let ruleHash: String
    let expiresAt: String?
    let copyPriceMicrousd: Int?
    let stands: Bool?
    let expired: Bool?
    let state: String
    let frameHead: String?
    let interactions: PostInteractions?
    let postedTs: String?
}

struct PostsResponse: Codable {
    let kvId: String?
    let posts: [PostItem]
}

struct PublishPostResponse: Codable {
    let published: String
    let ruleHash: String
    let frameHead: String?
    let post: PostItem?
}

struct NotificationItem: Codable, Identifiable {
    var id: String { actId }
    let actorKv: String
    let kind: String
    let actId: String
    let postActId: String?
    let projectionRuleHash: String?
    let note: String?
    let fileActId: String?
    let summary: String?
    let ts: String?
}

struct NotificationsResponse: Codable {
    let kvId: String
    let notifications: [NotificationItem]
}

struct InteractResponse: Codable {
    let recorded: String?
    let refused: String?
    let knocked: Bool?
    let standing: Standing
}

/// An org or company knock standing at this KV's door: an
/// interaction attempt with no affiliation behind it, held off
/// the page until the owner admits the organization.
struct KnockItem: Codable, Identifiable {
    var id: String { actId }
    let actorKv: String
    let actId: String
    let attemptedKind: String?
    let postActId: String?
    let projectionRuleHash: String?
    let note: String?
    let ts: String?
}

struct KnocksResponse: Codable {
    let kvId: String
    let knocks: [KnockItem]
}

struct AdmitResponse: Codable {
    let admitted: String
    let recorded: String
    let standing: Standing
}

struct CopyResult: Codable {
    let copied: Bool
    let reason: String?
    let expiresAt: String?
    let priceMicrousd: Int?
    let agreementActId: String?
    let paymentActId: String?
}

struct CopyPostResponse: Codable {
    let copy: CopyResult
    let standing: Standing
}
