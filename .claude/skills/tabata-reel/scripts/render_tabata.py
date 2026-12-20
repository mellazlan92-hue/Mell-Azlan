#!/usr/bin/env python3
"""Render a Tabata workout reel in @mellazlan's approved format (see SKILL.md)."""
import subprocess, sys, wave, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

import json, os
# usage: render_tabata.py config.json out.mp4 [preview_seconds_csv]
CFG = json.load(open(sys.argv[1]))
OUT = sys.argv[2]
PREVIEW = len(sys.argv) > 3  # comma list of output seconds -> PNG previews instead of a full render
SRC = CFG["src"]
W, H, FPS = 1080, 1920, 30
WORK = [tuple(x) for x in CFG["work"]]          # [(go, rest_start), ...] in SOURCE seconds, 20 s each
MOVES = CFG["moves"]                            # one English name per round
S0 = CFG.get("start", WORK[0][0] - 3.0)         # 3-2-1 countdown before first GO
S_END = CFG["end"]                              # cut before the phone-grab at the end
DUR = S_END - S0
NFR = int(round(DUR * FPS))
TITLE_END = WORK[0][0] - S0                     # title + countdown until GO
TITLE1 = CFG.get("title1", "LOWER BODY")
TITLE2 = CFG.get("title2", "TABATA 2 MINIT")
SUBTITLE = CFG.get("subtitle", "Peha & punggung • tanpa alat")
SETS_TEXT = CFG.get("sets_text", "BUAT 4 SET")
DONE_START = WORK[-1][1]
CARD_START = CFG["card_start"]                  # source second the close-up / end card starts
CTA_MAIN = CFG.get("cta_main", 'KOMEN "DONE" BILA DAH HABIS')   # comment CTA shown in the first ~4 s
CTA_SUB = CFG.get("cta_sub", "")                 # optional second line, e.g. "aku DM jadual 7 hari percuma"
NOTIFS = CFG.get("notifications", [])           # [[a, b], ...] source seconds of notification sounds to remove
BROWN = (58, 43, 39)
CREAM = (240, 238, 234)
GREEN = (120, 170, 120)
RED = (214, 64, 54)
WHITE = (255, 255, 255)

ANTON = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Anton-Regular.ttf")
INTER_SB = "/usr/share/fonts/opentype/inter/Inter-SemiBold.otf"
INTER_B = "/usr/share/fonts/opentype/inter/Inter-Bold.otf"
EMOJI = "/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf"

def font(p, s): return ImageFont.truetype(p, s)

