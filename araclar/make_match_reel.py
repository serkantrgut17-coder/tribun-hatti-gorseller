"""Tribün Hattı MAÇ ÖZETİ reeli: görüntü kullanmadan skor, goller ve öne çıkanları anlatan 1080x1920 ~13 sn MP4.
Kullanım: python3 make_match_reel.py mac.json cikti.mp4
mac.json alanları: lig, hafta, ev, dep, ev_skor, dep_skor, devre, renk1, renk2,
  goller: [{dk, oyuncu, takim: "ev"|"dep", detay}], yildiz: {isim, satir}, not (kısa bilgi satırı)
"""
import json, sys, os, subprocess, math, tempfile
from PIL import Image, ImageDraw, ImageFont
from make_reel import ANTON, IB, IM, IX, BRAND, HANDLE, RED, hex2rgb, tr_upper, ease, wrap

W, H, FPS = 1080, 1920, 30


def font(p, s):
    return ImageFont.truetype(p, s)


def bg_make(c1):
    bg = Image.new("RGB", (W, H)); d = ImageDraw.Draw(bg)
    for y in range(H):
        t = y / H
        d.line([(0, y), (W, y)], fill=tuple(int(c1[i] * (1 - t * 0.65) + 6 * t * 0.65) for i in range(3)))
    # saha çizgileri (soyut)
    lc = tuple(min(255, c + 26) for c in c1)
    for k in range(5):  # tribün basamakları
        y = 1740 + k * 34; w = 600 + k * 90
        d.rounded_rectangle([W / 2 - w / 2, y, W / 2 + w / 2, y + 14], radius=7, fill=lc)
    d.rectangle([0, 0, W, 150], fill=(10, 10, 12))
    fb = font(ANTON, 76); d.text((60, 30), BRAND, font=fb, fill="white")
    bw = d.textlength(BRAND, font=fb); d.ellipse([60 + bw + 20, 62, 60 + bw + 48, 90], fill=RED)
    fh = font(IM, 34); d.text((W - 60 - d.textlength(HANDLE, font=fh), 58), HANDLE, font=fh, fill=(190, 190, 190))
    return bg


def alpha_text(img, xy, text, f, fill, a):
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(layer).text(xy, text, font=f, fill=fill + (int(255 * a),))
    img.paste(layer, (0, 0), layer)


def fit(d, text, path, start, maxw):
    s = start
    while s > 30 and d.textlength(text, font=font(path, s)) > maxw: s -= 4
    return font(path, s)


