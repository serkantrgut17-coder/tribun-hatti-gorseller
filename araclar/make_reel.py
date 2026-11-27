"""Tribün Hattı reel üretici: posts.json'daki bir posttan 1080x1920, ~9 sn MP4 (özgün, kodla üretilmiş müzikli).
Kullanım: python3 make_reel.py posts.json <index 0-2> cikti.mp4
"""
import json, sys, os, glob, subprocess, math
from PIL import Image, ImageDraw, ImageFont

W, H, FPS, DUR = 1080, 1920, 30, 9.0
_a = glob.glob("/usr/share/fonts/truetype/google-fonts/ofl/anton/*.ttf")
ANTON = _a[0] if _a else "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
def _f(name, fb="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"):
    p = "/usr/share/fonts/opentype/inter/" + name
    return p if os.path.exists(p) else fb
IB, IM, IX = _f("Inter-Bold.otf"), _f("Inter-Medium.otf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"), _f("Inter-ExtraBold.otf")
BRAND, HANDLE = "TRİBÜN HATTI", "@tribun.hatti"
RED = (225, 6, 0)


def hex2rgb(h):
    h = h.lstrip("#"); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def tr_upper(t):
    return t.replace("i", "İ").replace("ı", "I").upper()


def wrap(d, text, font, mw):
    out, cur = [], ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if d.textlength(t, font=font) <= mw: cur = t
        else:
            if cur: out.append(cur)
            cur = w
    if cur: out.append(cur)
    return out


def ease(t):
    t = max(0.0, min(1.0, t)); return 1 - (1 - t) ** 3


def build_bg(c1, c2):
    bg = Image.new("RGB", (W, H)); d = ImageDraw.Draw(bg)
    for y in range(H):
        t = y / H
        d.line([(0, y), (W, y)], fill=tuple(int(c1[i] * (1 - t * 0.6) + 8 * t * 0.6) for i in range(3)))
    for k in range(6):  # tribün basamakları
        y = 1640 + k * 34; w = 600 + k * 90
        d.rounded_rectangle([W / 2 - w / 2, y, W / 2 + w / 2, y + 14], radius=7,
                            fill=tuple(min(255, c + 22 + k * 7) for c in c1))
    d.rectangle([0, 0, W, 150], fill=(10, 10, 12))
    fb = ImageFont.truetype(ANTON, 76); d.text((60, 30), BRAND, font=fb, fill="white")
    bw = d.textlength(BRAND, font=fb); d.ellipse([60 + bw + 20, 62, 60 + bw + 48, 90], fill=RED)
    fh = ImageFont.truetype(IM, 34); d.text((W - 60 - d.textlength(HANDLE, font=fh), 58), HANDLE, font=fh, fill=(190, 190, 190))
    return bg


def render(p, out, music):
    c1, c2 = hex2rgb(p.get("renk1", "#0b0f1a")), hex2rgb(p.get("renk2", "#e10600"))
    bg = build_bg(c1, c2)
    probe = ImageDraw.Draw(bg)
    # başlık
    size = 170
    while size > 80:
        ft = ImageFont.truetype(ANTON, size)
        tl = wrap(probe, tr_upper(p["baslik"]), ft, W - 120)
        if len(tl) * size * 1.2 <= 760: break
        size -= 6
    lh = int(size * 1.2)
    fo = ImageFont.truetype(IM, 44); ol = wrap(probe, p["ozet"], fo, W - 200)
    fbadge = ImageFont.truetype(IX, 46); tag = tr_upper(p.get("etiket", "SON DAKİKA"))
    tw = probe.textlength(tag, font=fbadge)
    title_y = 400; box_y = title_y + len(tl) * lh + 140
    frames = int(DUR * FPS)
    proc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                             "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                             "-i", music,
                             "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
                             "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    for i in range(frames):
        t = i / FPS
        img = bg.copy(); d = ImageDraw.Draw(img)
        # rozet (nabız)
        a = ease(t / 0.4); pulse = 1 + 0.04 * math.sin(t * 6) if t > 0.5 else 1
        bx = 60 - (1 - a) * 400
        h2 = 82 * pulse
        d.rounded_rectangle([bx, 250, bx + tw + 64, 250 + h2], radius=14, fill=RED)
        d.text((bx + 32, 260), tag, font=fbadge, fill="white")
        # başlık satırları sırayla kayarak gelir
        for k, ln in enumerate(tl):
            e = ease((t - 0.35 - k * 0.25) / 0.45)
            if e <= 0: continue
            x = 60 + (1 - e) * 700
            layer = Image.new("RGBA", (W, lh + 40), (0, 0, 0, 0))
            ImageDraw.Draw(layer).text((0, 0), ln, font=ft, fill=(255, 255, 255, int(255 * e)))
            img.paste(layer, (int(x), title_y + k * lh), layer)
        # çapraz şerit
        e = ease((t - 0.35 - len(tl) * 0.25) / 0.5)
        if e > 0:
            yb = title_y + len(tl) * lh + 30
            d.polygon([(0, yb + 60), (W * e, yb + 60 - 90 * e), (W * e, yb + 100 - 90 * e), (0, yb + 100)], fill=c2)
        # özet kutusu
        e = ease((t - 1.6 - len(tl) * 0.25) / 0.5)
        if e > 0:
            oy = box_y + (1 - e) * 120
            layer = Image.new("RGBA", (W, 80 + len(ol) * 62), (0, 0, 0, 0)); ld = ImageDraw.Draw(layer)
            ld.rounded_rectangle([60, 0, W - 60, 60 + len(ol) * 62], radius=26, fill=(255, 255, 255, int(255 * e)))
            for j, ln in enumerate(ol):
                ld.text((100, 30 + j * 62), ln, font=fo, fill=(20, 20, 24, int(255 * e)))
            img.paste(layer, (0, int(oy)), layer)
        # alt çağrı
        e = ease((t - 4.5) / 0.5)
        if e > 0:
            fs = ImageFont.truetype(IB, 38); msg = "Detaylar açıklamada  •  Takip et, ilk sen öğren"
            d.text(((W - d.textlength(msg, font=fs)) / 2, 1560), msg, font=fs, fill=(int(220 * e),) * 3)
        # ilerleme çubuğu
        d.rectangle([0, H - 12, W * (t / DUR), H], fill=RED)
        proc.stdin.write(img.tobytes())
    proc.stdin.close(); proc.wait()
    return proc.returncode


if __name__ == "__main__":
    posts = json.load(open(sys.argv[1], encoding="utf-8"))
    idx = int(sys.argv[2])
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import make_music, tempfile, datetime
    var = (datetime.date.today().toordinal() + idx) % 3  # her gün/her reel farklı varyant
    wav = os.path.join(tempfile.gettempdir(), f"tribun_muzik_{idx}.wav")
    make_music.make(wav, DUR, var)
    sys.exit(render(posts[idx], sys.argv[3], wav))
