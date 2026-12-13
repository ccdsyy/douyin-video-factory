# douyin-video-factory MCP server

GLM 账本视频工厂的 MCP（Model Context Protocol）接入层。**零依赖**——只要 python3，不需要 pip 装任何包。配合 `skills/douyin-video-factory/` 使用：skill 管知识（怎么做），MCP 管手脚（实时查账、过审、打包、终检）。

## 一、7 个工具一览

| 工具 | 作用 | 什么时候调 |
|---|---|---|
| `ledger_list` | 实时扫描账本全表（24 单+新单：单号/标题/时长/大小/zip MD5/记录值是否一致） | 「查账本」「现在几单在手」 |
| `ledger_get` | 单据详情：发布文案全文、实测账、物证、MD5、目录清单 | 「No.024 的口诀是什么」 |
| `qa_check` | 文案过审：引流红线（一票否决）/绝对化承诺/钩子/数字密度（含中文数字）/盖戳/话题/口头禅/模糊词 | 任何文案定稿前 |
| `scaffold_video` | 新单脚手架：目录+实测账五要素模板+发布文案五件套模板（预填单号标题口诀） | 开新单第一步 |
| `package_delivery` | 交付三件套：zip（脚本+实测账+文案）+ MD5校验.txt；无成片拒绝打包 | 管线第⑦步 |
| `final_check` | 成片抽帧终检拼图 → `douyin/_final_check_vXX.jpg`（放大逐帧看） | 渲染完成后 |
| `pipeline_status` | 管线体检：ffmpeg/ffprobe/三字体/底图/角色帧/numpy·PIL/账本单据数 | 换环境先跑 |

## 二、接入配置

### Claude Desktop / 通用 stdio 客户端（claude_desktop_config.json）

```json
{
  "mcpServers": {
    "douyin-video-factory": {
      "command": "python3",
      "args": ["/path/to/mcp-stdio/server.py"],
      "env": { "DOUYIN_DIR": "/path/to/douyin" }
    }
  }
}
```

### Cursor / Cline（.cursor/mcp.json 或 cline_mcp_settings.json）

```json
{
  "mcpServers": {
    "douyin-video-factory": {
      "command": "python3",
      "args": ["/path/to/mcp-video-factory/server.py"],
      "env": { "DOUYIN_DIR": "/path/to/douyin" }
    }
  }
}
```

- `DOUYIN_DIR`：账本根目录（视频XX-交付 所在处），不设则默认 `/path/to/douyin`。
- Windows 客户端把 `command` 换成 python 绝对路径即可，server 纯标准库无平台依赖。

## 三、协议实现说明（自验证过）

- MCP stdio transport：每行一条 JSON-RPC 2.0 消息（UTF-8、`\n` 分隔）。
- 已实现：`initialize`（回显客户端 protocolVersion，2024-11-05 与 2025-06-18 实测通过）、`notifications/initialized`、`ping`、`tools/list`、`tools/call`。
- 错误路径：未知工具 → JSON-RPC error `-32602`；工具内异常 → `isError:true` 的 content，进程不退出。
- 日志只走 stderr，stdout 是协议通道。
- 兼容性兜底：客户端发的未知通知静默吞掉，未知带 id 请求回 `-32601`。

## 四、自测（改完 server 必跑）

```bash
cd /path/to/douyin/mcp-video-factory
python3 test_client.py server.py
```

预期：`===== 17 PASS / 0 FAIL =====`。测试用视频99 单号建脚手架并自动清理，不碰真实账本。

## 五、工具调用示例（JSON-RPC 原始形态）

```json
{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"ledger_get","arguments":{"no":24}}}
{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"qa_check","arguments":{"text":"...简介...","mode":"copy"}}}
{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"scaffold_video","arguments":{"video_no":26,"ledger_no":25,"title":" Portforwarding 还是不通？","mantra":"一层一层剥 通到哪断在哪"}}}
{"jsonrpc":"2.0","id":4,"method":"tools/call","params":{"name":"package_delivery","arguments":{"video_no":26}}}
```

## 六、边界（诚实条款）

- `ledger_list` 的时长靠 ffprobe，环境没有 ffprobe 时该列显示 null，不影响其他列。
- No.015/016（被踢判定/帧数三查）文件本体不在 douyin/ 目录（MD5 在档），`ledger_list` 不会列出它们——完整历史见 skill 分册 `references/ledger.md`。
- `qa_check` 是机检（红线/格式/结构），人设语气是否地道仍靠 skill 的人设卡判断。
