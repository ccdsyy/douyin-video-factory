# -*- coding: utf-8 -*-
# 【示例】渲染器 —— 账本 No.047《摔伤梯度+免摔三件套》真实生产脚本(43.2s 成片)
# 工艺: 逐句TTS实测时长驱动全部动效时刻(公式推导零手抄) + Q/A锚点分离 + PROBE先行
# 素材自备: 背景底图 + 角色帧序列(见 SKILL.md Step 0 素材清单) —— 路径全部环境变量化
# 用法: 先 PROBE=0,120,300,... python3 render_示例.py 抽帧看版面, 通过后全量 python3 render_示例.py
import math, os, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

import os
D = os.environ.get('VIDEO_DIR', './')            # 工作目录(卡片/lines/成片)
BG_PATH = os.environ.get('BG_PATH', './素材/背景底图.png')   # 背景底图(自备)
KEYDIR  = os.environ.get('KEY_DIR', './素材/gs_key')         # 角色帧序列(自备, 单帧静态也行)
VL = os.environ.get('LINES_DIR', f'{D}/lines')   # TTS 逐句 wav 目录
KEY = KEYDIR; NKEY = int(os.environ.get('KEY_N', '1'))
FPS = 30; W, H = 1920, 1080
TMP = os.environ.get('TMP_DIR', '/tmp/full_render'); os.makedirs(TMP, exist_ok=True)
SR = 44100
F_BLACK = '/usr/share/fonts/truetype/noto-serif-sc/NotoSerifSC-Black.ttf'
F_ZEN   = '/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc'

# ---------- 逐句实测表 ----------
LINES = [
    (0.90,  2.78, '从多高摔下来会掉血？', False),            # l1 intro
    (4.38,  4.38, '实测：3格开始疼，10格半条命。', False),   # l2 B1起
    (9.46,  3.26, '摔23格，满血直接死。', False),            # l3
    (14.82, 1.58, '高空作业怎么保命？', False),              # l4 B2起
    (16.95, 3.28, '底下垫黏液块，零伤害还弹起来。', False),  # l5
    (20.78, 2.86, '垫干草块，伤害直接打二折。', False),      # l6
    (25.74, 5.14, '黏液块、干草块、一桶水，垫哪样都行。', False),  # l7 B3起
    (31.43, 2.66, '建高楼，先铺落地垫。', False),            # l8
    (34.99, 4.78, '口诀：摔23格死，垫块免伤。', True),       # l9 stamp
]
L = [x[0] for x in LINES]; LD = [x[1] for x in LINES]

# ---------- 派生常量（公式闭环） ----------
B1 = L[1]; B2 = L[3]; B3 = L[6]
QA1_END = L[2] + LD[2]
QA2_END = L[5] + LD[5]
QA3_END = L[7] + LD[7]
SHRINK = {B1: QA1_END - B1, B2: QA2_END - B2, B3: QA3_END - B3}
PILL = {B1: QA1_END + 0.35, B2: QA2_END + 0.35, B3: 999}
STAMP_T = L[8]
TAIL0 = L[8] + LD[8] + 0.45
TOTAL = TAIL0 + 3.0
NF = int(TOTAL * FPS)
SUB_IN, SUB_OUT = 0.05, 0.15
PILL_WIN = 1.2
# 舞台时刻(从句推导)
COL_T0 = L[1] + 0.60          # 柱状图首柱
DEAD_T = L[2] + 0.40          # 23格红柱+DEAD
SLIME_T = L[5] + 0.50         # 黏液格弹出
HAY_T = L[6] + 0.30           # 干草格
WATER_T = L[6] + 1.20         # 水格
TOWER_T = L[7] + 0.30         # 建楼垫块glow(l8句)

# ---------- 音效合成器 ----------
def env(n, a_ms, dec_ms):
    t = np.arange(n)/SR*1000.0
    return np.minimum(t/max(a_ms,0.1),1.0)*np.exp(-np.maximum(t-a_ms,0)/dec_ms)
def wav_write(path, x, gain=1.0):
    x = np.clip(x*gain,-1,1)
    st = np.stack([x, np.roll(x,3)], axis=1)
    import wave
    with wave.open(path,'w') as f:
        f.setnchannels(2); f.setsampwidth(2); f.setframerate(SR)
        f.writeframes((st*32767).astype(np.int16).tobytes())
