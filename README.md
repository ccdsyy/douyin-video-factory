# douyin-video-factory

把「实测取证短视频」的全套生产流程工程化：**真实服务器实验 → 实测账 → 文案 → 卡片 → 渲染 → 终检 → 打包**，产出 30~45 秒竖版科普短视频。每一单的数字必须来自真实实验并可复算——口播里的每个结论都有命令回执或文件物证背书。

本仓库公开三个部分：

```
├── skills/                  # Skill 包：知识层（怎么做）
│   ├── SKILL.md             # 语用判断 + 工具路由 + 十条铁律
│   ├── WALKTHROUGH.md       # 面向小模型的逐步 walkthrough
│   ├── references/          # 三分册：账本与文案 / 管线 / 发布
│   └── examples/            # 示例：实测账 / 口播稿 / 渲染脚本骨架 / 文案
├── mcp-stdio/               # MCP Server（stdio 版，零依赖，管本地文件手脚）
│   ├── server.py            # 7 工具：查账/过审/脚手架/打包/终检/体检
│   └── README.md
├── mcp-modelscope/          # MCP Server（魔搭托管版，FastMCP + streamable-http）
│   ├── mc_video_factory/    # 5 个云端工具（无本地文件依赖）
│   └── README.md            # 魔搭部署步骤
└── LICENSE                  # MIT
```

## 核心理念

1. **实测优先**：所有视频结论来自对真实服务器的受控实验（对照组、探针、双种子），不从百科抄。
2. **账本思维**：每一单登记单号、口诀、物证 MD5，跨单互链形成复利资产。
3. **小模型可接手**：skill 的 WALKTHROUGH + examples 让没有完整上下文的模型也能按单复刻流程。
4. **过审前置**：文案先过 `qa_check`（引流红线一票否决）再进渲染，返工成本趋零。
5. **交付三件套**：mp4 + zip（脚本+实测账+文案）+ MD5 校验，缺一不发。

## 快速开始

```bash
# ① 本地 stdio MCP（零依赖）
python3 mcp-stdio/server.py --help

# ② 魔搭托管版（云端 5 工具）
cd mcp-modelscope && pip install -r requirements.txt && python -m mc_video_factory.server

# ③ 直接用 skill 知识
# 把 skills/ 目录喂给你的 AI 助手（Claude Code / 任何支持 skill 的客户端），
# 配合 mcp-stdio 的工具即可跑完整管线。
```

示例单据见 `skills/examples/`（含一条完整的实测账、口播稿、渲染脚本骨架与发布文案）。

## 适用场景

- 游戏服务器/工具类实测科普短视频批量生产
- 需要证据链（命令回执、MD5 物证、对照实验）的内容团队
- 想把内容生产流程固化成 MCP 工具 + Skill 知识的自动化尝试

## License

MIT
