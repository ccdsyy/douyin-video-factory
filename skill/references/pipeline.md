# 七步管线详解（代码骨架 + 参数表 + 坑清单）

> 每单的物理产出都在 `douyin/视频XX-交付/`，管线脚本在 `douyin/` 根目录（vXX 只增不删）。骨架代码摘自已验证的 v25 / long 版本，直接复制改内容。

## 步① 实测（lab 脚本 + 实测账）

**产出**：`douyin/视频XX-交付/{工具脚本, 素材-XX实测账.txt}`

实测账五要素模板：
```
== 视频XX <单名>实测账 ==
环境: <真环境版本号，例：官方 1.21.8 原版服 + MCC v26.2 (Steve 离线身份) + RCON>
实测三态 (命令: <具体命令>):
1. <态A>: <回显原话>   ← <机制解释>
2. <态B>: <回显原话> (双物证: MCC回显+服务端日志 [原话])
3. <态C>: <回显原话>   ← <机制解释>
语义: <这单在开服知识体系里的位置，关联 No.0YY>
坑: <实测中踩的坑，一条一个事实>
口诀: <≤10字>
```

**坑**：
- 单斜杠命令在 MCC 走本地命令集，透传要用 `/send /命令`。
- 实测前清残留状态（例：昨天白名单 on 残留先关）。
- 1.21 无 op 报 Unknown 不是"无权限"，是命令树按权限下发——报错原文就是物证，别意译。

## 步② 文案（五件套）

模板见 `references/ledger.md` 第四节。产出后**必过 qa_check**（MCP 工具或手工核对）。

## 步③ 卡片（gen_cards_vXX.py）

色板（全系列统一）：
```python
FILL  = (16, 22, 52, 242)   # 深底
FILL2 = (10, 14, 36, 246)   # 更深底（物证卡）
LINE  = (90, 150, 255)      # 蓝描边=开门/默认
GOLD  = (255, 208, 100)     # 金=性能/提醒
GRN   = (44, 220, 130)      # 绿=存档/通过
RED   = (255, 95, 95)       # 红=权限/危险
TXT   = (226, 235, 250, 255); SUB = (150, 180, 230, 255)
F_BLACK = '/usr/share/fonts/truetype/noto-serif-sc/NotoSerifSC-Black.ttf'  # 主标题
F_ZEN   = '/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc'                   # 正文/物证
```

每单卡片清单：`vXX-intro.png`（票根墙用）+ Q卡/A卡/药丸卡 ×QA 组数。长视频追加：`long-intro / long-C1-4 / long-e1-4 / long-m1-4 / long-total / long-stamp`。
药丸卡（口诀）规格 560×110 radius=52；Q/A 卡随文字量 600~640 宽。

## 步④ 渲染（render_vXX.py）

固定框架：1920×1080@30fps，底图 `预览_星云背景合成.png`（中段糊化+压暗 0.55），角色帧序列 `/tmp/gs_key/k0001.png` 起 452 帧（CH_W×CH_H=563×980，左下角 CH_X=58, CH_BOT=1045），循环取帧。

动效参数（别改）：
```python
def eob2(x, s=1.7):   # ease-out-back 弹入
def ease_in(x): return x*x*x   # 收走
# QA 块时间轴: Q@T+0.10 弹入0.35s → A@T+0.55 → T+1.90 shrink合体飞药丸0.35s
# 药丸: T+2.25 pop 0.3s → 定 2.4s → 0.3s 缩走；QA块长 BW=5.95s
# 章扉: pop 2.5s → 0.35s 收；物证卡: pop 4.6s → 收；口诀: 2.6s → 收
# 片头 0.4s 淡入、片尾 1.0s 淡出；RESTS 待机区间画「GLM·待机中」徽章
```

**PROBE 先行（铁律）**：`PROBE=180,300,420,600,750,900,1050,1200,1350,1500,1650,1800 python3 render_vXX.py` → 出 `_preview_vXX.jpg` 拼图 → 放大确认版面 → 再全量。全量渲染支持断点续跑（已存在的帧跳过）。

