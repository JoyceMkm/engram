import Foundation

public struct EdgeTriageResult: Codable, Sendable, Equatable {
    public var cleanText: String
    public var tags: [String]
    public var worthExtracting: Bool

    public init(cleanText: String, tags: [String], worthExtracting: Bool) {
        self.cleanText = cleanText
        self.tags = tags
        self.worthExtracting = worthExtracting
    }
}

public struct TraceCreatePayload: Codable, Sendable {
    public var rawText: String
    public var cleanText: String
    public var source: String
    public var edgeTags: [String]
    public var worthExtracting: Bool
    public var capturedAt: String

    enum CodingKeys: String, CodingKey {
        case rawText = "raw_text"
        case cleanText = "clean_text"
        case source
        case edgeTags = "edge_tags"
        case worthExtracting = "worth_extracting"
        case capturedAt = "captured_at"
    }

    public init(
        rawText: String,
        cleanText: String,
        source: String,
        edgeTags: [String],
        worthExtracting: Bool,
        capturedAt: Date = .now
    ) {
        self.rawText = rawText
        self.cleanText = cleanText
        self.source = source
        self.edgeTags = edgeTags
        self.worthExtracting = worthExtracting
        self.capturedAt = ISO8601DateFormatter().string(from: capturedAt)
    }
}

public struct EngramItem: Codable, Identifiable, Sendable, Equatable {
    public let id: String
    public let kind: String
    public let topic: String
    public let statement: String
    public let status: String
    public let supersededBy: String?
    public let evolvedFrom: String?
    public let sourceTraceIds: [String]
    public let validFrom: String

    enum CodingKeys: String, CodingKey {
        case id, kind, topic, statement, status
        case supersededBy = "superseded_by"
        case evolvedFrom = "evolved_from"
        case sourceTraceIds = "source_trace_ids"
        case validFrom = "valid_from"
    }
}

public struct TraceItem: Codable, Identifiable, Sendable, Equatable {
    public let id: String
    public let rawText: String
    public let cleanText: String
    public let edgeTags: [String]
    public let capturedAt: String

    enum CodingKeys: String, CodingKey {
        case id
        case rawText = "raw_text"
        case cleanText = "clean_text"
        case edgeTags = "edge_tags"
        case capturedAt = "captured_at"
    }
}

public struct MemorySnapshot: Codable, Sendable, Equatable {
    public let recalledEngrams: [EngramItem]
    public let inspectedTraces: [TraceItem]
    public let temporalIntentDetected: Bool

    enum CodingKeys: String, CodingKey {
        case recalledEngrams = "recalled_engrams"
        case inspectedTraces = "inspected_traces"
        case temporalIntentDetected = "temporal_intent_detected"
    }

    public init(
        recalledEngrams: [EngramItem] = [],
        inspectedTraces: [TraceItem] = [],
        temporalIntentDetected: Bool = false
    ) {
        self.recalledEngrams = recalledEngrams
        self.inspectedTraces = inspectedTraces
        self.temporalIntentDetected = temporalIntentDetected
    }
}

public struct ChatResponsePayload: Codable, Sendable {
    public let reply: String
    public let memorySnapshot: MemorySnapshot
    public let llmUsed: Bool

    enum CodingKeys: String, CodingKey {
        case reply
        case memorySnapshot = "memory_snapshot"
        case llmUsed = "llm_used"
    }
}