def render(m, out, music, dur):
    c1, c2 = hex2rgb(m.get("renk1", "#0b0f1a")), hex2rgb(m.get("renk2", "#e10600"))
    bg = bg_make(c1); probe = ImageDraw.Draw(bg)
    ev, dep = tr_upper(m["ev"]), tr_upper(m["dep"])
    fteam = fit(probe, max(ev, dep, key=len), ANTON, 70, 400)
    fscore = font(ANTON, 190); fbadge = font(IX, 44); fgoal = font(IX, 50); fdet = font(IM, 36)
    goller = m["goller"]
    t_goal0, t_step = 2.6, 1.7
    t_star = t_goal0 + len(goller) * t_step + 0.3
    proc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                             "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", music,
                             "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
                             "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out],
                            stdin=subprocess.PIPE)
    for i in range(int(dur * FPS)):
        t = i / FPS
        img = bg.copy(); d = ImageDraw.Draw(img)
        # rozet
        a = ease(t / 0.4); tag = "MAÇ ÖZETİ"; tw = d.textlength(tag, font=fbadge)
        bx = 60 - (1 - a) * 400
        d.rounded_rectangle([bx, 200, bx + tw + 64, 280], radius=14, fill=RED)
        d.text((bx + 32, 212), tag, font=fbadge, fill="white")
        alpha_text(img, (60, 300), tr_upper(f"{m['lig']} • {m['hafta']}"), font(IB, 38), (210, 210, 210), ease((t - 0.3) / 0.4))
        # skor tabelası
        e = ease((t - 0.5) / 0.6)
        if e > 0:
            top = 400 + (1 - e) * 80
            box = Image.new("RGBA", (W, 420), (0, 0, 0, 0)); bd = ImageDraw.Draw(box)
            bd.rounded_rectangle([60, 0, W - 60, 412], radius=30, fill=(255, 255, 255, int(235 * e)))
            bd.rectangle([60, 340, W - 60, 352], fill=c2 + (int(255 * e),))
            for txt, cx in ((ev, 300), (dep, W - 300)):
                bd.text((cx - bd.textlength(txt, font=fteam) / 2, 30), txt, font=fteam, fill=(20, 20, 24, int(255 * e)))
            bd.text((W / 2 - bd.textlength("–", font=fteam) / 2, 30), "–", font=fteam, fill=(120, 120, 125, int(255 * e)))
            # canlı skor: geçmiş goller kadar
            evs = sum(1 for k, g in enumerate(goller) if g["takim"] == "ev" and t >= t_goal0 + k * t_step + 0.5)
            dps = sum(1 for k, g in enumerate(goller) if g["takim"] == "dep" and t >= t_goal0 + k * t_step + 0.5)
            sc = f"{evs}-{dps}"
            bd.text((W / 2 - bd.textlength(sc, font=fscore) / 2, 105), sc, font=fscore, fill=(20, 20, 24, int(255 * e)))
            if t > t_star - 0.3:
                ms = f"MAÇ SONU • İLK YARI {m['devre']}"
                fm = font(IB, 32); bd.text((W / 2 - bd.textlength(ms, font=fm) / 2, 362), ms, font=fm, fill=(90, 90, 95, int(255 * e)))
            img.paste(box, (0, int(top)), box)
        # gol listesi
        for k, g in enumerate(goller):
            ge = ease((t - t_goal0 - k * t_step) / 0.45)
            if ge <= 0: continue
            y = 880 + k * 150
            x = 60 + (1 - ge) * 800
            row = Image.new("RGBA", (W, 140), (0, 0, 0, 0)); rd = ImageDraw.Draw(row)
            rd.rounded_rectangle([0, 0, W - 120, 128], radius=22, fill=(0, 0, 0, int(140 * ge)))
            dk = f"{g['dk']}'"
            rd.rounded_rectangle([18, 18, 160, 110], radius=16, fill=c2 + (int(255 * ge),))
            fdk = font(ANTON, 64)
            dcol = (20, 20, 24) if sum(c2) > 380 else (255, 255, 255)
            rd.text((89 - rd.textlength(dk, font=fdk) / 2, 22), dk, font=fdk, fill=dcol + (int(255 * ge),))
            rd.text((190, 14), "⚽ " + g["oyuncu"] if False else g["oyuncu"], font=fgoal, fill=(255, 255, 255, int(255 * ge)))
            rd.text((190, 74), g.get("detay", ""), font=fdet, fill=(205, 205, 210, int(255 * ge)))
            img.paste(row, (int(x), y), row)
            # gol anı flaşı
            fl = t - t_goal0 - k * t_step - 0.5
            if 0 <= fl < 0.35:
                ov = Image.new("RGBA", (W, H), (255, 255, 255, int(90 * (1 - fl / 0.35))))
                img.paste(ov, (0, 0), ov)
                d = ImageDraw.Draw(img)
        # yıldız + not
        se = ease((t - t_star) / 0.5)
        if se > 0 and m.get("yildiz"):
            y0 = 880 + len(goller) * 150 + 30 + (1 - se) * 80
            st = Image.new("RGBA", (W, 260), (0, 0, 0, 0)); sd = ImageDraw.Draw(st)
            sd.rounded_rectangle([60, 0, W - 60, 190], radius=24, fill=c2 + (int(255 * se),))
            col = (20, 20, 24) if sum(c2) > 380 else (255, 255, 255)
            sd.text((100, 22), "MAÇIN ADAMI", font=font(IX, 34), fill=col + (int(255 * se),))
            fy = fit(sd, tr_upper(m["yildiz"]["isim"]), ANTON, 76, W - 200)
            sd.text((100, 62), tr_upper(m["yildiz"]["isim"]), font=fy, fill=col + (int(255 * se),))
            sd.text((100 + sd.textlength(tr_upper(m["yildiz"]["isim"]), font=fy) + 24, 92), m["yildiz"]["satir"], font=font(IB, 36), fill=col + (int(255 * se),))
            img.paste(st, (0, int(y0)), st)
            d = ImageDraw.Draw(img)
        ne = ease((t - t_star - 0.8) / 0.5)
        if ne > 0 and m.get("not"):
            fn = font(IB, 36); msg = m["not"]
            alpha_text(img, ((W - d.textlength(msg, font=fn)) / 2, 880 + len(goller) * 150 + 260), msg, fn, (235, 235, 235), ne)
        ce = ease((t - t_star - 1.6) / 0.5)
        if ce > 0:
            fs = font(IB, 34); msg = "Senin maçın adamın kim? Yorumlara yaz 👇".replace(" 👇", "")
            alpha_text(img, ((W - d.textlength(msg, font=fs)) / 2, 880 + len(goller) * 150 + 320), msg, fs, (200, 200, 200), ce)
        d = ImageDraw.Draw(img)
        d.rectangle([0, H - 12, W * (t / dur), H], fill=RED)
        proc.stdin.write(img.tobytes())
    proc.stdin.close(); proc.wait()
    return proc.returncode


if __name__ == "__main__":
    m = json.load(open(sys.argv[1], encoding="utf-8"))
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import make_music
    dur = 2.6 + len(m["goller"]) * 1.7 + 0.3 + 3.6
    wav = os.path.join(tempfile.gettempdir(), "tribun_ozet.wav")
    make_music.make(wav, dur, 1)
    sys.exit(render(m, sys.argv[2], wav, dur))
