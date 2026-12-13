# mc-video-factory · 魔搭 MCP 托管版

账本视频工厂的**云端托管 MCP Server**（ModelScope MCP 广场）——文案过审、脚手架、口诀库、工艺速查、体检清单、示例单据，六个工具全部无本地文件依赖，远程 AI 助手（Claude / 通义 / 任何 MCP 客户端）可直接调用。

## 工具一览

| 工具 | 用途 |
|---|---|
| `qa_check` | 文案过审：引流红线（QQ/微信/站外链接字样）一票否决、绝对化承诺禁用、钩子句式、数字密度、盖戳、话题标签、口头禅频次 |
| `scaffold_video` | 新单脚手架：实测账模板 + 发布文案五件套模板（纯文本返回，本地落地） |
| `koujue_library` | 口诀库：账本沉淀的 ≤10 字口诀（复利资产，跨单互链） |
| `craft_params` | 工艺参数速查：成片规格 / 版式分层 / 时间轴公式 / SFX / 声学验收 / PROBE 帧位 |
| `pipeline_checklist` | 管线环境体检清单：换机器先逐项执行 |
| `ledger_demo` | 示例单据：一条完整实测账长什么样（环境/实验设计/数据/公式/口诀/坑档） |

**本地全功能版**（账本实时扫描 / 交付打包 / 成片抽帧终检——需要访问本地文件）见仓库 `mcp-stdio/`。

## 部署到魔搭

1. 登录 [魔搭社区](https://www.modelscope.cn) → 「我的」→「MCP 服务」→「创建 MCP 服务」。
2. 选择「托管部署」，仓库类型选「本地/已有代码」，上传本目录（或先推到 GitHub 再从魔搭导入）。
3. 魔搭托管环境：Python 3.10，依赖按 `requirements.txt` 安装（`mcp>=1.2.0`）。
4. 启动命令用默认（`mcp.run()`，streamable-http）。部署完成后魔搭会给出 SSE/HTTP 连接链接。
5. 客户端接入（示例）：把链接填进任意 MCP 客户端：
   ```json
   { "mcpServers": { "mc-video-factory": { "type": "sse", "url": "<魔搭给你的链接>" } } }
   ```

## 本地开发调试

```bash
pip install -r requirements.txt
python -m mc_video_factory.server        # stdio 模式
```

详细托管教程见魔搭官方文档《如何创建 MCP 服务》。
