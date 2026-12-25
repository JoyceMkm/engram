import Foundation

public actor EngramAPIClient {
    private let baseURL: URL
    private let apiToken: String?
    private let session: URLSession
    private var offlineQueue: [TraceCreatePayload] = []

    public init(
        baseURL: URL = URL(string: "http://127.0.0.1:8765")!,
        apiToken: String? = nil,
        session: URLSession = .shared
    ) {
        self.baseURL = baseURL
        self.apiToken = apiToken
        self.session = session
    }

    public var pendingOfflineCount: Int {
        offlineQueue.count
    }

    /// Offline-first capture: queues locally if server is unreachable and flushes on next connection.
    public func captureTrace(_ payload: TraceCreatePayload) async -> Bool {
        do {
            try await postTrace(payload)
            await flushOfflineQueue()
            return true
        } catch {
            offlineQueue.append(payload)
            return false
        }
    }

    public func flushOfflineQueue() async {
        guard !offlineQueue.isEmpty else { return }
        var remaining: [TraceCreatePayload] = []
        for item in offlineQueue {
            do {
                try await postTrace(item)
            } catch {
                remaining.append(item)
            }
        }
        offlineQueue = remaining
    }

    public func chat(message: String) async throws -> ChatResponsePayload {
        struct Req: Codable { let message: String }
        let url = baseURL.appendingPathComponent("v1/chat")
        var request = makeRequest(url: url, method: "POST")
        request.httpBody = try JSONEncoder().encode(Req(message: message))
        let (data, _) = try await session.data(for: request)
        return try JSONDecoder().decode(ChatResponsePayload.self, from: data)
    }

    private func postTrace(_ payload: TraceCreatePayload) async throws {
        let url = baseURL.appendingPathComponent("v1/traces")
        var request = makeRequest(url: url, method: "POST")
        request.httpBody = try JSONEncoder().encode(payload)
        let (_, response) = try await session.data(for: request)
        guard let http = response as? HTTPURLResponse, (200..<300).contains(http.statusCode) else {
            throw URLError(.badServerResponse)
        }
    }

    private func makeRequest(url: URL, method: String) -> URLRequest {
        var request = URLRequest(url: url)
        request.httpMethod = method
        request.setValue("application/json", forHTTPHeaderField: "Content-Type")
        if let apiToken, !apiToken.isEmpty {
            request.setValue("Bearer \(apiToken)", forHTTPHeaderField: "Authorization")
        }
        return request
    }
}
