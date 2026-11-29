"""Tribün Hattı ek reel türleri.
  python3 make_extra_reels.py tahmin tahmin.json cikti.mp4   -> "Kim kazanır?" reeli
  python3 make_extra_reels.py quiz quiz.json cikti.mp4       -> "Bil bakalım kim?" reeli
"""
import json, sys, os, subprocess, tempfile, math
from PIL import Image, ImageDraw, ImageFont
from make_reel import ANTON, IB, IM, IX, BRAND, HANDLE, RED, hex2rgb, ease

W, H, FPS = 1080, 1920, 30
YELLOW = (255, 210, 0)


def F(p, s): return ImageFont.truetype(p, s)


def fit(d, text, path, start, maxw):
    s = start
    while s > 24 and d.textlength(text, font=F(path, s)) > maxw: s -= 2
    return F(path, s)


def base(c1=(11, 15, 26), stairs=True):
    bg = Image.new("RGB", (W, H)); d = ImageDraw.Draw(bg)
    for y in range(H):
        t = y / H; d.line([(0, y), (W, y)], fill=tuple(int(c1[i] * (1 - t * 0.5) + 4 * t * 0.5) for i in range(3)))
    for k in range(5 if stairs else 0):
        y = 1760 + k * 30; w = 600 + k * 90
        d.rounded_rectangle([W / 2 - w / 2, y, W / 2 + w / 2, y + 12], radius=6, fill=tuple(min(255, c + 20) for c in c1))
    d.rectangle([0, 0, W, 150], fill=(10, 10, 12))
    fb = F(ANTON, 76); d.text((60, 30), BRAND, font=fb, fill="white")
    bw = d.textlength(BRAND, font=fb); d.ellipse([60 + bw + 20, 62, 60 + bw + 48, 90], fill=RED)
    fh = F(IM, 34); d.text((W - 60 - d.textlength(HANDLE, font=fh), 58), HANDLE, font=fh, fill=(190, 190, 190))
    return bg


def paste(img, lay, x, y, a=1.0):
    if a <= 0: return
    if a < 1:
        lay = lay.copy(); lay.putalpha(lay.getchannel("A").point(lambda v: int(v * a)))
    img.paste(lay, (int(x), int(y)), lay)


def text_layer(text, font, fill, w=W, h=None):
    h = h or int(font.size * 1.4)
    lay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(lay).text((0, 0), text, font=font, fill=fill + (255,))
    return lay


def badge(d, text, y=190, fill=RED):
    f = F(IX, 44); tw = d.textlength(text, font=f)
    d.rounded_rectangle([60, y, 60 + tw + 64, y + 80], radius=14, fill=fill); d.text((92, y + 12), text, font=f, fill="white")


def encoder(out, music):
    return subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                             "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", music,
                             "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
                             "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out],
                            stdin=subprocess.PIPE)