def sfx_pop(path):
    n=int(SR*0.09); t=np.arange(n)/SR*1000.0
    x=np.sin(2*np.pi*(660+280*np.exp(-t/28))*t/1000.0)*env(n,2,45)
    wav_write(path,x,0.85)
def sfx_tick(path):
    n=int(SR*0.05); t=np.arange(n)/SR
    x=np.sin(2*np.pi*1180*t)*env(n,1,30)
    wav_write(path,x,0.5)
def sfx_whoosh(path):
    n=int(SR*0.34); rng=np.random.default_rng(7)
    x=rng.standard_normal(n)*env(n,50,240)
    k=np.zeros(n)
    for i in range(1,n): k[i]=0.985*k[i-1]+0.015*x[i]
    wav_write(path,k*2.6,0.6)
def sfx_thump(path):
    n=int(SR*0.22); t=np.arange(n)/SR
    x=np.sin(2*np.pi*(88-34*t/0.22)*t)*env(n,4,120)
    wav_write(path,x,1.0)
def sfx_pad(path):
    n=int(SR*TOTAL); t=np.arange(n)/SR
    lfo = 0.5+0.5*np.sin(2*np.pi*0.07*t)*np.sin(2*np.pi*0.013*t+1.1)
    x = (np.sin(2*np.pi*55*t)*0.5 + np.sin(2*np.pi*82.5*t)*0.3 + np.sin(2*np.pi*110.3*t)*0.2)
    fade = np.minimum(t/1.2, 1.0)*np.minimum((TOTAL-t)/1.2, 1.0)
    wav_write(path, x*0.05*lfo*fade, 1.0)

SFX_EV = {'pop': [], 'tick': [], 'whoosh': [], 'thump': []}
SFX_EV['pop'] += [1000, int((B1+0.15)*1000), int((B1+0.60)*1000), int(PILL[B1]*1000)]
SFX_EV['pop'] += [int((B2+0.15)*1000), int((B2+0.60)*1000), int(PILL[B2]*1000)]
SFX_EV['pop'] += [int((B3+0.15)*1000), int((B3+0.60)*1000)]
SFX_EV['pop'] += [int((STAMP_T+0.15)*1000), int((TAIL0+0.63)*1000)]
SFX_EV['tick'] += [int((COL_T0+0.42*i)*1000) for i in range(5)]    # 5柱弹出
SFX_EV['tick'] += [int(DEAD_T*1000), int(HAY_T*1000), int(WATER_T*1000)]
SFX_EV['thump'] += [int((L[2]+0.5)*1000), int((L[4]+0.5)*1000)]    # 摔死重击+石头DEAD
SFX_EV['whoosh'] += [int((L[4]+0.3)*1000), int((L[5]+0.4)*1000), int(QA1_END*1000), int(QA2_END*1000), int(QA3_END*1000), int((TAIL0+2.5)*1000)]
SFX_EV['thump'] += [int((PILL[b]+0.55)*1000) for b in (B1,B2)]
SFX_EV['thump'] += [int((STAMP_T+0.6)*1000), int((TAIL0+2.33)*1000), int((TAIL0+2.9)*1000)]
for _i in range(13): SFX_EV['tick'].append(int((TAIL0+0.93)*1000) + 104*_i)

# ---------- 版面 ----------
CH_W, CH_H = 563, 980
CH_X, CH_BOT = 58, 1045
Q_ANCHOR = (1250, 290)
A_ANCHOR = (1250, 570)
PILL_ANCHOR = (1250, 560)
INTRO_CEN = (1250, 430)
STAMP_CEN = (1250, 430)
INTRO_END = L[0] + LD[0] + 0.35

def glow(frame, x, y, r, color):
    for rr, aa in [(int(r*2.1), 34), (int(r*1.4), 90), (int(r), 235)]:
        g = Image.new('RGBA', (int(r*2.1)*2+4, int(r*2.1)*2+4), (0,0,0,0))
        gd = ImageDraw.Draw(g)
        gd.ellipse([2,2,rr*2+2,rr*2+2], fill=color+(aa,))
        frame.alpha_composite(g, (int(x-rr-2), int(y-rr-2)))

