"""Lay out the FreeCAD views and place the support numbers in the top view."""

import json
from pathlib import Path
import sys

from PIL import Image, ImageDraw, ImageFont


FONT = '/System/Library/Fonts/Hiragino Sans GB.ttc'
INK = '#183739'
MUTED = '#486568'
TEAL = '#125953'


def draw_sheet(run):
    sites = json.loads((run / 'inputs' / 'sites.json').read_text())['sites']
    projection = json.loads((run / 'top-view.json').read_text())
    sheet = Image.new('RGB', (2112, 1248), '#f1f4f2')
    drawing = ImageDraw.Draw(sheet)

    def text(position, words, size, color=INK, bold=False, anchor='la'):
        font = ImageFont.truetype(FONT, size, index=int(bold))
        drawing.text(position, words, fill=color, font=font, anchor=anchor)

    def paste_view(name, crop, position, width):
        view = Image.open(run / f'{name}-预览.png').convert('RGB').crop(crop)
        scale = width / view.width
        view = view.resize((width, round(view.height * scale)), Image.Resampling.LANCZOS)
        sheet.paste(view, position)
        return scale

    text((64, 54), '造景石与珊瑚支架', 58, bold=True)
    dimensions = ' × '.join(map(str, projection['stone_size_mm']))
    text((68, 138), f'爪哇石 {dimensions} mm    ／    {len(sites)} 个支架', 29, MUTED)
    for box in [(64, 210, 1392, 1146), (1422, 210, 2048, 665), (1422, 690, 2048, 1146)]:
        drawing.rounded_rectangle(box, radius=18, fill='#fcfcfc', outline='#dce5e2', width=2)
    text((100, 235), '俯视', 31, bold=True)
    text((1453, 235), '正视', 31, bold=True)
    text((1453, 714), '左视', 31, bold=True)

    top_crop = (78, 127, 1201, 833)
    top_position = (86, 305)
    scale = paste_view('俯视', top_crop, top_position, 1284)
    paste_view('正视', (78, 89, 1201, 873), (1451, 271), 565)
    paste_view('左视', (289, 89, 992, 873), (1569, 754), 332)
    text((615, 282), '后玻璃', 25, MUTED, anchor='mm')
    text((615, 1135), '前玻璃', 25, MUTED, anchor='ms')
    text((1255, 710), '右侧背包', 23, MUTED, anchor='mm')
    text((1564, 1129), '后', 22, MUTED, anchor='ms')
    text((1914, 1129), '前', 22, MUTED, anchor='ms')

    with Image.open(run / '俯视-预览.png') as view:
        image_width, image_height = view.size
    camera_x, camera_y = projection['camera_xy']
    origin_x, origin_y = projection['stone_origin_xy']
    pixels_per_mm = image_height / projection['height_mm']
    for site in sites:
        pixel_x = image_width / 2 + (site['x'] + origin_x - camera_x) * pixels_per_mm
        pixel_y = image_height / 2 - (site['y'] + origin_y - camera_y) * pixels_per_mm
        x = top_position[0] + (pixel_x - top_crop[0]) * scale
        y = top_position[1] + (pixel_y - top_crop[1]) * scale
        radius = 19
        drawing.ellipse((x-radius, y-radius, x+radius, y+radius), fill=TEAL, outline='white', width=2)
        text((x, y+1), str(site['id']), 21, 'white', bold=True, anchor='mm')

    text((65, 1192), '支架中心按商家视频估算 · 缸内摆位沿用方案预留坐标', 24, MUTED)
    sheet.save(run / '造景石与珊瑚支架.png', optimize=True)


if __name__ == '__main__':
    draw_sheet(Path(sys.argv[1]))
