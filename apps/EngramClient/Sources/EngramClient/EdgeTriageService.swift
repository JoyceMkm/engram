import Foundation

#if canImport(FoundationModels)
import FoundationModels
#endif

public protocol EdgeTriageProviding: Sendable {
    func triage(rawText: String) async -> EdgeTriageResult
}

/// On-device flash-note pre-processor: cleans spoken fillers, extracts micro-tags,
/// and acts as a Gatekeeper before invoking cloud LLM memory consolidation.
public struct EdgeTriageService: EdgeTriageProviding {
    private static let fillerTokens = ["嗯……", "那个……", "就是说", "呃，", "啊，"]

    public init() {}

    public func triage(rawText: String) async -> EdgeTriageResult {
        #if canImport(FoundationModels)
        if #available(iOS 26.0, macOS 26.0, *) {
            if let appleResult = try? await triageWithAppleIntelligence(rawText: rawText) {
                return appleResult
            }
        }
        #endif
        return heuristicFallback(rawText: rawText)
    }

    private func heuristicFallback(rawText: String) -> EdgeTriageResult {
        var cleaned = rawText.trimmingCharacters(in: .whitespacesAndNewlines)
        for token in Self.fillerTokens {
            cleaned = cleaned.replacingOccurrences(of: token, with: "")
        }
        cleaned = cleaned.trimmingCharacters(in: .whitespacesAndNewlines)
        let worthExtracting = cleaned.count >= 8
        return EdgeTriageResult(
            cleanText: cleaned.isEmpty ? rawText : cleaned,
            tags: [],
            worthExtracting: worthExtracting
        )
    }

    #if canImport(FoundationModels)
    @available(iOS 26.0, macOS 26.0, *)
    @Generable
    struct GeneratedTriage {
        @Guide(description: "去除口语水词、保持原意的顺滑句子")
        var cleanText: String

        @Guide(description: "1 到 3 个简短主题微标签")
        var tags: [String]

        @Guide(description: "是否包含值得沉淀为长期认知的想法、计划、观点或偏好")
        var worthExtracting: Bool
    }

    @available(iOS 26.0, macOS 26.0, *)
    private func triageWithAppleIntelligence(rawText: String) async throws -> EdgeTriageResult {
        let session = LanguageModelSession(
            instructions: "你是端侧闪念预处理器，负责清理语音口头禅、提取最多3个微标签，并判断是否值得进入长期记忆。"
        )
        let response = try await session.respond(
            to: rawText,
            generating: GeneratedTriage.self
        )
        let out = response.content
        return EdgeTriageResult(
            cleanText: out.cleanText,
            tags: Array(out.tags.prefix(3)),
            worthExtracting: out.worthExtracting
        )
    }
    #endif
}
