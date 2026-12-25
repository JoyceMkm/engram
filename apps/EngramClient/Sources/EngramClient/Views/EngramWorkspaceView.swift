import SwiftUI

public struct EngramWorkspaceView: View {
    @State private var draftTrace: String = ""
    @State private var chatInput: String = ""
    @State private var lastReply: String = "随时记下一个零散念头，或者直接聊聊你正在纠结的问题。"
    @State private var snapshot = MemorySnapshot()
    @State private var statusBanner: String?
    @State private var showInspector: Bool = true

    private let triageService = EdgeTriageService()
    private let apiClient: EngramAPIClient

    public init(apiClient: EngramAPIClient = EngramAPIClient()) {
        self.apiClient = apiClient
    }

    public var body: some View {
        NavigationSplitView {
            VStack(alignment: .leading, spacing: 16) {
                // 1. Quick Capture Card (Edge AI assisted)
                VStack(alignment: .leading, spacing: 8) {
                    Label("闪记 · Capture", systemImage: "waveform.and.mic")
                        .font(.headline)
                    TextField("随口记下一个想法…", text: $draftTrace, axis: .vertical)
                        .textFieldStyle(.roundedBorder)
                        .lineLimit(2...5)
                    HStack {
                        if let statusBanner {
                            Text(statusBanner)
                                .font(.caption)
                                .foregroundStyle(.secondary)
                        }
                        Spacer()
                        Button("刻入印迹") {
                            Task { await submitTrace() }
                        }
                        .buttonStyle(.borderedProminent)
                        .disabled(draftTrace.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty)
                    }
                }
                .padding()
                .background(.quaternary.opacity(0.4), in: RoundedRectangle(cornerRadius: 14))

                Divider()

                // 2. Discussion Area
                VStack(alignment: .leading, spacing: 12) {
                    HStack {
                        Label("探讨 · Discuss", systemImage: "sparkles")
                            .font(.headline)
                        Spacer()
                        Button {
                            showInspector.toggle()
                        } label: {
                            Label("记忆透视 (\(snapshot.recalledEngrams.count))", systemImage: "brain.head.profile")
                                .font(.caption)
                        }
                    }

                    ScrollView {
                        Text(lastReply)
                            .frame(maxWidth: .infinity, alignment: .leading)
                            .padding(12)
                            .background(.thinMaterial, in: RoundedRectangle(cornerRadius: 12))
                    }

                    HStack {
                        TextField("向 Engram 追问或碰撞想法…", text: $chatInput)
                            .textFieldStyle(.roundedBorder)
                        Button("发送") {
                            Task { await sendChat() }
                        }
                        .disabled(chatInput.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty)
                    }
                }
            }
            .padding()
            .navigationTitle("Engram · 印迹")
        } detail: {
            // 3. White-Box Memory Inspector Drawer
            List {
                Section("本轮唤醒印迹 (White-Box Recall)") {
                    if snapshot.recalledEngrams.isEmpty {
                        Text("发起对话后，这里会透明展示被唤醒的印迹及其版本演化状态。")
                            .foregroundStyle(.secondary)
                    } else {
                        ForEach(snapshot.recalledEngrams) { item in
                            VStack(alignment: .leading, spacing: 4) {
                                HStack {
                                    Text(item.topic)
                                        .font(.caption.bold())
                                        .padding(.horizontal, 6)
                                        .padding(.vertical, 2)
                                        .background(.blue.opacity(0.15), in: Capsule())
                                    Text(item.status == "active" ? "当前生效" : "历史演化版本")
                                        .font(.caption2)
                                        .foregroundStyle(item.status == "active" ? .green : .orange)
                                }
                                Text(item.statement)
                                    .font(.subheadline)
                            }
                            .padding(.vertical, 4)
                        }
                    }
                }

                if !snapshot.inspectedTraces.isEmpty {
                    Section("Agent 自主回读的原话 (Trace Provenance)") {
                        ForEach(snapshot.inspectedTraces) { trace in
                            VStack(alignment: .leading, spacing: 4) {
                                Text(trace.capturedAt)
                                    .font(.caption2)
                                    .foregroundStyle(.secondary)
                                Text(trace.rawText)
                                    .font(.caption)
                            }
                        }
                    }
                }
            }
            .navigationTitle("印迹透视")
        }
    }

    private func submitTrace() async {
        let raw = draftTrace
        draftTrace = ""
        let triage = await triageService.triage(rawText: raw)
        #if os(iOS)
        let source = "ios_text"
        #else
        let source = "macos_app"
        #endif
        let payload = TraceCreatePayload(
            rawText: raw,
            cleanText: triage.cleanText,
            source: source,
            edgeTags: triage.tags,
            worthExtracting: triage.worthExtracting
        )
        let synced = await apiClient.captureTrace(payload)
        statusBanner = synced
            ? "已同步（端侧判定提取=\(triage.worthExtracting ? "是" : "否")）"
            : "离线已暂存队列，联网后自动同步"
    }

    private func sendChat() async {
        let text = chatInput
        chatInput = ""
        do {
            let res = try await apiClient.chat(message: text)
            lastReply = res.reply
            snapshot = res.memorySnapshot
        } catch {
            lastReply = "连接本地 engram-core 失败，请先启动 `uv run engram-server`。"
        }
    }
}
