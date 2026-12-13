# mc-video-factory —— 魔搭 MCP 广场托管版
# FastMCP 实现（mcp>=1.2.0 官方 SDK），Python 3.10
# 云端托管无本地账本文件，工具全部无文件依赖：
#   qa_check          文案过审（引流红线一票否决/绝对化/钩子/数字密度/盖戳/话题/口头禅）
#   scaffold_video    新单脚手架（返回模板文本，云端不落盘）
#   koujue_library    口诀库查询（账本口诀全表）
#   craft_params      工艺参数速查（版式/SFX/时间轴公式/规格）
#   pipeline_checklist 管线环境体检清单（返回应查项，本地执行）
#   ledger_demo       示例单据（内置 No.047 实测账节选，展示账本格式）
# 本地全功能版（账本扫描/打包/抽帧终检）见仓库 mcp-stdio/server.py
from mcp.server.fastmcp import FastMCP
import re

mcp = FastMCP("mc-video-factory")

# ---------------------------------------------------------------- 口诀库（账本沉淀，单号映射以账本为准）
KOUJUE = {
    "No.012": "ping网络·FPS显卡·TPS服主，三卡分离",
    "No.013": "硬关服毁档：强杀之前先备份",
    "No.014": "搜不到要IP 直连永远在",
    "No.016": "卡≠网络差：33²/17²=3.76",
    "No.017": "每天·异地·校验",
    "No.018": "人睡觉·脚本值班",
    "No.019": "世界不动·只动背包·先查箱子·再回档",
    "No.020": "一层一层剥·通到哪断在哪",
    "No.021": "先公告·再落盘·后关门，强杀之前先备份",
    "No.023": "full=满员不是坏了",
    "No.024": "死亡不掉落一条gamerule",
    "No.025": "kick=请出去 ban=不准来",
    "No.027": "先锁后拨才零漂移",
    "No.029": "人来钟走·人走钟缓·一分钟后全冻结",
    "No.030": "怕怪开和平 饿死只在高难",
    "No.031": "保房不保血 一条就够",
    "No.032": "睡一觉=存档 床没了=白睡",
    "No.033": "物品经验 一条全保",
    "No.034": "改属性没用 新建才作数",
    "No.035": "不是卡了 是保护",
    "No.036": "下界的床会炸 锚才存档",
    "No.037": "一格荧石一格命",
    "No.041": "水里炸 不掉块",
    "No.042": "跑也炸，养猫不炸",
    "No.043": "源黑曜，流圆石",
    "No.044": "插火把，不刷怪",
    "No.045": "挖底就塌 火把能撑",
    "No.046": "排排站，一炮平",
    "No.047": "摔23格死，垫块免伤",
}

CRAFT = """工艺参数速查（账本视频工厂 v49 工艺）
■ 成片规格: 1920×1080 @30fps · 30~45s · 15~21MB · libx264 crf17
■ 版式分层: 角色帧(左下 58,1045) / Q卡锚(1250,290) / A卡锚(1250,570) / 药丸锚(1250,560)
            舞台图形(y700~1040) / 字幕条(y965±37) —— 各占一层不重叠
■ 卡片规格: 深底 FILL=(16,22,58,242) 描边 LINE=(90,150,255) 强调 金(255,208,100)/绿(44,220,130)/红(255,95,95)
■ 动效: ease-out-back(1.7) 弹入 / ease_in(x)=x³ 收走；块卡 Q@起+0.70s A@+0.45s 后；B3块卡 d0=1.15 特判避药丸
■ 时间轴公式(全部由逐句TTS实测时长LD推导, 零手抄):
    l1=0.90 | INTRO_END=l1+LD1+0.35 | l2=INTRO_END+0.35
    B1=l2 | QA1_END=块末句结束 | PILL1=QA1_END+0.35(窗1.2s+0.35fade)
    下一块起点 = PILL + 1.75 | 同块句间 gap 0.55~0.70 | 口诀句 = 前块结+0.90
    TAIL0 = 口诀句结束+0.45 | TOTAL = TAIL0+3.0(片尾终端梗固定3s)
■ SFX四件套: pop(660→940Hz 45ms衰减) / tick(1180Hz) / whoosh(噪声低通240ms) / thump(88→54Hz下扫)
  + 55Hz pad 铺底(lfo呼吸) amix normalize=0 limiter 0.9
■ 声学验收: 句中 RMS ≈ -20dB(人声) / 间隙 ≤ -29dB(纯底噪) —— 零音画延时实锤
■ PROBE帧位参考(43s片): 0,120,300,430,480,560,640,720,760,870,960,1050,1150,1250,1296
■ 铁律: PROBE先行 / 终检放大逐帧看 / 全量渲前清帧缓存 / replace后assert / 旧版永不删"""

