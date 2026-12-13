# -*- coding: utf-8 -*-
# 【示例】卡片生成器 —— 账本 No.047《摔伤梯度+免摔三件套》真实生产脚本
# 用法: 把 main 路径指向你的工作目录, python3 gen_cards_示例.py 即产 10 张卡片 PNG
# 结构: make() 一张卡一个调用; 改文字只改 10 个 make(...) 调用; 版式常量集中在文件头
# 注意: ✓✗ 等字形部分中文字体缺失会变方框, 统一用 √ ×
from PIL import Image, ImageDraw, ImageFont

D = os.environ.get('VIDEO_DIR', './')  # 工作目录(卡片输出到这里)
import os
F_BLACK = '/usr/share/fonts/truetype/noto-serif-sc/NotoSerifSC-Black.ttf'
F_ZEN   = '/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc'
FILL = (16, 22, 58, 242)
LINE = (90, 150, 255, 255)
TXT  = (240, 246, 255, 255)
SUB  = (150, 180, 230, 255)
GOLD = (255, 208, 100, 255)
RED  = (255, 95, 95, 255)
GRN  = (44, 220, 130, 255)

def tail(d, x, y, direction):
    if direction == 'down':
        d.polygon([(x-26, y-2), (x+26, y-2), (x, y+30)], fill=FILL)
    else:
        d.polygon([(x-26, y+2), (x+26, y+2), (x, y-30)], fill=FILL)

def make(path, w, h, main, sub, tail_dir=None, sub_color=SUB, accent=None, outline=None, msize=44):
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([3, 3, w-4, h-4], radius=34, fill=FILL, outline=(outline or LINE), width=3)
    if tail_dir:
        tail(d, 90, 20 if tail_dir == 'down' else h-20, tail_dir)
    f1 = ImageFont.truetype(F_BLACK, msize)
    f2 = ImageFont.truetype(F_ZEN, 22)
    d.text((w//2, 52), main, font=f1, fill=(accent or TXT), anchor='mm')
    d.text((w//2, 108), sub, font=f2, fill=sub_color, anchor='mm')
    if accent:
        d.rounded_rectangle([w//2-30, 140, w//2+30, 152], radius=6, fill=accent)
    im.save(f'{D}/{path}')
    return im

make('v49-Q1.png', 600, 190, '摔多高会掉血?', '实测梯度 3~23格', 'down')
make('v49-A1.png', 600, 208, '摔伤 = 格数-3', '3格0伤 10格7伤', 'up', accent=RED)
make('v49-Q2.png', 600, 190, '摔23格会死吗?', '满血20直接死', 'down')
make('v49-A2.png', 600, 208, '免摔三件套', '黏液0伤 草4伤 水0伤', 'up', accent=GRN)
make('v49-Q3.png', 600, 190, '高空怎么保命?', '底下垫对方块', 'down')
make('v49-A3.png', 600, 208, '三选一必垫一样', '黏液 干草 水', 'up', accent=GRN)
for p, t_ in [('v49-P1.png', '23格死线'),
              ('v49-P2.png', '垫块免摔')]:
    im = Image.new('RGBA', (460, 84), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([2, 2, 457, 81], radius=40, fill=FILL, outline=LINE, width=3)
    d.ellipse([16, 30, 46, 60], fill=(44, 190, 120, 255))
    dt = ImageDraw.Draw(im)
    dt.text((28, 36), 'Q', font=ImageFont.truetype(F_BLACK, 18), fill=(10, 40, 24, 255))
    f3 = ImageFont.truetype(F_ZEN, 30)
    d.text((64, 27), t_, font=f3, fill=TXT)
    im.save(f'{D}/{p}')
make('v49-intro.png', 600, 190, 'GLM · 账本第四十七单', '摔落 · 梯度 · 免摔', None, sub_color=GOLD, msize=40)
im = make('v49-stamp.png', 600, 190, '已实测 ✓ 账本 No.047', '摔23格死 垫块免伤', None, sub_color=SUB, msize=40)
d = ImageDraw.Draw(im)
d.rounded_rectangle([3, 3, 596, 186], radius=34, outline=GRN, width=4)
print('v49 cards done')