def emoji_img(e, size):
    f = font(EMOJI, 109)
    im = Image.new("RGBA", (260, 140), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((0, 0), e, font=f, embedded_color=True)
    im = im.crop(im.getbbox())
    r = size / im.height
    return im.resize((max(1, int(im.width * r)), size), Image.LANCZOS)

def text_size(d, t, f):
    b = d.textbbox((0, 0), t, font=f)
    return b[2] - b[0], b[3] - b[1], b

def pill(layer, x, y, text, f, fg, bg, padx=26, pady=14, radius=None, emoji=None, center=False):
    d = ImageDraw.Draw(layer)
    tw, th, b = text_size(d, text, f)
    ew = 0
    em = None
    if emoji:
        em = emoji_img(emoji, int(th * 1.25))
        ew = em.width + 12
    w = tw + ew + padx * 2
    h = th + pady * 2
    if center:
        x = x - w // 2
    r = radius if radius is not None else h // 2
    d.rounded_rectangle([x, y, x + w, y + h], r, fill=bg)
    d.text((x + padx - b[0], y + pady - b[1]), text, font=f, fill=fg)
    if em:
        layer.alpha_composite(em, (x + padx + tw + 12, y + (h - em.height) // 2))
    return w, h

def shadow_text(layer, xy_center, text, f, fill, shadow=(0, 0, 0, 150), blur=8):
    d = ImageDraw.Draw(layer)
    tw, th, b = text_size(d, text, f)
    x = xy_center[0] - tw // 2 - b[0]
    y = xy_center[1] - b[1]
    sh = Image.new("RGBA", layer.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).text((x + 3, y + 5), text, font=f, fill=shadow)
    sh = sh.filter(ImageFilter.GaussianBlur(blur))
    layer.alpha_composite(sh)
    ImageDraw.Draw(layer).text((x, y), text, font=f, fill=fill)
    return th

def fit_font(path, text, max_w, start):
    s = start
    d = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    while s > 20:
        f = font(path, s)
        if text_size(d, text, f)[0] <= max_w:
            return f
        s -= 4
    return font(path, s)

# ---------- phase logic (source time) ----------
def phase(ts):
    for i, (a, b) in enumerate(WORK):
        if a <= ts < b:
            return "work", i, b - ts, b - a
        if i + 1 < len(WORK) and b <= ts < WORK[i + 1][0]:
            return "rest", i + 1, WORK[i + 1][0] - ts, WORK[i + 1][0] - b
    return "done", len(WORK) - 1, 0, 1

# ---------- static layers ----------
def make_title():
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    f1 = fit_font(ANTON, TITLE1, 760, 190)
    d = ImageDraw.Draw(L)
    tw, th, b = text_size(d, TITLE1, f1)
    y = 250
    d.text(((W - tw) // 2 - b[0], y - b[1]), TITLE1, font=f1, fill=BROWN)
    y += th + 18
    f2 = fit_font(ANTON, TITLE2, 560, 110)
    tw2, th2, b2 = text_size(d, TITLE2, f2)
    d.text(((W - tw2) // 2 - b2[0], y - b2[1]), TITLE2, font=f2, fill=BROWN)
    y += th2 + 26
    pill(L, W // 2, y, SUBTITLE, font(INTER_SB, 40), BROWN, CREAM + (225,), center=True)
    return L

def make_movelist(cur):
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    f = font(INTER_B, 32)
    y = 250
    for i, m in enumerate(MOVES):
        if i == cur:
            _, h = pill(L, 100, y, m, f, WHITE, BROWN + (255,), padx=22, pady=13)
        else:
            _, h = pill(L, 100, y, m, f, BROWN, CREAM + (215,), padx=22, pady=13)
        y += h + 12
    return L

def draw_timer(L, kind, rnd, remaining, total):
    d = ImageDraw.Draw(L)
    cx, cy, R = 860, 370, 108
    last3 = remaining <= 3.0
    col = RED if last3 else (BROWN if kind == "work" else GREEN)
    d.ellipse([cx - R, cy - R, cx + R, cy + R], fill=CREAM + (235,))
    frac = max(0.0, min(1.0, remaining / total))
    d.arc([cx - R + 6, cy - R + 6, cx + R - 6, cy + R - 6], -90, -90 + 360 * frac, fill=col + (255,), width=16)
    n = str(int(math.ceil(remaining - 1e-6)))
    fn = font(ANTON, 104)
    tw, th, b = text_size(d, n, fn)
    d.text((cx - tw // 2 - b[0], cy - th // 2 - b[1] - 16), n, font=fn, fill=col)
    lab = "WORK" if kind == "work" else "REST"
    fl = font(INTER_B, 26)
    tw, th, b = text_size(d, lab, fl)
    d.text((cx - tw // 2 - b[0], cy + 44 - b[1]), lab, font=fl, fill=col)
    pill(L, cx, cy + R + 14, f"ROUND {rnd + 1}/4", font(INTER_B, 26), WHITE, BROWN + (240,), padx=18, pady=9, center=True)

def make_done():
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    f = fit_font(ANTON, SETS_TEXT, 760, 150)
    shadow_text(L, (520, 290), SETS_TEXT, f, BROWN, shadow=(255, 255, 255, 160))
    pill(L, 520, 480, "Dah habis? Komen DONE", font(INTER_B, 52), WHITE, BROWN + (245,), padx=34, pady=18, center=True, emoji="💪🏻")
    return L

def make_card():
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    f = fit_font(ANTON, "REPEAT & FOLLOW", 800, 130)
    shadow_text(L, (480, 1110), "REPEAT & FOLLOW", f, WHITE)
    f2 = fit_font(ANTON, "FOR MORE !", 600, 130)
    shadow_text(L, (480, 1250), "FOR MORE !", f2, WHITE)
    pill(L, 480, 1395, "@mellazlan", font(INTER_SB, 44), BROWN, CREAM + (235,), center=True)
    return L

def make_early_comment():
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    f = font(INTER_B, 46)
    d = ImageDraw.Draw(L)
    while text_size(d, CTA_MAIN, f)[0] > 760 and f.size > 28:
        f = font(INTER_B, f.size - 2)
    pill(L, 500, 1290, CTA_MAIN, f, WHITE, BROWN + (245,), padx=34, pady=18, center=True)
    if CTA_SUB:
        pill(L, 500, 1395, CTA_SUB, font(INTER_SB, 34), BROWN, CREAM + (230,), center=True)
    return L

def make_early_follow():
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    pill(L, 470, 1290, "FOLLOW @mellazlan", font(INTER_B, 46), WHITE, BROWN + (245,), padx=34, pady=18, center=True)
    pill(L, 470, 1395, "untuk lebih banyak workout di rumah", font(INTER_SB, 34), BROWN, CREAM + (230,), center=True)
    return L

def make_follow_cta():
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    pill(L, 520, 1370, "Follow @mellazlan untuk workout seterusnya", font(INTER_SB, 34), BROWN, CREAM + (230,), center=True)
    return L

def read_frames(start, dur, w, h):
    cmd = ["ffmpeg", "-v", "error", "-ss", str(start), "-t", str(dur), "-i", SRC,
           "-vf", f"fps={FPS},scale={w}:{h}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    n = len(raw) // (w * h * 3)
    return np.frombuffer(raw[: n * w * h * 3], np.uint8).reshape(n, h, w, 3)

# NEXT clips: 2.5 s of each upcoming move
NW, NH = 300, 534
next_clips = {i: read_frames(WORK[i][0] + 1.5, 2.5, NW, NH) for i in range(1, len(WORK))}

def make_next_frame(i, k):
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    clip = next_clips[i]
    fr = Image.fromarray(clip[k % len(clip)]).convert("RGBA")
    x, y = 100, 640
    d = ImageDraw.Draw(L)
    d.rounded_rectangle([x - 6, y - 6, x + NW + 6, y + NH + 6], 22, fill=BROWN + (255,))
    mask = Image.new("L", (NW, NH), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, NW, NH], 18, fill=255)
    L.paste(fr, (x, y), mask)
    pill(L, x + NW // 2, y + NH - 64, "NEXT", font(INTER_B, 28), WHITE, BROWN + (240,), padx=18, pady=9, center=True)
    return L

TITLE = make_title()
DONE = make_done()
CARD = make_card()
FOLLOW = make_follow_cta()
EARLY = make_early_follow()
COMMENT = make_early_comment()
MOVELISTS = {i: make_movelist(i) for i in range(len(MOVES))}

def overlay_for(t):
    ts = S0 + t
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    if t < TITLE_END + 1.0:
        L.alpha_composite(COMMENT)
    if t < TITLE_END:
        L.alpha_composite(TITLE)
        n = str(int(math.ceil(TITLE_END - t - 1e-6)))
        shadow_text(L, (540, 640), n, font(ANTON, 190), BROWN, shadow=(255, 255, 255, 200))
        return L
    kind, rnd, rem, tot = phase(ts)
    if kind == "done":
        if ts >= CARD_START:
            L.alpha_composite(CARD)
        elif ts >= DONE_START:
            L.alpha_composite(DONE)
        return L
    L.alpha_composite(MOVELISTS[rnd])
    draw_timer(L, kind, rnd, rem, tot)
    if t < TITLE_END + 0.9:
        shadow_text(L, (540, 640), "GO!", font(ANTON, 190), BROWN, shadow=(255, 255, 255, 200))
    if TITLE_END + 1.0 <= t < TITLE_END + 6.0:
        L.alpha_composite(EARLY)
    if kind == "rest":
        k = int((ts - WORK[rnd - 1][1]) * FPS)
        L.alpha_composite(make_next_frame(rnd, k))
        if rnd == 2:
            L.alpha_composite(FOLLOW)
    return L

def blend(frame, L):
    a = np.asarray(L, dtype=np.uint16)
    bbox = L.getbbox()
    if not bbox:
        return frame
    x0, y0, x1, y1 = bbox
    al = a[y0:y1, x0:x1, 3:4]
    reg = frame[y0:y1, x0:x1].astype(np.uint16)
    frame[y0:y1, x0:x1] = ((a[y0:y1, x0:x1, :3] * al + reg * (255 - al)) // 255).astype(np.uint8)
    return frame

if PREVIEW:
    for s in sys.argv[3].split(","):
        t = float(s)
        fr = read_frames(S0 + t, 1.0 / FPS, W, H)[0].copy()
        Image.fromarray(blend(fr, overlay_for(t))).save(f"{OUT}_{s}.png")
    sys.exit(0)

# ---------- audio ----------
apath = OUT + ".wav"
subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(S0), "-t", str(DUR), "-i", SRC, "-vn",
                "-ac", "2", "-ar", "44100", "-c:a", "pcm_s16le", apath], check=True)
wv = wave.open(apath)
sr = wv.getframerate()
au = np.frombuffer(wv.readframes(wv.getnframes()), np.int16).reshape(-1, 2).astype(np.float64)
wv.close()
for na, nb in NOTIFS:   # replace notification sound with a low-passed, quieter copy
    a0, a1 = int((na - S0) * sr), int((nb - S0) * sr)
    seg = au[a0:a1]
    X = np.fft.rfft(seg, axis=0)
    f = np.fft.rfftfreq(len(seg), 1 / sr)
    X[f > 300] *= 0.0
    lp = np.fft.irfft(X, n=len(seg), axis=0) * 0.8
    fade = int(0.03 * sr)
    wmix = np.ones(len(seg))
    wmix[:fade] = np.linspace(0, 1, fade)
    wmix[-fade:] = np.linspace(1, 0, fade)
    au[a0:a1] = seg * (1 - wmix[:, None]) + lp * wmix[:, None]
def wwrite(path, arr):
    o = wave.open(path, "wb"); o.setnchannels(2); o.setsampwidth(2); o.setframerate(sr)
    o.writeframes(np.clip(arr, -32768, 32767).astype(np.int16).tobytes()); o.close()
def wread(path):
    w_ = wave.open(path); a_ = np.frombuffer(w_.readframes(w_.getnframes()), np.int16).reshape(-1, 2).astype(np.float64); w_.close(); return a_
wwrite(apath, au)
# clean: cut rumble/wind and clothing rustle, mild broadband denoise, then normalise loudness
clean, lpf = OUT + "_clean.wav", OUT + "_lp.wav"
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", apath, "-af",
                "highpass=f=90,afftdn=nr=10:nf=-42,equalizer=f=250:t=q:w=1:g=-2,equalizer=f=3500:t=q:w=1:g=2,"
                "loudnorm=I=-14:TP=-2:LRA=11", "-ar", "44100", "-c:a", "pcm_s16le", clean], check=True)
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", clean, "-af", "lowpass=f=900,lowpass=f=900",
                "-ar", "44100", "-c:a", "pcm_s16le", lpf], check=True)
A, B = wread(clean), wread(lpf)
n = min(len(A), len(B)); A, B = A[:n], B[:n]
tt = np.arange(n) / sr + S0
m = np.ones(n)                       # 1 = rest (quiet + muffled)
for a, b in WORK:
    m[(tt >= a) & (tt < b)] = 0
m[tt < WORK[0][0]] = 0               # countdown before first GO: song stays loud
k = int(0.25 * sr)
m = np.convolve(m, np.ones(k) / k, "same")
mix = A * (1 - m[:, None]) + B * 0.45 * m[:, None]
# beeps: 3 short beeps in the last 3 s, long beep at every GO / REST
def tone(freq, dur, amp):
    x = np.arange(int(dur * sr)) / sr
    env = np.minimum(1, np.minimum(x / 0.005, (dur - x) / 0.02))
    return amp * np.sin(2 * np.pi * freq * x) * env
for bnd in sorted({a for a, b in WORK} | {b for a, b in WORK}):
    for j, (off, fr_, du) in enumerate([(-3, 880, 0.13), (-2, 880, 0.13), (-1, 880, 0.13), (0, 1320, 0.45)]):
        st = int((bnd + off - S0) * sr)
        tn = tone(fr_, du, 9000)
        if 0 <= st and st + len(tn) <= n:
            mix[st:st + len(tn)] += tn[:, None]
fo = int(0.5 * sr)
mix[-fo:] *= np.linspace(1, 0, fo)[:, None]
wwrite(apath, mix)
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", apath, "-af", "alimiter=limit=0.89", "-c:a", "pcm_s16le", clean], check=True)
apath = clean

# ---------- video ----------
reader = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", str(S0), "-t", str(DUR), "-i", SRC,
                           "-vf", f"fps={FPS}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
writer = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                           "-r", str(FPS), "-i", "-", "-i", apath, "-map", "0:v", "-map", "1:a",
                           "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
                           "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", OUT],
                          stdin=subprocess.PIPE)
fsz = W * H * 3
cache = {}
for i in range(NFR):
    raw = reader.stdout.read(fsz)
    if len(raw) < fsz:
        break
    fr = np.frombuffer(raw, np.uint8).reshape(H, W, 3).copy()
    t = i / FPS
    writer.stdin.write(blend(fr, overlay_for(t)).tobytes())
    if i % 300 == 0:
        print("frame", i, "/", NFR, flush=True)
writer.stdin.close()
writer.wait()
reader.wait()
print("done", OUT)