CHECKLIST = """管线环境体检清单(在本机逐项执行, 全过才开工):
1. which ffmpeg ffprobe python3        → 三个都要在
2. python3 -c "import numpy, PIL"      → 渲染依赖
3. fc-list | grep -i "noto-serif-sc|wqy" → 中文黑体/楷体(缺则改渲染器字体常量)
4. ls $VIDEO_DIR/lines/*.wav           → 逐句TTS已生成
5. for f in lines/*.wav; do ffprobe -v error -show_entries format=duration -of csv=p=0 $f; done
                                       → 句时长已实测(禁止估算)
6. 素材清单: 背景底图(1920×1080) + 角色帧(563×980 透明底, 单帧静态可跑)
7. 渲染缓存目录可写(/tmp/full_vXX)
全过后: PROBE抽帧 → 放大看版面 → 全量渲染 → 终检13帧拼图"""

DEMO_LEDGER = """== 账本 No.047《摔伤梯度+免摔三件套》实测账(节选示例) ==
环境: 原版服务端 1.21.8 · zombie代测 ×3轮全一致 · forceload保载 · 零编造
实验设计: 基线组(普通方块梯度) → 干预组(黏液/干草/水) → 对照组(不垫石头)
数据:
  A 摔伤梯度: 3格0伤 / 5格2伤 / 10格7伤 / 15格12伤 / 23格满血20正好死
    → 公式: 伤害 = 格数 − 3 (逐组代数全过)
  B 23格垫黏液块: 伤0.0 (零伤害)
  C 23格垫干草块: 伤4.0 (减伤80%)
  D 23格垫水: 伤0.0 (零伤害)
  E 23格不垫(石头): DEAD (基线对照)
口诀: 摔23格死，垫块免伤。
坑档(节选): ①NoAI实体不累计摔落 → 探针必须NoAI=0 ②夜晚fall不结算是伪象 → 统一白天
  ③白天zombie日晒燃烧干扰读数 → weather rain ④实验区必须forceload防区块卸载
账本纪律: 每个数字都有命令回显支撑; 物证=回显+日志双份; 公式代数逐组验算"""

# ---------------------------------------------------------------- 工具实现（自 stdio 版移植，去文件依赖）

@mcp.tool()
def qa_check(text: str, title: str = "", mode: str = "copy") -> str:
    """发布文案过审。mode: copy=简介 | title=标题 | comment=置顶评论。
    检查: 引流红线(一票否决)/绝对化承诺/钩子形态/数字密度/盖戳/话题标签/口头禅/禁用开头/指路。"""
    fails, warns, oks = [], [], []
    red = re.findall(r'(qq|QQ|ＱＱ|微信|weixin|wechat|加群|网盘|百度盘|提取码|https?://|www\.)', text + title)
    if red:
        fails.append('引流红线命中: %s（评论区/简介/口播一律不出现，指路主页置顶即可）' % ','.join(sorted(set(red))))
    else:
        oks.append('引流红线: 干净')
    abs_words = re.findall(r'(包过|必中|稳赚|百分百|100%成功|必成|一定行)', text + title)
    if abs_words:
        fails.append('绝对化承诺禁用: %s' % ','.join(sorted(set(abs_words))))
    else:
        oks.append('绝对化承诺: 无')
    first = re.split(r'[。！\n]', text.strip())[0] if text.strip() else ''
    if mode == 'title':
        if len(title) > 20:
            fails.append('标题 %d 字 > 20 硬上限' % len(title))
        else:
            oks.append('标题长度: %d 字 ≤ 20' % len(title))
    else:
        if '?' in first or '？' in first or re.search(r'(为什么|怎么|怎么办|还是|就给|能给|多久|多少)', first):
            oks.append('钩子: 首句有问题/事故形态')
        else:
            warns.append('钩子: 首句没有问句/事故形态——「%s」' % first[:30])
    nums = re.findall(r'\d+(?:\.\d+)?', text) + re.findall(r'[一二两三四五六七八九十百千]+', text)
    if mode != 'title':
        if len(nums) >= 2:
            oks.append('数字密度: %d 个数字（含中文数字，账本思维达标）' % len(nums))
        else:
            warns.append('数字密度: 仅 %d 个——「大概/差不多」不入账，钉具体数字' % len(nums))
        if re.search(r'(大概|差不多|好多|很多)', text):
            warns.append('模糊词出现（大概/差不多/好多）——账本人设要求精确')
        if re.search(r'(✅|❌|待核|盖个戳)', text):
            oks.append('盖戳: 有')
        else:
            warns.append('盖戳: 缺 ✅/❌/待核——四段式第三段')
        tags = re.findall(r'#[^\s#]+', text)
        if tags:
            oks.append('话题标签: %s（挂在尾部）' % ' '.join(tags[:6]))
        else:
            warns.append('话题标签: 缺 #话题——简介尾部必挂')
        if not re.search(r'(评论区|评论|主页)', text):
            warns.append('指路缺失: 四段式第四段要有指路（主页/评论区）')
    if re.match(r'\s*作为一个AI', text):
        fails.append('禁用「作为一个AI」开头')
    verdict = 'FAIL' if fails else ('WARN' if warns else 'PASS')
    out = ['qa_check 判定: %s' % verdict, '']
    for k, v in (('❌ FAIL', fails), ('⚠ WARN', warns), ('✅ PASS', oks)):
        for item in v:
            out.append('%s %s' % (k, item))
    if verdict == 'PASS':
        out += ['', '过审。文案可出门。']
    return '\n'.join(out)


