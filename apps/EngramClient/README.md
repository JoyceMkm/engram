# EngramClient (iOS & macOS Shared Swift Package)

`EngramClient` 是 **Engram（印迹）** 的双端共享核心包（Swift 6 + SwiftUI Multiplatform），严格保持极薄、专注的职责边界：

1. **`EdgeTriageService`（端侧 AI 预处理）**：
   - 在 iOS 26 / macOS 26+ 设备上自动启用 Apple 原生 `FoundationModels`（`@Generable`），0 Token 成本在本地离线完成**口语顺滑、微标签提取与 Gatekeeper 价值判断**；
   - 在旧系统或模拟器无端侧模型环境下自动降级为毫秒级本地启发式规则，保证任何时候都能秒记。
2. **`EngramAPIClient`（离线优先同步客户端）**：
   - 断网环境下（地铁、电梯）将闪念写入本地持久化队列，网络恢复后自动同步至 `engram-core`。
3. **`EngramWorkspaceView`（极简三合一视图骨架）**：
   - 顶部/悬浮闪记输入（Capture） + 中部讨论对话流（Discuss） + 侧边/底部「白盒印迹透视抽屉（Memory Inspector）」。

## 在 Xcode 中接入双端 App

1. 打开 Xcode → 新建 Multiplatform App `EngramApp`（勾选 iOS 与 macOS）。
2. `File -> Add Package Dependencies -> Add Local...` 选择本目录 `apps/EngramClient`。
3. 在 `App` 入口直接挂载 `EngramWorkspaceView()`，即可在 iPhone（可绑定 Action Button `AppIntent`）与 Mac（可绑定 `MenuBarExtra` 悬浮窗）共用同一套核心界面。