### 配音版工艺（v38/v39 定型，配音驱动时间轴）
- **逐句 TTS×N 段**（z-ai CLI tongtong，数字句 speed 1.0/钩子口诀 0.9），每句独立 wav + `ffprobe -show_entries format=duration` 实测时长——**禁止先排卡片时间轴再配配音**（音画错位根源，12-01 TA 骂三点实录）
- LINES 常量表 `(start, dur, text, gold)`：start=前句结束+gap（同块 0.25s）；**所有动效时刻（QA 收走/药丸 pop/块起点/舞台标签/SFX 毫秒表/字幕区间）全部从 LINES 公式推导，手抄数为零**
- 交接公式闭环：块尾句结束+0.35=QA 收走完→药丸 pop→药丸窗口 1.2s+0.3s 收走→+0.25s=下一块起点（块起=前药丸 pop+1.75）——药丸永不与下一块 QA 重叠
- **字幕条=句文本在句音频区间显示**（句起前 0.05s 进/句尾后 0.15s 收，黑底圆角白字，口诀句金框）——音画零延时的根：字幕/人声/画面三方同源于 LINES
- 混音：每句 wav adelay=start_ms + SFX 0.75 + pad 1.0 → amix normalize=0
- **音频对账必做**：句中段 volumedetect 应 -20dB 左右（人声），句间隙 -29dB（纯 pad）——有声/无声边界对得上才算零延时
- 自查要点：SHRINK/PILL 的句索引极易错位一格（v39 实录 S5_END 用成句 4 结束）——公式写完打印 TIMELINE 行肉眼核对一遍

## 步⑤ 编码（encode_vXX.py）

三段式断点续跑（每步产出独立文件，崩了从断点续）：
1. 纯视频：`ffmpeg -framerate 30 -i f%04d.jpg -c:v libx264 -preset veryfast -crf 18 -pix_fmt yuv420p -t 27.8 v_only.mp4`
2. SFX 混音：SFX 四件套 wav（渲染脚本同步生成）按 SFX_EV 毫秒表 adelay → amix normalize=0 → alimiter limit=0.9
3. 封装：`-c:v copy -c:a aac -b:a 160k -movflags +faststart` → 成片 mp4

SFX 合成器参数（numpy 手写，44100Hz）：
- pop：660→940Hz 扫频 0.09s（弹入）
- tick：1180Hz 0.05s（小动作）
- whoosh：白噪声+泄漏积分 0.34s（飞/合体）
- thump：88→54Hz 下滑 0.22s（块尾/落地）
- pad：55/82.5/110.3Hz 三正弦 LFO 铺底 0.055 增益，首尾 1.2s 淡入淡出

音画对账：SFX_EV 毫秒表必须从渲染脚本的时间轴常量推导（同一来源），**手抄两份必错**。

## 步⑥ 终检（final_check_vXX.py）

```python
# 精确帧号抽帧 → 拼 1280 宽两列拼图 → _final_check_vXX.jpg
select='eq(n,45)+eq(n,150)+eq(n,225)+eq(n,405)+eq(n,540)+eq(n,588)+eq(n,660)+eq(n,711)'
```
帧号选法：每张卡片的弹入中点+1~2 帧（从时间轴常量换算 n=秒×30）。**拼图必须放大逐帧看**：文字截断/卡片重叠/角色遮挡/徽章残留。验收标准=每帧都有明确主体且无穿帮。

## 步⑦ 打包交付（package_delivery）

```bash
cd douyin/视频XX-交付
zip -j 视频XX-账本第X单-<单名>.zip <实测脚本...> 素材-XX实测账.txt 视频XX-发布文案.md
md5sum 视频XX-*.zip > MD5校验.txt
```
三件套：**mp4**（直接发抖音用）+ **zip**（实测脚本+实测账+文案，给群友复跑）+ **MD5校验.txt**（随包走）。「发过」≠「收到」：大文件双通道确认。

## 环境依赖（pipeline_status 体检项）

- ffmpeg / ffprobe；python3 + numpy + PIL(Pillow)
- 字体：NotoSerifSC-Black（noto-serif-sc 包）、wqy-zenhei、DejaVuSansMono
- 底图 `douyin/预览_星云背景合成.png`；角色帧 `/tmp/gs_key/`（**tmp 会丢**，丢了先跑角色帧生成再渲）
- 长渲染跑法：`setsid nohup python3 render_vXX.py > log 2>&1 &` 后台 + 日志轮询（沙箱 504 频发，前台长命令必挂）

## 全线坑档案（排错先查这里）

1. **音画不同步**：SFX_EV 手抄错 → 从时间轴常量推导。
2. **渲染半路崩**：断点续跑机制（跳过已存在帧）+ PROBE 先行双保险。
3. **tmp 被清**：/tmp/gs_key、/tmp/full_vXX 都会丢，重生成即可，别慌。
4. **沙箱 504**：长命令一律 setsid nohup 后台 + 日志轮询，前台盯必挂。
5. **heredoc 多层嵌套吃字符**：写 python 文件用 Write 工具，别嵌 heredoc。
6. **编码产出 0 字节**：三段式每步后检查 rc + 文件大小，别连跑三步才看。
7. **中文文件名**：zip 用 `-j`（junk paths）避免目录结构乱码；md5sum 输出含中文文件名属正常。
8. **长视频卡片复用**：直接引用各单现成 vXX-*.png，不重画——账本资产复利。