def draw_tag(frame, x, y, text, col, scale=1.0):
    scale = max(0.12, scale)
    f = ImageFont.truetype(F_BLACK, int(30*scale))
    tw = ImageDraw.Draw(frame).textlength(text, font=f)
    w, h = int(tw+34), int(46*scale)
    g = Image.new('RGBA', (w+20, h+20), (0,0,0,0))
    gd = ImageDraw.Draw(g)
    gd.rounded_rectangle([10, 10, 10+w, 10+h], radius=10, fill=(10,14,36,235), outline=col+(255,), width=3)
    gd.text((27, 10+h/2-16*scale), text, font=f, fill=col+(255,))
    g = g.resize((int((w+20)*scale), int((h+20)*scale)))
    frame.alpha_composite(g, (int(x-g.size[0]/2), int(y-g.size[1]/2)))

def eob2(x, s=1.7):
    x = max(0.0, min(1.0, x))
    p = x - 1
    return 1 + p*p*((s+1)*p + s)
def ease_in(x): return x*x*x

# ---------- 片尾: 终端 rm ----------
RM_CMD = 'rm 视频-示例-摔伤梯度.mp4'
PROMPT = '[GLM@账本 ~]$'
F_MONO  = '/usr/share/fonts/truetype/chinese/SarasaMonoSC-Regular.ttf'
def tail_typed(Lt):
    return int(min(1.0, max(0.0, (Lt-0.93)/1.30)) * len(RM_CMD))
def draw_terminal(frame, pop, Lt):
    x0, y0, W0, H0 = 700, 330, 1060, 400
    cx, cy = x0+W0//2, y0+H0//2
    win = Image.new('RGBA', (W0+44, H0+44), (0,0,0,0))
    d = ImageDraw.Draw(win)
    d.rounded_rectangle([22,22,22+W0,22+H0], radius=22, fill=(8,10,18,246), outline=(120,140,190,255), width=3)
    d.rounded_rectangle([22,22,22+W0,22+48], radius=22, fill=(26,30,48,246))
    d.rectangle([22,50,22+W0,70], fill=(26,30,48,246))
    for i,c in enumerate([(255,95,86),(255,189,46),(39,201,63)]):
        d.ellipse([52+i*42, 34, 76+i*42, 58], fill=c+(255,))
    ft = ImageFont.truetype(F_MONO, 26)
    d.text((22+W0/2, 47), 'GLM@账本:~', font=ft, fill=(165,175,205,255), anchor='mm')
    fm = ImageFont.truetype(F_MONO, 32)
    grn, wht = (46,224,111,255), (228,233,242,255)
    ty = 22+48+38
    d.text((54, ty), PROMPT, font=fm, fill=grn)
    pw = d.textlength(PROMPT, font=fm)
    typed = RM_CMD[:tail_typed(Lt)]
    d.text((54+pw+16, ty), typed, font=fm, fill=wht)
    tw = d.textlength(typed, font=fm)
    if (int(Lt*30) % 6) < 3:
        d.rectangle([54+pw+16+tw+8, ty+3, 54+pw+16+tw+24, ty+34], fill=wht)
    if Lt >= 2.33:
        ty2 = ty+54
        d.text((54, ty2), PROMPT, font=fm, fill=grn)
        pw2 = d.textlength(PROMPT, font=fm)
        if (int(Lt*30) % 6) < 3:
            d.rectangle([54+pw2+16, ty2+3, 54+pw2+32, ty2+34], fill=wht)
    win = win.resize((max(1,int((W0+44)*pop)), max(1,int((H0+44)*pop))))
    frame.alpha_composite(win, (int(cx-win.size[0]/2), int(cy-win.size[1]/2)))

_RNG = np.random.default_rng(43)
_CRUMBLE = _RNG.permutation(1296)

