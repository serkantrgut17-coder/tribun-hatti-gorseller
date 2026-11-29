"""Tribün Hattı GÜNÜN İSTATİSTİKLERİ reeli: önceki günün Süper Lig + Premier Lig maçları, 1080x1920 MP4.
Kullanım: python3 make_stats_reel.py istatistik.json cikti.mp4
"""
import json, sys, os, subprocess, tempfile
from PIL import Image, ImageDraw, ImageFont
from make_reel import ANTON, IB, IM, IX, BRAND, HANDLE, RED, hex2rgb, tr_upper, ease

W, H, FPS = 1080, 1920, 30
SCENE = 6.5   # her lig sahnesi
FINAL = 3.5   # günün istatistiği


def F(p, s): return ImageFont.truetype(p, s)


def fit(d, text, path, start, maxw):
    s = start
    while s > 24 and d.textlength(text, font=F(path, s)) > maxw: s -= 2
    return F(path, s)


def base():
    bg = Image.new("RGB", (W, H)); d = ImageDraw.Draw(bg)
    c1 = (11, 15, 26)
    for y in range(H):
        t = y / H; d.line([(0, y), (W, y)], fill=tuple(int(c1[i] * (1 - t * 0.5) + 4 * t * 0.5) for i in range(3)))
    for k in range(5):
        y = 1760 + k * 30; w = 600 + k * 90
        d.rounded_rectangle([W / 2 - w / 2, y, W / 2 + w / 2, y + 12], radius=6, fill=(28, 34, 52))
    d.rectangle([0, 0, W, 150], fill=(10, 10, 12))
    fb = F(ANTON, 76); d.text((60, 30), BRAND, font=fb, fill="white")
    bw = d.textlength(BRAND, font=fb); d.ellipse([60 + bw + 20, 62, 60 + bw + 48, 90], fill=RED)
    fh = F(IM, 34); d.text((W - 60 - d.textlength(HANDLE, font=fh), 58), HANDLE, font=fh, fill=(190, 190, 190))
    return bg


def layer_paste(img, lay, x, y, a):
    if a < 1:
        al = lay.getchannel("A").point(lambda v: int(v * a)); lay = lay.copy(); lay.putalpha(al)
    img.paste(lay, (int(x), int(y)), lay)