# ---------------- KİM KAZANIR? ----------------
def tahmin_card(m, p):
    """p: 0..1 çubuk doluluğu"""
    lay = Image.new("RGBA", (W - 120, 250), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.rounded_rectangle([0, 0, W - 121, 249], radius=24, fill=(255, 255, 255, 245))
    fe = fit(d, m["ev"], IX, 44, 360); fd = fit(d, m["dep"], IX, 44, 360)
    d.text((36, 26), m["ev"], font=fe, fill=(20, 20, 24))
    d.text((W - 156 - d.textlength(m["dep"], font=fd), 26), m["dep"], font=fd, fill=(20, 20, 24))
    fsaat = F(IB, 30); cx = (W - 120) / 2
    d.text((cx - d.textlength(m["saat"], font=fsaat) / 2, 36), m["saat"], font=fsaat, fill=(120, 120, 128))
    e, x, dp = m["ihtimal"]  # ev, beraberlik, deplasman (%)
    bx0, bx1, by = 36, W - 156, 110
    tot = e + x + dp; L = (bx1 - bx0)
    cols = [hex2rgb(m.get("ev_renk", "#e10600")), (150, 150, 158), hex2rgb(m.get("dep_renk", "#1f6feb"))]
    xs = bx0
    for val, col in zip((e, x, dp), cols):
        wv = L * val / tot * p
        if wv > 2: d.rectangle([xs, by, xs + wv, by + 56], fill=col)
        xs += L * val / tot
    d.rounded_rectangle([bx0, by, bx1, by + 56], radius=12, outline=(255, 255, 255), width=4)
    fv = F(IX, 34); fl = F(IM, 26)
    if p > 0.6:
        labels = [(f"%{round(e)}", "Ev sahibi", bx0, "l"), (f"%{round(x)}", "Beraberlik", (bx0 + bx1) / 2, "c"), (f"%{round(dp)}", "Deplasman", bx1, "r")]
        for v, lbl, px, al in labels:
            for txt, f, yy, col in ((v, fv, 180, (20, 20, 24)), (lbl, fl, 214, (120, 120, 128))):
                tw = d.textlength(txt, font=f)
                xx = px if al == "l" else (px - tw / 2 if al == "c" else px - tw)
                d.text((xx, yy - 8), txt, font=f, fill=col)
    return lay


def render_tahmin(data, out, music, dur):
    bg = base(stairs=False); n = len(data["maclar"])
    proc = encoder(out, music)
    ftitle = F(ANTON, 118)
    for i in range(int(dur * FPS)):
        t = i / FPS; img = bg.copy(); d = ImageDraw.Draw(img)
        badge(d, data["etiket"])
        # başlık
        for k, ln in enumerate(data["baslik"]):
            e = ease((t - 0.2 - k * 0.2) / 0.45)
            paste(img, text_layer(ln, ftitle, (255, 255, 255) if k == 0 else YELLOW), 60 - (1 - e) * 700, 300 + k * 130, e)
        y = 610
        for k, m in enumerate(data["maclar"]):
            ce = ease((t - 1.0 - k * 0.5) / 0.45)
            if ce > 0:
                p = ease((t - 1.3 - k * 0.5) / 1.0)
                paste(img, tahmin_card(m, p), 60 + (1 - ce) * 900, y, ce)
            y += 264
        ce = ease((t - (1.6 + n * 0.5 + 2.0)) / 0.5)
        if ce > 0:
            fs = F(IX, 44); msg = data["soru"]; tw = d.textlength(msg, font=fs)
            lay = Image.new("RGBA", (W, 110), (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
            ld.rounded_rectangle([(W - tw) / 2 - 36, 0, (W + tw) / 2 + 36, 96], radius=48, fill=YELLOW + (255,))
            ld.text(((W - tw) / 2, 20), msg, font=fs, fill=(20, 20, 24))
            paste(img, lay, 0, y + 6 + (1 - ce) * 60, ce)
        fk = F(IM, 26); kay = data.get("kaynak", "")
        d.text(((W - d.textlength(kay, font=fk)) / 2, 1850), kay, font=fk, fill=(130, 130, 140))
        d.rectangle([0, H - 12, W * (t / dur), H], fill=RED)
        proc.stdin.write(img.tobytes())
    proc.stdin.close(); proc.wait(); return proc.returncode


# ---------------- BİL BAKALIM KİM? ----------------
CLUE_T = 2.8


def render_quiz(q, out, music, dur):
    bg = base((14, 10, 34)); proc = encoder(out, music)
    nclue = len(q["ipuclari"]); t_rev = 1.4 + nclue * CLUE_T + 0.6
    ftitle = F(ANTON, 140); fclue = F(IB, 44); fnum = F(ANTON, 70)
    for i in range(int(dur * FPS)):
        t = i / FPS; img = bg.copy(); d = ImageDraw.Draw(img)
        badge(d, "QUIZ", fill=(124, 58, 237))
        e = ease((t - 0.1) / 0.5)
        paste(img, text_layer("BİL BAKALIM", ftitle, (255, 255, 255)), 60 - (1 - e) * 700, 300, e)
        e2 = ease((t - 0.35) / 0.5)
        paste(img, text_layer("KİM?", ftitle, YELLOW), 60 - (1 - e2) * 700, 460, e2)
        # soru işareti silüeti / cevap
        cx, cy, r = W - 230, 470, 150
        if t < t_rev:
            pulse = 1 + 0.05 * math.sin(t * 5)
            rr = r * pulse
            d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=(40, 30, 80), outline=YELLOW, width=8)
            fq = F(ANTON, 200); d.text((cx - d.textlength("?", font=fq) / 2, cy - 130), "?", font=fq, fill=YELLOW)
        # ipuçları
        y = 700
        for k, cl in enumerate(q["ipuclari"]):
            ts = 1.4 + k * CLUE_T; ce = ease((t - ts) / 0.45)
            lines = []
            words, cur = cl.split(), ""
            for w_ in words:
                tt = (cur + " " + w_).strip()
                if d.textlength(tt, font=fclue) <= W - 330: cur = tt
                else: lines.append(cur); cur = w_
            lines.append(cur)
            hh = 60 + len(lines) * 58
            if ce > 0:
                lay = Image.new("RGBA", (W - 120, hh), (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
                ld.rounded_rectangle([0, 0, W - 121, hh - 1], radius=22, fill=(255, 255, 255, 240))
                ld.rounded_rectangle([20, 20, 120, hh - 20], radius=16, fill=(124, 58, 237, 255))
                num = str(k + 1); ld.text((70 - ld.textlength(num, font=fnum) / 2, hh / 2 - 48), num, font=fnum, fill=(255, 255, 255))
                for j, ln in enumerate(lines): ld.text((150, 28 + j * 58), ln, font=fclue, fill=(20, 20, 24))
                paste(img, lay, 60 + (1 - ce) * 900, y, ce)
                # geri sayım çubuğu (sadece aktif ipucu)
                if t < t_rev and ts <= t < ts + CLUE_T:
                    frac = (t - ts) / CLUE_T
                    d = ImageDraw.Draw(img)
                    d.rounded_rectangle([60, y + hh + 8, 60 + (W - 120) * (1 - frac), y + hh + 18], radius=5, fill=YELLOW)
            y += hh + 34
        # kapanış: cevap verilmez, takipçiler yorumlara yazar
        re_ = ease((t - t_rev) / 0.5)
        if re_ > 0:
            lay = Image.new("RGBA", (W, 250), (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
            ld.rounded_rectangle([60, 0, W - 60, 240], radius=30, fill=YELLOW + (255,))
            for k, ln in enumerate(["BU FUTBOLCU KİM?", "CEVABINI YORUMLARA YAZ"]):
                f = fit(ld, ln, ANTON, 96 if k == 0 else 72, W - 200)
                ld.text((W / 2 - ld.textlength(ln, font=f) / 2, 18 + k * 118), ln, font=f, fill=(20, 20, 24))
            sc = 0.9 + 0.1 * re_
            lay = lay.resize((int(W * sc), int(250 * sc)))
            paste(img, lay, (W - lay.width) / 2, 1420 + (1 - re_) * 80, re_)
            ce = ease((t - t_rev - 1.0) / 0.5)
            if ce > 0 and q.get("soru"):
                fs = F(IB, 40); msg = q["soru"]; dd = ImageDraw.Draw(img)
                paste(img, text_layer(msg, fs, (240, 240, 240)), (W - dd.textlength(msg, font=fs)) / 2, 1690, ce)
        d = ImageDraw.Draw(img); d.rectangle([0, H - 12, W * (t / dur), H], fill=RED)
        proc.stdin.write(img.tobytes())
    proc.stdin.close(); proc.wait(); return proc.returncode


if __name__ == "__main__":
    kind, src, out = sys.argv[1], sys.argv[2], sys.argv[3]
    data = json.load(open(src, encoding="utf-8"))
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import make_music
    if kind == "tahmin":
        dur = 1.6 + len(data["maclar"]) * 0.5 + 2.0 + 3.5
        wav = os.path.join(tempfile.gettempdir(), "tribun_tahmin.wav"); make_music.make(wav, dur, 0)
        sys.exit(render_tahmin(data, out, wav, dur))
    else:
        dur = 1.4 + len(data["ipuclari"]) * CLUE_T + 0.6 + 4.0
        wav = os.path.join(tempfile.gettempdir(), "tribun_quiz.wav"); make_music.make(wav, dur, 1)
        sys.exit(render_quiz(data, out, wav, dur))
