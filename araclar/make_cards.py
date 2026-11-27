"""Son Düdük - Instagram haber kartı üretici (1080x1350).
Kullanım: python3 make_cards.py posts.json cikti_klasoru
posts.json: [{"etiket":"SON DAKİKA","baslik":"...","ozet":"...","renk1":"#000000","renk2":"#ffffff","dosya":"post1.png"}]
"""
import json, sys, os, glob
from PIL import Image, ImageDraw, ImageFont

W, H = 1080, 1350
ANTON = glob.glob("/usr/share/fonts/truetype/google-fonts/ofl/anton/*.ttf")[0]
INTER_B = "/usr/share/fonts/opentype/inter/Inter-Bold.otf"
INTER_M = "/usr/share/fonts/opentype/inter/Inter-Medium.otf"
INTER_X = "/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf"
BRAND = os.environ.get("BRAND", "TRİBÜN HATTI")
HANDLE = os.environ.get("HANDLE", "@tribun.hatti")


def hex2rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def tr_upper(t):
    return t.replace("i", "İ").replace("ı", "I").upper()


def wrap(draw, text, font, max_w):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if draw.textlength(t, font=font) <= max_w:
            cur = t
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def fit_title(draw, text, max_w, max_h):
    for size in range(150, 60, -4):
        f = ImageFont.truetype(ANTON, size)
        lines = wrap(draw, text, f, max_w)
        lh = int(size * 1.2)
        if len(lines) * lh <= max_h:
            return f, lines, lh
    f = ImageFont.truetype(ANTON, 60)
    return f, wrap(draw, text, f, max_w), 65


def card(p, out):
    c1, c2 = hex2rgb(p.get("renk1", "#0b0f1a")), hex2rgb(p.get("renk2", "#e10600"))
    img = Image.new("RGB", (W, H), (12, 14, 20))
    d = ImageDraw.Draw(img)
    # dikey gradyan arka plan
    for y in range(H):
        t = y / H
        col = tuple(int(c1[i] * (1 - t * 0.55) + 8 * t * 0.55) for i in range(3))
        d.line([(0, y), (W, y)], fill=col)
    # çapraz vurgu şeridi
    d.polygon([(0, 930), (W, 820), (W, 860), (0, 970)], fill=c2)
    # üst bar
    d.rectangle([0, 0, W, 120], fill=(10, 10, 12))
    fb = ImageFont.truetype(ANTON, 64)
    d.text((60, 22), BRAND, font=fb, fill=(255, 255, 255))
    bw = d.textlength(BRAND, font=fb)
    d.ellipse([60 + bw + 18, 50, 60 + bw + 42, 74], fill=(225, 6, 0))
    fh = ImageFont.truetype(INTER_M, 30)
    d.text((W - 60 - d.textlength(HANDLE, font=fh), 46), HANDLE, font=fh, fill=(190, 190, 190))
    # etiket rozeti
    ft = ImageFont.truetype(INTER_X, 38)
    tag = tr_upper(p.get("etiket", "SON DAKİKA"))
    tw = d.textlength(tag, font=ft)
    d.rounded_rectangle([60, 190, 60 + tw + 56, 258], radius=12, fill=(225, 6, 0))
    d.text((88, 199), tag, font=ft, fill=(255, 255, 255))
    # başlık
    f, lines, lh = fit_title(d, tr_upper(p["baslik"]), W - 120, 520)
    y = 300
    for ln in lines:
        d.text((60, y), ln, font=f, fill=(255, 255, 255))
        y += lh
    # özet kutusu
    fo = ImageFont.truetype(INTER_M, 38)
    olines = wrap(d, p["ozet"], fo, W - 180)
    box_top = 1010
    d.rounded_rectangle([60, box_top, W - 60, box_top + 60 + len(olines) * 52], radius=22, fill=(255, 255, 255))
    yy = box_top + 30
    for ln in olines:
        d.text((90, yy), ln, font=fo, fill=(20, 20, 24))
        yy += 52
    # alt bilgi
    fs = ImageFont.truetype(INTER_B, 26)
    foot = p.get("alt", "Detaylar açıklamada  •  Takip et, ilk sen öğren")
    d.text((60, H - 70), foot, font=fs, fill=(200, 200, 200))
    img.convert("RGB").save(out, "JPEG", quality=92)


if __name__ == "__main__":
    posts = json.load(open(sys.argv[1], encoding="utf-8"))
    outdir = sys.argv[2]
    os.makedirs(outdir, exist_ok=True)
    for i, p in enumerate(posts, 1):
        path = os.path.join(outdir, p.get("dosya", f"post{i}.png"))
        card(p, path)
        print(path)