def match_card(m, col, stats):
    stats = stats and all(k in m for k in ("top", "sut", "isabet"))
    h = 300 if stats else 200
    lay = Image.new("RGBA", (W - 120, h), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.rounded_rectangle([0, 0, W - 121, h - 1], radius=24, fill=(255, 255, 255, 245))
    d.rectangle([0, 20, 10, h - 20], fill=col + (255,))
    ft = F(IX, 40)
    ev = fit(d, m["ev"], IX, 42, 330); dep = fit(d, m["dep"], IX, 42, 330)
    d.text((40, 36), m["ev"], font=ev, fill=(20, 20, 24))
    d.text((W - 160 - d.textlength(m["dep"], font=dep), 36), m["dep"], font=dep, fill=(20, 20, 24))
    fs = F(ANTON, 96); sk = m["skor"].replace("-", " - ")
    sw = d.textlength(sk, font=fs); cx = (W - 120) / 2
    d.rounded_rectangle([cx - sw / 2 - 22, 18, cx + sw / 2 + 22, 132], radius=18, fill=(15, 15, 20))
    d.text((cx - sw / 2, 14), sk, font=fs, fill="white")
    if m.get("not"):
        fn = F(IM, 32); d.text((cx - d.textlength(m["not"], font=fn) / 2, 146), m["not"], font=fn, fill=(90, 90, 98))
    if stats:
        fl = F(IB, 28); fv = F(IX, 32)
        rows = [("Topla oynama", m["top"], "%"), ("Şut", m["sut"], ""), ("İsabetli şut", m["isabet"], "")]
        y = 150
        for lbl, (a, b), suf in rows:
            d.text((40, y), f"{a}{suf}", font=fv, fill=(20, 20, 24))
            bt = f"{b}{suf}"; d.text((W - 160 - d.textlength(bt, font=fv), y), bt, font=fv, fill=(20, 20, 24))
            d.text((cx - d.textlength(lbl, font=fl) / 2, y + 2), lbl, font=fl, fill=(110, 110, 118))
            # çubuk
            bx0, bx1 = 140, W - 260; tot = max(a + b, 1); mid = bx0 + (bx1 - bx0) * a / tot
            y2 = y + 40
            d.rounded_rectangle([bx0, y2, bx1, y2 + 6], radius=3, fill=(220, 220, 226))
            d.rounded_rectangle([bx0, y2, mid, y2 + 6], radius=3, fill=col)
            y += 48
    return lay


def render(data, out, music, dur):
    bg = base()
    ligler = data["ligler"]
    cards = []
    for lg in ligler:
        col = hex2rgb(lg["renk"]); stats = any("top" in m for m in lg["maclar"])
        cards.append([match_card(m, col, stats) for m in lg["maclar"]])
    proc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                             "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", music,
                             "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
                             "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out],
                            stdin=subprocess.PIPE)
    fbadge = F(IX, 44); fl = F(ANTON, 110)
    for i in range(int(dur * FPS)):
        t = i / FPS; img = bg.copy(); d = ImageDraw.Draw(img)
        tag = data.get("etiket") or f"DÜNÜN MAÇLARI • {tr_upper(data['tarih'])}"
        tw = d.textlength(tag, font=fbadge)
        d.rounded_rectangle([60, 190, 60 + tw + 64, 270], radius=14, fill=RED); d.text((92, 202), tag, font=fbadge, fill="white")
        si = int(t // SCENE)
        if si < len(ligler):
            lt = t - si * SCENE; lg = ligler[si]; col = hex2rgb(lg["renk"])
            out_a = 1 - ease((lt - (SCENE - 0.35)) / 0.35)
            e = ease(lt / 0.4)
            name = tr_upper(lg["ad"])
            lay = Image.new("RGBA", (W, 150), (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
            ld.text((60, 0), name, font=fl, fill=(255, 255, 255, 255))
            nw = ld.textlength(name, font=fl); ld.rectangle([60, 132, 60 + nw, 144], fill=col + (255,))
            layer_paste(img, lay, -(1 - e) * 600, 300, out_a)
            y = 480
            for k, c in enumerate(cards[si]):
                ce = ease((lt - 0.5 - k * 0.45) / 0.45)
                if ce > 0: layer_paste(img, c, 60 + (1 - ce) * 900, y, out_a)
                y += c.height + 28
        else:
            lt = t - len(ligler) * SCENE; e = ease(lt / 0.5)
            lay = Image.new("RGBA", (W, 700), (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
            ld.rounded_rectangle([60, 0, W - 60, 440], radius=30, fill=(255, 210, 0, 255))
            ld.text((110, 50), "GÜNÜN İSTATİSTİĞİ", font=F(IX, 46), fill=(20, 20, 24))
            yy = 150
            for ln in data["gunun_istatistigi"]:
                f = fit(ld, ln, ANTON, 96, W - 220)
                ld.text((110, yy), ln, font=f, fill=(20, 20, 24)); yy += int(f.size * 1.4)
            layer_paste(img, lay, 0, 520 + (1 - e) * 150, e)
            ce = ease((lt - 0.9) / 0.5)
            if ce > 0:
                msg = "Dünün en iyi maçı hangisiydi? Yorumlara yaz"; fs = F(IB, 38)
                lay2 = Image.new("RGBA", (W, 60), (0, 0, 0, 0)); ImageDraw.Draw(lay2).text(((W - d.textlength(msg, font=fs)) / 2, 0), msg, font=fs, fill=(230, 230, 230, 255))
                layer_paste(img, lay2, 0, 1020, ce)
        d = ImageDraw.Draw(img); d.rectangle([0, H - 12, W * (t / dur), H], fill=RED)
        proc.stdin.write(img.tobytes())
    proc.stdin.close(); proc.wait(); return proc.returncode


if __name__ == "__main__":
    data = json.load(open(sys.argv[1], encoding="utf-8"))
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import make_music
    dur = len(data["ligler"]) * SCENE + FINAL
    wav = os.path.join(tempfile.gettempdir(), "tribun_ist.wav"); make_music.make(wav, dur, 2)
    sys.exit(render(data, sys.argv[2], wav, dur))
