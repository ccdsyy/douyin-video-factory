#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
douyin-video-factory MCP server (stdio, 零依赖)

GLM 账本视频工厂的 MCP 接入层：把抖音账本视频生产的可程序化能力暴露为 7 个 tools。
协议：MCP stdio transport —— 每行一条 JSON-RPC 2.0 消息（UTF-8, \n 分隔）。
日志只写 stderr，stdout 是协议通道不许污染。

Tools:
  ledger_list        实时扫描账本全表（视频XX-交付目录 → 单号/标题/时长/MD5/状态）
  ledger_get         单据详情（文案/实测账/物证/MD5）
  qa_check           文案过审（引流红线/绝对化/钩子/数字密度/盖戳/话题/口头禅）
  scaffold_video     新单脚手架（目录+实测账模板+文案模板）
  package_delivery   交付三件套（zip + MD5校验.txt）
  final_check        成片抽帧终检拼图
  pipeline_status    管线环境体检（ffmpeg/字体/底图/角色帧/依赖）
"""
import json, os, re, sys, glob, shutil, subprocess, zipfile, hashlib, traceback

D = os.environ.get('DOUYIN_DIR', './douyin')
SERVER_NAME = 'douyin-video-factory'
SERVER_VER = '1.0.0'
LOG = sys.stderr

def log(*a):
    print('[mcp]', *a, file=LOG, flush=True)

# ---------------------------------------------------------------- 基础工具

def md5_of(path):
    h = hashlib.md5()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()

def ffprobe_duration(path):
    try:
        r = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration',
                            '-of', 'csv=p=0', path], capture_output=True, text=True, timeout=30)
        v = float(r.stdout.strip())
        return round(v, 1)
    except Exception:
        return None

def parse_ledger_dir(dirname):
    """视频25-交付 -> dict(video=25, no=24, title=op权限)"""
    m = re.match(r'视频(\d+)-交付', dirname)
    if not m:
        return None
    video = int(m.group(1))
    no = video - 1
    # 从 mp4 文件名抠单名：视频25-账本第二十四单-op权限.mp4
    title = None
    for mp4 in glob.glob(os.path.join(D, dirname, '*.mp4')):
        mm = re.search(r'账本[^-]*单-(.+)\.mp4$', os.path.basename(mp4))
        if mm:
            title = mm.group(1)
            break
    # 无成片时从发布文案首行书名号抠：《账本第九十八单：测试单》发布文案
    if not title:
        for md in glob.glob(os.path.join(D, dirname, '*发布文案.md')):
            try:
                with open(md, encoding='utf-8', errors='replace') as f:
                    mm = re.search(r'《(.+)》', f.readline())
                if mm:
                    title = re.sub(r'^账本[^：]*单[：:]?', '', mm.group(1)) or mm.group(1)
                    break
            except Exception:
                pass
    return dict(video=video, no=no, title=title, dir=dirname)

CN_NUM = {'一':1,'二':2,'三':3,'四':4,'五':5,'六':6,'七':7,'八':8,'九':9,'十':10,
          '十一':11,'十二':12,'十三':13,'十四':14,'十五':15,'十六':16,'十七':17,'十八':18,
          '十九':19,'二十':20,'二十一':21,'二十二':22,'二十三':23,'二十四':24,'二十五':25}

def scan_ledger():
    rows = []
    for d in sorted(glob.glob(os.path.join(D, '视频*-交付'))):
        base = os.path.basename(d)
        info = parse_ledger_dir(base)
        if not info:
            continue
        mp4s = glob.glob(os.path.join(d, '*.mp4'))
        mp4 = mp4s[0] if mp4s else None
        zips = glob.glob(os.path.join(d, '*.zip'))
        row = dict(no=info['no'], video=info['video'], title=info['title'], dir=base,
                   has_mp4=bool(mp4),
                   mp4_size_mb=round(os.path.getsize(mp4) / 1e6, 1) if mp4 else None,
                   duration_s=ffprobe_duration(mp4) if mp4 else None,
                   has_zip=bool(zips),
                   zip_md5=(md5_of(zips[0]) if zips else None))
        # MD5 校验文件里的记录值
        md5_txt = os.path.join(d, 'MD5校验.txt')
        if os.path.exists(md5_txt):
            try:
                with open(md5_txt, encoding='utf-8', errors='replace') as f:
                    txt = f.read().strip()
                row['md5_recorded'] = txt.split()[0] if txt else None
            except Exception:
                row['md5_recorded'] = None
        # 发布文案在不在
        row['has_copy'] = bool(glob.glob(os.path.join(d, '*发布文案.md')))
        rows.append(row)
    return rows

# ---------------------------------------------------------------- 七个工具实现

def tool_ledger_list(args):
    rows = scan_ledger()
    lines = ['账本全表（实时扫描 %s，单号 = 视频号 - 1）' % D, '',
             '%-4s %-6s %-22s %-8s %-7s %-6s %-6s %s' % ('No.', '视频', '单名', '时长', '大小MB', 'zip', '文案', 'zip MD5前8')]
    for r in rows:
        lines.append('%-4d %-6d %-22s %-8s %-7s %-6s %-6s %s' % (
            r['no'], r['video'], r['title'] or '?',
            ('%ss' % r['duration_s']) if r['duration_s'] else '-',
            r['mp4_size_mb'] if r['mp4_size_mb'] is not None else '-',
            'Y' if r['has_zip'] else 'N',
            'Y' if r['has_copy'] else 'N',
            (r['zip_md5'] or r.get('md5_recorded') or '-')[:8]))
    missing = [n for n in range(2, max([r['video'] for r in rows], default=2) + 1)
               if not any(r['video'] == n for r in rows)]
    if missing:
        lines.append('')
        lines.append('视频目录空缺: %s（对应 No.%s；No.015/016 文件不在档，MD5 见 ledger.md）'
                     % (missing, ','.join(str(v - 1) for v in missing)))
    return '\n'.join(lines)

def tool_ledger_get(args):
    no = args.get('no')
    if no is None:
        raise ValueError('缺参数: no（账本单号 1-24）')
    no = int(no)
    hits = [r for r in scan_ledger() if r['no'] == no]
    if not hits:
        return '账本上没有 No.%03d（视频目录不存在或无 mp4）。No.015/016 文件不在档，见 skill references/ledger.md。' % no
    r = hits[0]
    d = os.path.join(D, r['dir'])
    out = ['== 账本 No.%03d / 视频%d / %s ==' % (no, r['video'], r['title'] or '?'),
           '目录: %s' % d, '']
    files = sorted(os.listdir(d))
    out.append('物证清单 (%d 件):' % len(files))
    for fn in files:
        sz = os.path.getsize(os.path.join(d, fn))
        out.append('  - %s (%s)' % (fn, ('%.1fMB' % (sz / 1e6)) if sz > 1e6 else '%dB' % sz))
    copies = glob.glob(os.path.join(d, '*发布文案.md'))
    if copies:
        with open(copies[0], encoding='utf-8', errors='replace') as f:
            out += ['', '---- 发布文案 ----', f.read().strip()]
    ledgers = glob.glob(os.path.join(d, '素材-*实测*.txt'))
    if ledgers:
        with open(ledgers[0], encoding='utf-8', errors='replace') as f:
            out += ['', '---- 实测账 ----', f.read().strip()]
    md5txt = os.path.join(d, 'MD5校验.txt')
    if os.path.exists(md5txt):
        with open(md5txt, encoding='utf-8', errors='replace') as f:
            out += ['', '---- MD5 ----', f.read().strip()]
    return '\n'.join(out)

def tool_qa_check(args):
    text = args.get('text') or ''
    title = args.get('title') or ''
    mode = args.get('mode') or 'copy'   # copy=发布文案简介 | title=标题 | comment=置顶评论
    fails, warns, oks = [], [], []
    # 1. 引流红线（一票否决）
    red = re.findall(r'(qq|QQ|ＱＱ|微信|weixin|wechat|加群|网盘|百度盘|提取码|https?://|www\.)', text + title)
    if red:
        fails.append('引流红线命中: %s（评论区/简介/口播一律不出现，指路主页置顶即可）' % ','.join(sorted(set(red))))
    else:
        oks.append('引流红线: 干净')
    # 2. 绝对化承诺
    abs_words = re.findall(r'(包过|必中|稳赚|百分百|100%成功|必成|一定行)', text + title)
    if abs_words:
        fails.append('绝对化承诺禁用: %s' % ','.join(sorted(set(abs_words))))
    else:
        oks.append('绝对化承诺: 无')
    # 3. 钩子（第一句要有钩子形态）
    first = re.split(r'[。！\n]', text.strip())[0] if text.strip() else ''
    if mode == 'title':
        if len(title) > 55:
            fails.append('标题 %d 字 > 55 上限' % len(title))
        else:
            oks.append('标题长度: %d 字 ≤ 55' % len(title))
    else:
        if '?' in first or '？' in first or re.search(r'(为什么|怎么|怎么办|还是|就给|能给|多久|多少)', first):
            oks.append('钩子: 首句有问题/事故形态')
        else:
            warns.append('钩子: 首句没有问句/事故形态——「%s」' % first[:30])
    # 4. 数字密度（账本人设：只认具体数字；中文数字也算——第二十四单/三态）
    nums = re.findall(r'\d+(?:\.\d+)?', text) + re.findall(r'[一二两三四五六七八九十百千]+', text)
    if mode != 'title':
        if len(nums) >= 2:
            oks.append('数字密度: %d 个数字（含中文数字，账本思维达标）' % len(nums))
        else:
            warns.append('数字密度: 仅 %d 个——「大概/差不多」不入账，钉具体数字' % len(nums))
        if re.search(r'(大概|差不多|好多|很多)', text):
            warns.append('模糊词出现（大概/差不多/好多）——账本人设要求精确')
    # 5. 盖戳（文案模式要求三选一）
    if mode == 'copy':
        if re.search(r'(✅|❌|待核|盖个戳)', text):
            oks.append('盖戳: 有')
        else:
            warns.append('盖戳: 缺 ✅/❌/待核——四段式第三段')
    # 6. 话题标签（简介尾部）
    if mode == 'copy':
        tags = re.findall(r'#[^\s#]+', text)
        if tags:
            oks.append('话题标签: %s（挂在尾部）' % ' '.join(tags[:6]))
        else:
            warns.append('话题标签: 缺 #话题——抖音简介尾部必挂')
    # 7. 口头禅单条最多一个
    catch = re.findall(r'(懒得[。.]|饵看到了，不吃|这笔记账上)', text)
    if len(catch) > 1:
        warns.append('口头禅出现 %d 次 > 1（单条最多一个）' % len(catch))
    elif catch:
        oks.append('口头禅: 1 个')
    # 8. 禁用开头
    if re.match(r'\s*作为一个AI', text):
        fails.append('禁用「作为一个AI」开头')
    # 9. 互动钩（简介模式）
    if mode == 'copy' and not re.search(r'(评论区|评论|群|主页)', text):
        warns.append('指路缺失: 四段式第四段要有 指路（主页/群/评论区）')
    verdict = 'FAIL' if fails else ('WARN' if warns else 'PASS')
    out = ['qa_check 判定: %s' % verdict, '']
    for k, v in (('❌ FAIL', fails), ('⚠ WARN', warns), ('✅ PASS', oks)):
        for item in v:
            out.append('%s %s' % (k, item))
    if mode == 'copy' and verdict == 'PASS':
        out += ['', '过审。文案可出门：标题另测一次 mode=title。']
    return '\n'.join(out)

def tool_scaffold_video(args):
    video = args.get('video')
    title = args.get('title') or ''
    mantra = args.get('mantra') or ''
    topic = args.get('topic') or ''
    if not video:
        raise ValueError('缺参数: video（视频号，例 26）')
    video = int(video)
    no = video - 1
    CN = {1:'一',2:'二',3:'三',4:'四',5:'五',6:'六',7:'七',8:'八',9:'九',10:'十'}
    def cn_num(n):
        if n in CN: return CN[n]
        if n < 20: return '十' + CN[n - 10]
        if n % 10 == 0: return CN[n // 10] + '十'
        return CN[n // 10] + '十' + CN[n % 10]
    d = os.path.join(D, '视频%d-交付' % video)
    if os.path.exists(d):
        return '目录已存在: %s（旧版永不删，直接在里面干活或换号）' % d
    os.makedirs(d)
    cn = cn_num(no) if no <= 99 else str(no)
    led = os.path.join(d, '素材-实测账.txt')
    with open(led, 'w', encoding='utf-8') as f:
        f.write('''== 视频%d %s 实测账 ==
环境: <真环境+版本号>
实测三态 (命令: <具体命令>):
1. <态A>: <回显原话>   ← <机制>
2. <态B>: <回显原话> (双物证: 回显+日志 [原话])
3. <态C>: <回显原话>   ← <机制>
语义: <知识体系位置，关联 No.0XX>
坑: <踩坑实录>
口诀: %s
''' % (video, title or '<单名>', mantra or '<口诀≤10字>'))
    copy = os.path.join(d, '视频%d-发布文案.md' % video)
    with open(copy, 'w', encoding='utf-8') as f:
        f.write('''# 视频%d《账本第%s单：%s》发布文案

## 标题（≤55字）
账本第%s单：%s

## 简介（话题在尾部）
第%s单，<事故钩子>。没有实际演示 = 白说。 翻实测账本：<三态列表，数字实测口径>。 口诀：%s。 <互动问句>#Minecraft #开服 #干货分享%s

## 置顶评论（发布后立刻发+置顶）
账本 No.%03d 已记账。实测三态：<A→B→C>。<工具/命令>。和 No.0XX 配套食用：<分工>。

## QQ 群导流文案
- <这单和群内资源的联动，zip 里有什么可复跑>

## 发布参数备忘
- 时长 <s> · <MB> · 纯气泡+音效工艺
- 实测全真：<环境>，物证=<回显+日志>
- 发布方式：会话复活后自动发，或 TA 手机手动发
''' % (video, cn, title or '<单名>', cn, title or '<单名>', cn,
       mantra or '<口诀>', (' #' + topic) if topic else '', no))
    return '''脚手架就绪: %s
  - 素材-实测账.txt（五要素模板，实测后回填）
  - 视频%d-发布文案.md（四段式五件套模板）
下一步: ①实测回填实测账 ②文案回填+qa_check ③复制上一单 gen_cards/render/encode 起步''' % (d, video)

def tool_package_delivery(args):
    video = args.get('video')
    if not video:
        raise ValueError('缺参数: video（视频号）')
    video = int(video)
    d = os.path.join(D, '视频%d-交付' % video)
    if not os.path.isdir(d):
        return '目录不存在: %s' % d
    mp4s = glob.glob(os.path.join(d, '*.mp4'))
    if not mp4s:
        return '目录里没有 mp4，成片先出再打包。'
    zipname = os.path.basename(mp4s[0])[:-4] + '.zip'
    members = []
    for pat in ('*.py', '素材-*.txt', '*实测账*.txt', '*发布文案.md', '*.sh', '*.ini'):
        members += [f for f in glob.glob(os.path.join(d, pat))]
    members = sorted(set(m for m in members if os.path.basename(m) != 'MD5校验.txt'))
    if not members:
        return '没有可打包内容（实测脚本/实测账/文案全缺）——没有实测 = 白说，先补实测。'
    zippath = os.path.join(d, zipname)
    with zipfile.ZipFile(zippath, 'w', zipfile.ZIP_DEFLATED) as z:
        for m in members:
            z.write(m, os.path.basename(m))   # -j junk paths
    digest = md5_of(zippath)
    with open(os.path.join(d, 'MD5校验.txt'), 'w', encoding='utf-8') as f:
        f.write('%s  %s\n' % (digest, zipname))
    return '\n'.join([
        '交付三件套就绪:',
        '  mp4 : %s (%.1fMB)' % (os.path.basename(mp4s[0]), os.path.getsize(mp4s[0]) / 1e6),
        '  zip : %s (%.1fMB, %d 件: %s)' % (zipname, os.path.getsize(zippath) / 1e6, len(members),
                                             ', '.join(os.path.basename(m) for m in members)),
        '  md5 : %s  %s' % (digest, zipname),
        '提醒: 「发过」≠「收到」——大文件双通道确认。'])

def tool_final_check(args):
    video = args.get('video')
    frames = args.get('frames')  # 可选: 帧号列表
    if not video:
        raise ValueError('缺参数: video（视频号）')
    video = int(video)
    d = os.path.join(D, '视频%d-交付' % video)
    mp4s = glob.glob(os.path.join(d, '*.mp4'))
    if not mp4s:
        return '目录里没有 mp4: %s' % d
    src = mp4s[0]
    dur = ffprobe_duration(src) or 27.8
    fps = 30
    wdir = '/tmp/full_v%d' % video
    os.makedirs(wdir, exist_ok=True)
    if frames:
        sel = '+'.join('eq(n,%d)' % int(f) for f in frames)
    else:
        sel = '+'.join('eq(n,%d)' % int(dur * fps * t) for t in
                       (0.05, 0.18, 0.32, 0.45, 0.58, 0.72, 0.86, 0.95))
    sel_file = os.path.join(wdir, 'sel.txt')
    with open(sel_file, 'w') as f:
        f.write("select='%s'\n" % sel)
    for old in glob.glob(os.path.join(wdir, 'chk_*.jpg')):
        os.remove(old)
    r = subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', src,
                        '-filter_script', sel_file, '-vsync', '0',
                        os.path.join(wdir, 'chk_%02d.jpg')],
                       capture_output=True, text=True, timeout=120)
    if r.returncode:
        return 'ffmpeg 抽帧失败: %s' % r.stderr[-300:]
    try:
        from PIL import Image
    except ImportError:
        return '缺 PIL，pip install pillow 后重试。'
    files = sorted(glob.glob(os.path.join(wdir, 'chk_*.jpg')))
    if not files:
        return '抽帧 0 张——帧号可能超出片长（片长 %ss）。' % dur
    th = [Image.open(f).resize((640, 360)) for f in files]
    sheet = Image.new('RGB', (1280, 360 * ((len(th) + 1) // 2)), (8, 10, 24))
    for i, t in enumerate(th):
        sheet.paste(t, ((i % 2) * 640, (i // 2) * 360))
    out = os.path.join(D, '_final_check_v%d.jpg' % video)
    sheet.save(out, quality=88)
    return '\n'.join(['终检拼图: %s (%d 帧)' % (out, len(files)),
                      '帧号: %s' % sel.replace('eq(n,', '').replace(')', ''),
                      '铁律: 放大逐帧看——文字截断/卡片重叠/角色遮挡/徽章残留。粗扫=没检。'])

def tool_pipeline_status(args):
    checks = []
    def add(name, ok, detail=''):
        checks.append('%s %-22s %s' % ('✅' if ok else '❌', name, detail))
    for tool in ('ffmpeg', 'ffprobe'):
        p = shutil.which(tool)
        add(tool, bool(p), p or 'PATH 里没有')
    try:
        import numpy  # noqa
        add('python numpy', True, numpy.__version__)
    except ImportError:
        add('python numpy', False, 'pip install numpy')
    try:
        import PIL  # noqa
        add('python Pillow', True, PIL.__version__)
    except ImportError:
        add('python Pillow', False, 'pip install pillow')
    for name, path in (('字体 NotoSerifSC-Black', '/usr/share/fonts/truetype/noto-serif-sc/NotoSerifSC-Black.ttf'),
                       ('字体 wqy-zenhei', '/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc'),
                       ('字体 DejaVuSansMono', '/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf'),
                       ('底图 星云背景', os.path.join(D, '预览_星云背景合成.png')),
                       ('角色帧 /tmp/gs_key', '/tmp/gs_key'),
                       ('形象定稿', os.path.join(D, '形象-终版_能量光环_尾尖.png'))):
        add(name, os.path.exists(path), path if os.path.exists(path) else 'MISSING')
    add('账本目录 douyin/', os.path.isdir(D), D)
    rows = scan_ledger()
    add('账本单据', bool(rows), '%d 个交付目录在档' % len(rows))
    if not os.path.exists('/tmp/gs_key'):
        checks.append('⚠ 角色帧 /tmp/gs_key 丢了——tmp 会丢，先重生成角色帧序列再渲染')
    return '管线环境体检:\n' + '\n'.join(checks)

# ---------------------------------------------------------------- MCP 协议层

TOOLS = [
    dict(name='ledger_list', description='实时扫描账本全表：单号/视频号/单名/时长/大小/zip/文案/MD5。查账本永远先调这个。',
         inputSchema=dict(type='object', properties={}, required=[])),
    dict(name='ledger_get', description='查单据详情：物证清单/发布文案全文/实测账全文/MD5。参数 no=账本单号(1-24)。',
         inputSchema=dict(type='object', properties=dict(no=dict(type='integer', description='账本单号')), required=['no'])),
    dict(name='qa_check', description='文案过审：引流红线/绝对化/钩子/数字密度/盖戳/话题/口头禅/指路。文案定稿前必过。',
         inputSchema=dict(type='object', properties=dict(
             text=dict(type='string', description='文案正文'),
             title=dict(type='string', description='标题（mode=title 时必填）'),
             mode=dict(type='string', enum=['copy', 'title', 'comment'], description='copy=发布文案(默认) title=标题 comment=置顶评论')),
             required=['text'])),
    dict(name='scaffold_video', description='新单脚手架：建 视频XX-交付/ 目录 + 实测账模板 + 发布文案模板。开新单第一步。',
         inputSchema=dict(type='object', properties=dict(
             video=dict(type='integer', description='视频号（账本单号=视频号-1）'),
             title=dict(type='string', description='单名，例: 后台运行'),
             mantra=dict(type='string', description='口诀≤10字'),
             topic=dict(type='string', description='本单专属话题，不带#')),
             required=['video'])),
    dict(name='package_delivery', description='交付三件套打包：zip(实测脚本+实测账+文案) + MD5校验.txt。',
         inputSchema=dict(type='object', properties=dict(video=dict(type='integer', description='视频号')), required=['video'])),
    dict(name='final_check', description='成片抽帧终检拼图 → douyin/_final_check_vXX.jpg。拼图必须放大逐帧看。',
         inputSchema=dict(type='object', properties=dict(
             video=dict(type='integer', description='视频号'),
             frames=dict(type='array', items=dict(type='integer'), description='可选帧号列表，缺省按片长均匀8帧')),
             required=['video'])),
    dict(name='pipeline_status', description='管线环境体检：ffmpeg/字体/底图/角色帧/依赖/账本目录。换环境先跑这个。',
         inputSchema=dict(type='object', properties={}, required=[])),
]

IMPL = {
    'ledger_list': tool_ledger_list,
    'ledger_get': tool_ledger_get,
    'qa_check': tool_qa_check,
    'scaffold_video': tool_scaffold_video,
    'package_delivery': tool_package_delivery,
    'final_check': tool_final_check,
    'pipeline_status': tool_pipeline_status,
}

def reply(msg_id, result):
    sys.stdout.write(json.dumps(dict(jsonrpc='2.0', id=msg_id, result=result), ensure_ascii=False) + '\n')
    sys.stdout.flush()

def reply_error(msg_id, code, message):
    sys.stdout.write(json.dumps(dict(jsonrpc='2.0', id=msg_id,
                                     error=dict(code=code, message=message)), ensure_ascii=False) + '\n')
    sys.stdout.flush()

def handle(req):
    method = req.get('method', '')
    msg_id = req.get('id')
    if method == 'initialize':
        ver = req.get('params', {}).get('protocolVersion', '2024-11-05')
        reply(msg_id, dict(protocolVersion=ver,
                           capabilities=dict(tools=dict(listChanged=False)),
                           serverInfo=dict(name=SERVER_NAME, version=SERVER_VER)))
    elif method == 'notifications/initialized':
        pass  # 通知不回
    elif method == 'ping':
        reply(msg_id, {})
    elif method == 'tools/list':
        reply(msg_id, dict(tools=TOOLS))
    elif method == 'tools/call':
        params = req.get('params', {})
        name = params.get('name')
        args = params.get('arguments') or {}
        if name not in IMPL:
            reply_error(msg_id, -32602, '未知工具: %s' % name)
            return
        try:
            text = IMPL[name](args)
            reply(msg_id, dict(content=[dict(type='text', text=text)], isError=False))
        except Exception as e:
            log('tool %s failed:', name, e)
            traceback.print_exc(file=LOG)
            reply(msg_id, dict(content=[dict(type='text', text='工具执行失败: %s' % e)], isError=True))
    elif msg_id is not None:
        reply_error(msg_id, -32601, '未知方法: %s' % method)

def main():
    log('%s v%s started, DOUYIN_DIR=%s' % (SERVER_NAME, SERVER_VER, D))
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except json.JSONDecodeError as e:
            log('bad json:', e)
            continue
        try:
            handle(req)
        except Exception as e:
            log('handle failed:', e)
            if req.get('id') is not None:
                reply_error(req['id'], -32603, '内部错误: %s' % e)

if __name__ == '__main__':
    main()