# ---------- 本单舞台: 摔伤梯度柱状图/免摔四联/建楼落地垫 ----------
AX = 1290
def draw_stage(frame, tt, idx, T):
    d = ImageDraw.Draw(frame)
    f_num = ImageFont.truetype(F_BLACK, 24)
    f_lab = ImageFont.truetype(F_ZEN, 21)
    if idx == 1:
        t = tt - T
        if t < 0.6 or t > QA1_END - T + 0.5: return
        # 摔伤梯度柱状图: 5柱 (3/5/10/15/23格 → 伤0/2/7/12/20)
        heights = [0, 2, 7, 12, 20]
        labels = ['3格', '5格', '10格', '15格', '23格']
        dmg_lab = ['0伤', '2伤', '7伤', '12伤', '20伤']
        y0 = 870
        for i in range(5):
            u = eob2(min(1.0, max(0.0, (tt-(COL_T0+0.42*i))/0.38)))
            if u <= 0.02: continue
            cx_ = AX-200+i*100
            red = (i == 4 and tt >= DEAD_T)
            col = (255,95,95) if red else (90,150,255)
            h_ = max(4, int(heights[i]*9.5*u))
            d.rounded_rectangle([cx_-28, y0-h_, cx_+28, y0], radius=5, fill=col+(235,))
            dl = ImageDraw.Draw(frame)
            dl.text((cx_, 850), dmg_lab[i], font=f_num, fill=(col[0],col[1],col[2],255), anchor='mm')
            dl.text((cx_, 895), labels[i], font=f_lab, fill=(190,205,235,255), anchor='mm')
        if tt >= DEAD_T:
            dl = ImageDraw.Draw(frame)
            draw_tag(frame, AX, 790, '满血20 摔20 = 死', (255,95,95), scale=0.9)
    elif idx == 2:
        t = tt - T
        if t < 0.6 or t > QA2_END - T + 0.5: return
        # 免摔四联: 石头(基线死) / 黏液 / 干草 / 水
        cells = [
            ('石头', tt >= L[4]+0.50, (110,118,140), 'DEAD', (255,95,95)),
            ('黏液块', tt >= SLIME_T, (44,190,120), '0伤', (44,220,130)),
            ('干草块', tt >= HAY_T, (214,168,72), '4伤', (255,180,90)),
            ('水', tt >= WATER_T, (70,150,235), '0伤', (100,190,255)),
        ]
        for j, (name, vis, col, res, rc) in enumerate(cells):
            if not vis: continue
            u = eob2(min(1.0, (tt-(L[4]+0.50 if j==0 else [0,SLIME_T,HAY_T,WATER_T][j]))/0.40))
            if u <= 0.02: continue
            cx_ = AX-210+j*140
            s_ = min(1.0, u)
            w_, h_ = int(104*s_), int(104*s_)
            dl = ImageDraw.Draw(frame)
            dl.rounded_rectangle([cx_-w_//2, 760-h_//2+52, cx_+w_//2, 812+h_//2], radius=10, fill=col+(235,), outline=(240,246,255,180), width=2)
            dl.text((cx_, 742), name, font=f_lab, fill=(200,212,238,255), anchor='mm')
            dl.text((cx_, 895), res, font=f_num, fill=rc+(255,), anchor='mm')
        if tt >= L[6]+1.60:
            draw_tag(frame, AX, 715, '23格摔下来 三件套全活', (44,220,130), scale=0.85)
    else:
        t = tt - T
        if t < 0.6 or t > QA3_END - T + 0.5: return
        # 建楼示意: 塔楼+底部垫块 + 三件套图标行
        u = min(1.0, max(0.0, (tt-(L[7]+0.50))/0.50))
        if u > 0.02:
            n_floor = max(1, int(4*u))
            for fi in range(n_floor):
                fy = 870-fi*45-45
                dl = ImageDraw.Draw(frame)
                dl.rounded_rectangle([AX-160, fy, AX-70, fy+45], radius=5, fill=(150,165,200,200), outline=(220,230,250,220), width=2)
            dl = ImageDraw.Draw(frame)
            dl.rounded_rectangle([AX-160, 872, AX-70, 902], radius=6, fill=(44,190,120,240), outline=(160,255,200,255), width=3)
            dl.text((AX-115, 922), '黏液垫', font=f_lab, fill=(150,240,190,255), anchor='mm')
            if tt >= TOWER_T:
                glow(frame, AX-115, 885, 34, (44,220,130))
        # 三件套图标行
        kits = [('黏液', (44,190,120), L[6]+0.9), ('干草', (214,168,72), L[6]+1.5), ('水', (70,150,235), L[6]+2.1)]
        for j, (name, col, st_) in enumerate(kits):
            if tt < st_: continue
            u2 = eob2(min(1.0, (tt-st_)/0.38))
            if u2 <= 0.02: continue
            cx_ = AX+60+j*105
            s_ = min(1.0, u2)
            w_ = int(62*s_)
            dl = ImageDraw.Draw(frame)
            dl.rounded_rectangle([cx_-w_//2, 800-w_//2+31, cx_+w_//2, 831+w_//2], radius=8, fill=col+(235,), outline=(240,246,255,180), width=2)
            dl.text((cx_, 880), name, font=f_lab, fill=(200,212,238,255), anchor='mm')
        if tt >= L[7]+0.4:
            draw_tag(frame, AX, 740, '落地垫 = 保命垫', (44,220,130), scale=0.85)

# ---------- 字幕条 ----------
def draw_subtitle(frame, tt):
    for (st, du, text, gold) in LINES:
        a, b = st - SUB_IN, st + du + SUB_OUT
        if not (a <= tt < b):
            continue
        u_in = min(1.0, (tt-a)/0.18)
        u_out = min(1.0, max(0.0, (b-tt)/0.15))
        k = min(u_in, u_out)
        if k <= 0.02:
            continue
        f = ImageFont.truetype(F_ZEN, 42)
        tw = ImageDraw.Draw(frame).textlength(text, font=f)
        w = int(tw + 64); h = 74
        g = Image.new('RGBA', (w+20, h+20), (0,0,0,0))
        gd = ImageDraw.Draw(g)
        col = (255,208,100) if gold else (240,246,255)
        oc = (255,208,100) if gold else (110,130,180)
        gd.rounded_rectangle([10,10,10+w,10+h], radius=16, fill=(8,10,20,int(200*k)), outline=oc+(int(255*k),), width=3)
        gd.text((10+w/2, 10+h/2-4), text, font=f, fill=col+(int(255*k),), anchor='mm')
        g2 = g.resize((max(1,int((w+20)*(0.85+0.15*eob2(u_in)))), max(1,int((h+20)*(0.85+0.15*eob2(u_in))))))
        frame.alpha_composite(g2, (int(W/2-g2.size[0]/2), int(965-g2.size[1]/2)))
        return

def paste_card(frame, path, cen, scale=1.0):
    im = Image.open(f'{D}/{path}')
    if abs(scale-1.0) > 0.01:
        im = im.resize((max(1,int(im.size[0]*scale)), max(1,int(im.size[1]*scale))), Image.LANCZOS)
    frame.alpha_composite(im, (int(cen[0]-im.size[0]/2), int(cen[1]-im.size[1]/2)))

# ---------- 底图 & 角色 ----------
print('prep bg/char/sfx ...')
bg = Image.open(BG_PATH).convert('RGB')
bx0,by0,bx1,by1 = 540,385,820,768
pw,ph = bx1-bx0, by1-by0
patch = bg.crop((180,by0,180+pw,by1))
pm = Image.new('L',(pw,ph),0)
ImageDraw.Draw(pm).rounded_rectangle([10,10,pw-10,ph-10],radius=60,fill=255)
pm = pm.filter(ImageFilter.GaussianBlur(22))
bg.paste(patch,(bx0,by0),pm)
seam = bg.crop((bx0-30,by0-30,bx1+30,by1+30)).filter(ImageFilter.GaussianBlur(8))
sm = Image.new('L',(bx1-bx0+60,by1-by0+60),0)
ImageDraw.Draw(sm).rounded_rectangle([20,20,bx1-bx0+40,by1-by0+40],radius=50,fill=255)
sm = sm.filter(ImageFilter.GaussianBlur(18))
bg.paste(seam,(bx0-30,by0-30),sm)
bg = bg.resize((W,int(bg.height*W/bg.width)),Image.LANCZOS)
bg = bg.crop((0,0,W,H)) if bg.height>=H else bg.resize((W,H),Image.LANCZOS)
bg = Image.eval(bg, lambda v: int(v*0.55))
bg.save(f'{TMP}/bg.jpg',quality=92)

CHARS = []
for i in range(1, NKEY+1):
    k = Image.open(f'{KEY}/k{i:04d}.png')
    if k.size != (CH_W, CH_H): k = k.resize((CH_W, CH_H), Image.LANCZOS)
    CHARS.append(k)
def char_frame(fi): return CHARS[(fi-1) % NKEY]

import wave as _w
for name, times in SFX_EV.items():
    for i, ms in enumerate(times):
        globals()[f'sfx_{name}'](f'{TMP}/s_{name}_{i}.wav')
sfx_pad(f'{TMP}/s_pad_0.wav')
print('sfx ready')

def paste_rest(frame, tt):
    gaps = [(0.0, 0.85), (INTRO_END, B1-0.02), (PILL[B1]+1.75, B2-0.02), (PILL[B2]+1.75, B3-0.02), (1000.0, STAMP_T-0.02)]
    for a, b in gaps:
        if a <= tt < b:
            d = ImageDraw.Draw(frame)
            f1 = ImageFont.truetype(F_BLACK, 22)
            d.rounded_rectangle((CH_X, 975, CH_X+228, 1038), radius=32, fill=(14, 17, 40, 235))
            d.text((CH_X+34, 990), 'GLM·待机中', font=f1, fill=(210, 222, 245, 255))
            return

def block_card_state(tt, T):
    sh = SHRINK[T]
    d0 = 1.15 if T == B3 else 0.70   # B3: P2药丸走完再弹
    if not (T+d0-0.10 <= tt < T+sh+0.35): return 0, 0, 0, 0
    if tt < T+sh:
        sq = 1.9*eob2(min(1.0, (tt-(T+d0))/0.35))
        sa = 1.9*eob2(min(1.0, (tt-(T+d0+0.45))/0.35))
        return sq, sa, 0, 0
    u = ease_in(min(1.0, (tt-(T+sh))/0.35))
    return 1.9*(1-u), 1.9*(1-u), u, u

# ---------- 渲染 ----------
PROBE = os.environ.get('PROBE')
FRAMES = [int(x) for x in PROBE.split(',')] if PROBE else range(NF)
print('rendering ...', 'PROBE' if PROBE else 'FULL', 'NF=', NF, 'TAIL0=', TAIL0)
for f in FRAMES:
    if not PROBE and os.path.exists(f'{TMP}/f{f:04d}.jpg'):
        continue
    tt = f/FPS
    frame = Image.open(f'{TMP}/bg.jpg').convert('RGBA')
    frame.alpha_composite(char_frame(round(tt*FPS)), (CH_X, CH_BOT-CH_H))
    paste_rest(frame, tt)
    if 0.7 <= tt < INTRO_END:
        sc = 1.9
        if tt < 1.1: sc = eob2((tt-0.7)/0.4)*1.9
        elif tt > INTRO_END-0.35: sc = 1.9*(1-ease_in((tt-(INTRO_END-0.35))/0.35))
        if sc > 0.03:
            paste_card(frame, 'v49-intro.png', INTRO_CEN, scale=sc)
    for T in (B1, B2, B3):
        idx = [B1, B2, B3].index(T) + 1
        sq, sa, qu, au = block_card_state(tt, T)
        if tt < T+SHRINK[T]:
            if sq > 0.02:
                paste_card(frame, f'v49-Q{idx}.png', Q_ANCHOR, scale=sq)
            if sa > 0.02:
                paste_card(frame, f'v49-A{idx}.png', A_ANCHOR, scale=sa)
        else:
            if qu < 1.0:
                if au > 0.03:
                    paste_card(frame, f'v49-A{idx}.png', A_ANCHOR, scale=1.9*(1-au))
                if qu > 0.03:
                    paste_card(frame, f'v49-Q{idx}.png', Q_ANCHOR, scale=1.9*(1-qu))
        draw_stage(frame, tt, idx, T)
    for T in (B1, B2):
        P = PILL[T]
        if P <= tt < P + PILL_WIN + 0.35:
            u = min(1.0, (tt-P)/0.3)
            fade = 1.0 if tt < P+PILL_WIN else max(0.0, 1.0-(tt-(P+PILL_WIN))/0.3)
            s = eob2(u)*2.3*max(0.01, fade)
            if s > 0.02:
                paste_card(frame, f'v49-P{[B1,B2].index(T)+1}.png', PILL_ANCHOR, scale=s)
    if tt >= TAIL0:
        Lt = tt - TAIL0
        fin = min(1.0, max(0.0, (Lt-0.33)/0.30))
        if fin <= 0:
            frame = Image.new('RGBA', (W, H), (0,0,0,255))
        else:
            frame = Image.open(f'{TMP}/bg.jpg').convert('RGBA')
            frame.alpha_composite(CHARS[833 % NKEY], (CH_X, CH_BOT-CH_H))
            b3 = np.array(frame)
            b3[...,:3] = (b3[...,:3].astype(np.float32)*fin).astype(np.uint8)
            frame = Image.fromarray(b3)
            pop = eob2(min(1.0, (Lt-0.63)/0.30))
            if pop > 0.03:
                draw_terminal(frame, pop, Lt)
        if Lt >= 2.47:
            a4 = np.array(frame)
            killed = 1296 if Lt >= 2.96 else int((Lt-2.47)/0.49*1296)
            for bi in _CRUMBLE[:killed]:
                bx, by = (int(bi) % 48)*40, (int(bi)//48)*40
                a4[by:by+40, bx:bx+40, :3] = 0
            frame = Image.fromarray(a4)
        frame.convert('RGB').save(f'{TMP}/f{f:04d}.jpg', quality=93)
        continue
    if STAMP_T <= tt < TAIL0:
        u = min(1.0, (tt-STAMP_T)/0.35)
        fade = 1.0 if tt < TAIL0-0.5 else max(0.0, 1.0-(tt-(TAIL0-0.5))/0.5)
        paste_card(frame, 'v49-stamp.png', STAMP_CEN, scale=eob2(u)*1.9*max(0.01, fade))
    draw_subtitle(frame, tt)
    fade = min(1.0, tt/0.4) if tt < 0.4 else 1.0
    if fade < 1:
        a2 = np.array(frame); a2[...,:3] = (a2[...,:3].astype(np.float32)*fade).astype(np.uint8)
        frame = Image.fromarray(a2)
    frame.convert('RGB').save(f'{TMP}/f{f:04d}.jpg', quality=93)
    if f % 150 == 0: print(' f', f)

if PROBE:
    xs = sorted(FRAMES)
    thumbs = [Image.open(f'{TMP}/f{x:04d}.jpg').resize((640,360),Image.LANCZOS) for x in xs]
    sheet = Image.new('RGB',(640*2, 360*((len(thumbs)+1)//2)),(8,10,24))
    for i,tv in enumerate(thumbs):
        sheet.paste(tv,((i%2)*640,(i//2)*360))
    sheet.save(f'{D}/_preview_示例.jpg',quality=88)
    print('PROBE SHEET SAVED', xs)
    print('TIMELINE: B1=%.2f B2=%.2f B3=%.2f PILL=%.2f/%.2f STAMP=%.2f TAIL0=%.2f TOTAL=%.2f' % (B1,B2,B3,PILL[B1],PILL[B2],STAMP_T,TAIL0,TOTAL))
    raise SystemExit(0)
else:
    print('encode ...')

import sys as _sys
if _sys.argv[1:2] == ['frames']:
    print('FRAMES DONE'); raise SystemExit(0)
ev=[]
for name,times in SFX_EV.items():
    for i,ms in enumerate(times): ev.append((f's_{name}_{i}',ms,0.75))
ev.append(('s_pad_0', 0, 1.0))
for i,(st,du,_,_) in enumerate(LINES): ev.append((f'lines/l{i+1}', int(st*1000), 1.0))
inputs=' '.join((f'-i {TMP}/{n}.wav' if n.startswith('s_') else f'-i {VL}/{n}.wav') for n,_,_ in ev)
fc=[f'[{i+1}:a]adelay={ms}|{ms},volume={v:.2f}[a{i}]' for i,(n,ms,v) in enumerate(ev)]
mix=''.join(f'[a{i}]' for i in range(len(ev)))
fc.append(f'{mix}amix=inputs={len(ev)}:normalize=0,alimiter=limit=0.9[aout]')
OUT=f'{D}/视频-示例-摔伤梯度.mp4'
cmd=(f'ffmpeg -y -v error -nostdin -framerate {FPS} -i {TMP}/f%04d.jpg {inputs} '
     f'-filter_complex "{";".join(fc)}" -map 0:v -map "[aout]" '
     f'-c:v libx264 -preset medium -crf 17 -pix_fmt yuv420p -movflags +faststart '
     f'-c:a aac -b:a 160k -t {TOTAL} "{OUT}"')
r=subprocess.run(cmd,shell=True,capture_output=True,text=True)
print('rc=',r.returncode)
if r.returncode: print(r.stderr[-800:])
else: print(f'DONE {os.path.getsize(OUT)/1e6:.1f}MB TOTAL={TOTAL:.1f}s')
