# Engram-Eval：个人演化记忆离线评测基准

本目录用于量化验证 **Engram（印迹）** 相比「全量历史直塞（Full History）」与「普通无状态检索（Naive Search）」在个人长期闪念场景下的优势。

## 四大评测维度

1. **`temporal_update`（想法演化与改口消解）**：当用户先后表达过不同甚至相反的计划/观点时，面对“我现在打算怎么做？”只采信最新 `active` 印迹；面对“我之前的想法是怎么一步步变化的？”能完整串起 `superseded -> active` 演化链。
2. **`provenance_readback`（原话细节回查）**：当浓缩印迹只记下宏观结论，而问题追问当时随口提到的具体书名、数字、报错名时，考核 Agent 调用 `read_raw_trace` 找回原话细节的能力。
3. **`cross_week_synthesis`（跨周期灵感串联）**：把相隔数周、表述用词不同但主题互补的两条闪念关联起来。
4. **`noise_resistance`（日常碎碎念抗干扰）**：混入大量“今天好困”“午饭吃了拉面”等日常情绪噪音，考核端侧 Gatekeeper 过滤率与检索信噪比。

## 运行基线检查

```bash
cd /Users/joyce/Developer/engram
uv run python eval/run_eval.py
```
