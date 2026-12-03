from functools import lru_cache
from io import BytesIO
import os
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
import qrcode


@lru_cache(maxsize=24)
def font(size, serif=False):
    candidates = [os.environ.get('BOX_FONT'),
                  '/System/Library/Fonts/Supplemental/Songti.ttc' if serif else None,
                  '/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc' if serif else None,
                  '/System/Library/Fonts/STHeiti Light.ttc',
                  '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc',
                  'C:/Windows/Fonts/msyh.ttc']
    for path in candidates:
        if path and Path(path).is_file():
            return ImageFont.truetype(path, size)
    raise RuntimeError('请安装中文字体，或将 BOX_FONT 指向中文字体文件。')


def lines(text, face, width):
    result = ['']
    for char in ' '.join(text.splitlines()):
        if face.getlength(result[-1] + char) > width:
            result.append('')
        result[-1] += char
    return result


def make_poster(box, link):
    paper, ink, muted, rule, accent = '#F5F5EF', '#202B29', '#495652', '#C9D1CA', '#304944'
    image = Image.new('RGB', (1080,1440),paper)
    draw = ImageDraw.Draw(image)
    draw.rectangle((40,40,1040,1400),outline=rule,width=3)
    draw.text((96,88),'匿 名 提 问 箱',fill=muted,font=font(28))
    draw.line((96,158,984,158),fill=rule,width=3)
    y = 202
    title_font = font(64, True)
    for text in lines(box['title'], title_font, 888):
        draw.text((96,y),text,fill=ink,font=title_font)
        y += 80
    for text in lines('箱主 · ' + box['owner'], font(32), 888):
        draw.text((96,y+8),text,fill=muted,font=font(32))
        y += 48
    for text in lines(box['intro'], font(30), 888):
        draw.text((96,y+32),text,fill=muted,font=font(30))
        y += 44
    qr = qrcode.QRCode(border=4,box_size=12,error_correction=qrcode.constants.ERROR_CORRECT_M)
    qr.add_data(link)
    qr.make(fit=True)
    img = qr.make_image(fill_color=ink,back_color=paper).convert('RGB')
    modules = qr.modules_count + 8
    edge = (456 // modules) * modules
    img = img.resize((edge,edge),Image.Resampling.NEAREST)
    left, top = (1080-edge)//2, 989-edge//2
    image.paste(img,(left,top))
    draw.rectangle((left-2,top-2,left+edge+1,top+edge+1),outline=rule,width=2)
    draw.line((96,1268,984,1268),fill=rule,width=3)
    draw.text((540,1314),'长按识别二维码，匿名问我一个问题',anchor='mt',fill=accent,font=font(32))
    file = BytesIO()
    image.save(file,'PNG')
    file.seek(0)
    return file