@mcp.tool()
def scaffold_video(video_num: int, title: str, koujue: str = "") -> str:
    """新单脚手架：返回实测账五要素模板 + 发布文案五件套模板（云端不落盘，复制到本地工作目录）。
    video_num=视频号(账本单号=视频号-1)，title=单名，koujue=口诀(≤10字)。"""
    no = video_num - 1
    CN = {1:'一',2:'二',3:'三',4:'四',5:'五',6:'六',7:'七',8:'八',9:'九',10:'十'}
    def cn_num(n):
        if n in CN: return CN[n]
        if n < 20: return '十' + CN[n - 10]
        if n % 10 == 0: return CN[n // 10] + '十'
        return CN[n // 10] + '十' + CN[n % 10]
    cn = cn_num(no) if no <= 99 else str(no)
    led = '''== 视频%d %s 实测账 ==
环境: <真环境+版本号>
实验设计: 基线组(<正常情况>) → 干预组(<你加的东西>) → 对照组(<排除干扰>)
实测数据 (命令: <具体命令>, 重复<1~3>轮):
1. <态A>: <回显原话>   ← <机制>
2. <态B>: <回显原话> (双物证: 回显+日志 [原话])
3. <态C>: <回显原话>   ← <机制>
公式: <把每组数字代进去验算>
语义: <知识体系位置，关联 No.0XX>
坑: <踩坑实录>
口诀: %s
''' % (video_num, title or '<单名>', koujue or '<口诀≤10字>')
    copy = '''# 视频%d《账本第%s单：%s》发布文案

## 标题（≤20 字硬约束）
实测MC：%s

## 简介（话题在尾部）
<钩子问句>？实测答案：**<一句话结论>**。 <①②③实测账钉数据，数字同口径> 口诀：<口诀>。 <互动问句>？评论区报数。 实测全程在账本视频 No.%03d，<计数口径>零编造。 #Minecraft #我的世界 #MC机制 #游戏攻略 #沙盒游戏

## 置顶评论（发布后立刻发+置顶）
真实度声明：全部原版服亲手实测（账本 No.%03d），<实测口径说明>。 <三个进阶点>。 实验纪律：<踩过的伪象坑>。 <互动问句>？

## 导流文案
- 2s 决胜：<钩子>
- 视觉主秀：<主秀图形>
- 反常识爆点：<反常识点>
- 实用爆点：<实用点>

## 发布参数备忘
- 成片：视频%d-账本第%s单-%s.mp4 · <s>s · <MB> · 1920×1080@30fps
- 工艺：逐句 TTS×9 + 字幕条 + SFX + pad + 片尾 rm 梗
- 物证：素材-实测账.txt——零编造
''' % (video_num, cn, title or '<单名>', title or '<单名>', no, no, video_num, cn, title or '<单名>')
    return '脚手架模板就绪（复制到本地工作目录落地）:\n\n---- 实测账模板 ----\n%s\n---- 发布文案模板 ----\n%s' % (led, copy)


@mcp.tool()
def koujue_library(no: str = "") -> str:
    """口诀库查询。no=账本单号(如 'No.043')，留空返回全部。口诀是每单沉淀的≤10字复利资产。"""
    if no:
        for k, v in KOUJUE.items():
            if k.lower() == no.lower():
                return '%s：%s' % (k, v)
        return '口诀库上没有 %s（最新到 %s）。' % (no, max(KOUJUE))
    return '口诀库 %d 条:\n' % len(KOUJUE) + '\n'.join('%s  %s' % (k, v) for k, v in KOUJUE.items())


@mcp.tool()
def craft_params() -> str:
    """工艺参数速查：成片规格/版式分层/动效/时间轴公式/SFX 参数/声学验收/PROBE 帧位。渲染器起步照这个抄。"""
    return CRAFT


@mcp.tool()
def pipeline_checklist() -> str:
    """管线环境体检清单：换机器/第一次开工先逐项执行。返回应查项与命令（体检动作在本地做）。"""
    return CHECKLIST


@mcp.tool()
def ledger_demo() -> str:
    """示例单据：内置 No.043 实测账节选。新单照这个格式写实测账（环境/实验设计/数据/公式/口诀/坑档）。"""
    return DEMO_LEDGER


def main():
    # 魔搭托管默认 streamable-http；本地调试可 mcp.run() 走 stdio
    mcp.run()

if __name__ == "__main__":
    main()
