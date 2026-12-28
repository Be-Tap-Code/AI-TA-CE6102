"""Assemble the silent final-presentation video from the slides, the recorded demo clips and script.md.

    python edit_final.py                     # default takes (TAKES below)
    python edit_final.py c1c2=2 c4=1         # pick other takes

Inputs:  ../slides/png/*.png, ../script.md (scenes, durations, spoken lines), build/rec/<clip>_<take>/ (record_final.js)
Outputs: build/final_presentation_silent.mp4      no subtitles, no audio (the team adds the voices)
         build/final_presentation_subtitled.mp4   same, subtitles burned in
         build/final_presentation.srt  -> also copied to final_presentation.srt (tracked)
         TIMING.md                                 scene -> speaker -> start-end -> slide/clip

Every scene lasts its script.md duration plus PAD seconds of silence at the end (slide changes), so the
video is about 15 min. Re-run after re-rendering a slide PNG (e.g. the [PENDING RE-RUN] values on slides 11
and 16) or after editing script.md: everything is rebuilt from the PNGs, the clips' frames and the script.
"""
import json, os, re, shutil, subprocess, sys, textwrap
from pathlib import Path

HERE = Path(__file__).resolve().parent
PRES = HERE.parent
ROOT = PRES.parents[1]
B = HERE / "build"
SEG = B / "segs"
FF = r"C:\ffmpeg\ffmpeg.exe"
PY = sys.executable
FPS = 30
PAD = 1.0                         # silent seconds after each scene's speech
KEEP_HEAD, KEEP_TAIL = 1.4, 0.4   # seconds of each model wait that stay on screen
def _nvenc_ok() -> bool:
    """True when ffmpeg can encode H.264 on an NVIDIA GPU (NVENC). AITA_VIDEO_CPU=1 forces libx264."""
    if os.environ.get("AITA_VIDEO_CPU") == "1":
        return False
    r = subprocess.run([FF, "-hide_banner", "-loglevel", "error", "-f", "lavfi", "-i", "color=black:s=256x256:d=0.2",
                        "-c:v", "h264_nvenc", "-f", "null", "-"], capture_output=True)
    return r.returncode == 0


GPU = _nvenc_ok()
if GPU:  # NVENC: same look as crf 14 / 18, much faster than libx264 on a long video
    SEG_ENC = ["-c:v", "h264_nvenc", "-preset", "p5", "-tune", "hq", "-rc", "vbr", "-cq", "14", "-b:v", "0",
               "-pix_fmt", "yuv420p", "-r", str(FPS)]
    ENC = ["-c:v", "h264_nvenc", "-preset", "p6", "-tune", "hq", "-rc", "vbr", "-cq", "19", "-b:v", "0",
           "-pix_fmt", "yuv420p", "-r", str(FPS), "-movflags", "+faststart"]
else:
    SEG_ENC = ["-c:v", "libx264", "-preset", "medium", "-crf", "14", "-pix_fmt", "yuv420p", "-r", str(FPS)]
    ENC = ["-c:v", "libx264", "-preset", "slow", "-crf", "18", "-pix_fmt", "yuv420p", "-r", str(FPS), "-movflags", "+faststart"]
FONT = "C\\:/Windows/Fonts/segoeuib.ttf"
LINE = 64                         # max characters per subtitle line (2 lines per cue)
CUE_MAX = 5.0                     # seconds a cue stays at most
# Stage 1 style (docs/video/edit.py) with a lower MarginV: the box sits over the composer / slide footer,
# so it never covers the answer, the badges, the info bar or slide content
STYLE = ("FontName=Segoe UI Semibold,FontSize=15,PrimaryColour=&H00FFFFFF,OutlineColour=&H30000000,"
         "BackColour=&H30000000,BorderStyle=3,Outline=7,Shadow=0,MarginV=5,Alignment=2")
SPEAKER = {"艾真": "Ai-Zhen", "Nguyen Truong Phuc": "Nguyen Truong Phuc", "Quan": "Quan", "又瑄": "You-Xuan"}

TAKES = {"c1c2": "2", "c4": "1", "c5": "1", "c3": "2"}
TAKES.update(a.split("=") for a in sys.argv[1:])


def run(cmd, **kw):
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", **kw)
    if r.returncode:
        raise SystemExit(f"FAILED: {' '.join(map(str, cmd))}\n{r.stderr[-2500:]}")
    return r.stdout


# ------------------------------------------------------------------ script.md
def parse_script():
    text = (PRES / "script.md").read_text(encoding="utf-8")
    scenes = []
    for m in re.finditer(r"^### (S\d+) · ([^·\n]+?) · (\d+) s.*?\n(.*?)(?=^### |\Z)", text, re.S | re.M):
        sid, spk, dur, body = m.group(1), m.group(2), int(m.group(3)), m.group(4)
        screen = re.search(r"\*\*On screen:\*\* (.*)", body).group(1)
        png = re.search(r"`(\d\d_\w+\.png)`", screen)
        clip = re.search(r"Demo clip \*\*(C\d)\*\*", screen)
        quote = " ".join(l[1:].strip() for l in body.splitlines() if l.startswith(">"))
        scenes.append({"id": sid, "speaker": SPEAKER.get(spk, spk), "speaker_raw": spk, "dur": dur,
                       "png": png.group(1) if png else None, "clip": clip.group(1) if clip else None,
                       "screen": re.sub(r"[*`]", "", screen), "text": quote})
    return scenes


def sentences(text):
    return [s for s in re.split(r"(?<=[.?!\]])\s+(?=[A-Z\[0-9])", text.strip()) if s]


def wrap2(s):
    """One line, or two balanced lines."""
    if len(s) <= LINE:
        return s
    words, best = s.split(" "), None
    for i in range(1, len(words)):
        a, b = " ".join(words[:i]), " ".join(words[i:])
        score = max(len(a), len(b))
        if best is None or score < best[0]:
            best = (score, a + "\n" + b)
    return best[1]


def cues_for(scene):
    """Spoken lines -> cue texts '[Speaker] ...' of at most 2 lines; long sentences split at a comma."""
    pre = f"[{scene['speaker']}] "
    out = []
    for s in sentences(scene["text"]):
        parts = [s]
        while any(len(pre + p) > 2 * LINE - 4 for p in parts):
            p = next(p for p in parts if len(pre + p) > 2 * LINE - 4)
            mid = len(p) / 2
            cuts = [m.end() for m in re.finditer(r"[,:;] ", p)] or [m.end() for m in re.finditer(r" ", p)]
            c = min(cuts, key=lambda x: abs(x - mid))
            i = parts.index(p)
            parts[i:i + 1] = [p[:c].strip(), p[c:].strip()]
        out += [pre + p for p in parts]
    return [wrap2(c) for c in out]


# ------------------------------------------------------------------ segments
def still(png, secs, name, fade_in=True, fade_out=True):
    out = SEG / f"still_{name}.mp4"
    fades = ([f"fade=in:st=0:d=0.35"] if fade_in else []) + ([f"fade=out:st={secs - 0.35:.3f}:d=0.35"] if fade_out else [])
    vf = ",".join(["scale=1920:1080:flags=lanczos", "format=yuv420p", *fades])
    run([FF, "-y", "-loop", "1", "-framerate", str(FPS), "-i", str(png), "-t", f"{secs:.3f}", "-vf", vf, *SEG_ENC, str(out)])
    return {"file": out, "dur": secs, "anchors": {"start": 0.0}}


def clip(scene, target, part=None, weights=None, hold_at=3.0, freeze_marks=None):
    """Recorded scene -> mp4 with model waits cut, lasting `target` seconds.
    The time missing to reach `target` is frozen hold_at s after each answer appears (weights per answer
    label, default equal), so the answer and its badges stay on screen while the speaker talks.
    part=("before"|"after", mark) uses only one side of a split mark."""
    take = TAKES.get(scene, "1")
    d = B / "rec" / f"{scene}_{take}"
    frames = json.loads((d / "frames.json").read_text())
    marks = json.loads((d / "marks.json").read_text())["marks"]
    t_first, t_last = frames[0]["t"], frames[-1]["t"] + 1 / FPS
    lo, hi = t_first, t_last
    if part:
        m = next(m for m in marks if m["label"] == part[1])
        lo, hi = (t_first, m["start"]) if part[0] == "before" else (m["start"], t_last)
    waits = [m for m in marks if m["end"] > m["start"] and lo <= m["start"] < hi]
    cuts = [(m["start"] + KEEP_HEAD, m["end"] - KEEP_TAIL, m) for m in waits if m["end"] - m["start"] > KEEP_HEAD + KEEP_TAIL + 0.5]

    def out_t(t):  # source time -> output time, before holds
        x = t - lo
        for a, b, _ in cuts:
            if t > a:
                x -= min(t, b) - a
        return x

    natural = out_t(hi)
    extra = max(0.0, target - natural)
    weights = weights or {m["label"]: 1.0 for m in waits}
    wsum = sum(weights.values()) or 1.0
    freeze = sorted((min(m["end"] + hold_at, hi - 0.2), extra * weights.get(m["label"], 0) / wsum) for m in waits)
    if freeze_marks:  # hold on instant marks instead (e.g. the "Log intact" toast)
        fm = [m for m in marks if m["label"] in freeze_marks]
        freeze = [(m["start"], extra / len(fm)) for m in fm]
    freeze = [(ft, h) for ft, h in freeze if h > 0.01]

    def final_t(t):
        return out_t(t) + sum(h for ft, h in freeze if ft <= t)

    kept = [f for f in frames if lo <= f["t"] < hi and not any(a < f["t"] < b for a, b, _ in cuts)]
    lines = []
    for i, f in enumerate(kept):
        nxt = kept[i + 1]["t"] if i + 1 < len(kept) else min(hi, f["t"] + 1 / FPS)
        dur = max(out_t(nxt) - out_t(f["t"]), 0.0) + sum(h for ft, h in freeze if f["t"] <= ft < nxt)
        lines += [f"file '{(d / 'frames' / f['f']).as_posix()}'", f"duration {dur:.4f}"]
    lines.append(lines[-2])
    name = f"{scene}_{part[0] if part else 'all'}"
    lst = SEG / f"{name}.txt"
    lst.write_text("\n".join(lines), encoding="utf-8")
    total = max(final_t(hi), target)
    tags = []  # honest tag while a wait is shortened (sidebar, empty area)
    for a, b, m in cuts:
        s = final_t(a) - KEEP_HEAD + 0.2
        tags.append(f"drawtext=fontfile='{FONT}':text='Model wait cut  ({m['end'] - m['start']:.0f} s)':"
                    f"x=24:y=600:fontsize=24:fontcolor=white:box=1:boxcolor=0x30343c@0.92:boxborderw=14:"
                    f"enable='between(t,{s:.2f},{s + KEEP_HEAD - 0.2:.2f})'")
    out = SEG / f"{name}.mp4"
    vf = ",".join(["scale=1920:1080:flags=lanczos", *tags, f"tpad=stop_mode=clone:stop_duration={max(0, total - final_t(hi)) + 0.1:.3f}"])
    run([FF, "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-vf", vf, "-fps_mode", "cfr", *SEG_ENC, "-t", f"{total:.3f}", str(out)])
    anchors = {"start": 0.0}
    for m in waits:
        anchors[m["label"] + "-"] = final_t(m["start"])   # request sent
        anchors[m["label"]] = final_t(m["end"])           # answer shown
    print(f"  clip {name}: natural {natural:.1f}s, target {target:.1f}s -> {total:.1f}s")
    return {"file": out, "dur": total, "anchors": anchors}


def concat(parts, name):
    """Several segments -> one scene segment; anchors are shifted and merged."""
    if len(parts) == 1:
        return parts[0]
    lst = SEG / f"{name}_parts.txt"
    lst.write_text("\n".join(f"file '{p['file'].as_posix()}'" for p in parts), encoding="utf-8")
    out = SEG / f"{name}.mp4"
    run([FF, "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(out)])
    anchors, t = {}, 0.0
    for i, p in enumerate(parts):
        for k, v in p["anchors"].items():
            anchors.setdefault(k if k != "start" or i == 0 else f"part{i}", t + v)
        anchors[f"part{i}"] = t
        t += p["dur"]
    return {"file": out, "dur": t, "anchors": anchors}


# ------------------------------------------------------------------ the blocked-draft still (C3)
def blocked_still():
    """Terminal still of `python scripts/show_blocked.py --thread N` for the C2 thread (cached)."""
    png = B / "stills" / "blocked.png"
    if png.exists():
        return png
    png.parent.mkdir(parents=True, exist_ok=True)
    marks = json.loads((B / "rec" / f"c1c2_{TAKES['c1c2']}" / "marks.json").read_text())
    tid = max(t["id"] for t in marks["threads"])
    env = {**__import__("os").environ, "AITA_LOG_DIR": str(B / "demo" / "logs"), "PYTHONIOENCODING": "utf-8"}
    txt = run([PY, "scripts/show_blocked.py", "--thread", str(tid)], cwd=ROOT / "backend", env=env)
    blocks = txt.strip().split("\n=== ")
    last = ("=== " + blocks[-1]) if len(blocks) > 1 else blocks[-1]
    n = sum(1 for l in txt.splitlines() if l.startswith("--- attempt"))
    body = last.rsplit("\n", 1)[0] if last.rstrip().splitlines()[-1].endswith("blocked draft(s)") else last
    (B / "stills" / "blocked.txt").write_text(txt, encoding="utf-8")
    shown_more = len(blocks) > 1
    esc = lambda s: s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    rows = []
    for l in body.splitlines():
        cls = "h" if l.startswith("===") else "b" if l.startswith("--- attempt") else "s" if l.startswith("+++") else ""
        rows.append(f'<div class="{cls}">{esc(l) or "&nbsp;"}</div>')
    html = f"""<!doctype html><html><head><meta charset="utf-8"><style>
html,body{{margin:0;width:1920px;height:1080px;background:#0b0d12;font-family:"Cascadia Mono",Consolas,monospace}}
.win{{position:absolute;left:90px;top:70px;width:1740px;height:900px;background:#11141b;border:1px solid #2a2f3a;border-radius:14px;overflow:hidden;box-shadow:0 30px 80px rgba(0,0,0,.6)}}
.bar{{height:46px;background:#1a1e27;display:flex;align-items:center;padding:0 18px;color:#8b93a3;font:500 19px "Segoe UI",sans-serif;gap:10px}}
.dot{{width:13px;height:13px;border-radius:50%;background:#3a404c}}
.t{{padding:24px 30px;color:#d7dce5;font-size:23px;line-height:1.42;white-space:pre-wrap;word-break:break-word}}
.p{{color:#7ee0a8}} .h{{color:#8fb7ff}} .b{{color:#ffb35c;font-weight:600}} .s{{color:#7ee0a8;font-weight:600}} .m{{color:#6b7383}}
</style></head><body><div class="win"><div class="bar"><span class="dot"></span><span class="dot"></span><span class="dot"></span>&nbsp; Terminal · backend</div>
<div class="t"><div><span class="p">backend&gt;</span> python scripts/show_blocked.py --thread {tid}</div>{'<div class="m">… earlier turns of this thread …</div>' if shown_more else ''}{''.join(rows)}<div>&nbsp;</div><div>{n} blocked draft(s)</div></div></div>
<script>document.body.dataset.ready="1"</script></body></html>"""
    src = B / "stills" / "blocked.html"
    src.write_text(html, encoding="utf-8")
    run(["node", str(HERE / "render_still.js"), str(src), str(png)], cwd=HERE)
    return png


def zoom_still():
    """Info bar of the C2 answer, cropped from the clip's last frame and scaled up (about 1.7x)."""
    d = B / "rec" / f"c1c2_{TAKES['c1c2']}"
    meta = json.loads((d / "marks.json").read_text())
    last = json.loads((d / "frames.json").read_text())[-1]["f"]
    ib = meta["infobar"]
    w = ib["w"] + 120
    h = w * 9 / 16
    x = max(0, ib["x"] + ib["w"] / 2 - w / 2)
    y = min(1080 - h, max(0, ib["y"] + ib["h"] / 2 - h / 2))
    out = B / "stills" / "infobar_zoom.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    run([FF, "-y", "-i", str(d / "frames" / last), "-vf", f"crop={w:.0f}:{h:.0f}:{x:.0f}:{y:.0f},scale=1920:1080:flags=lanczos", str(out)])
    return out


# ------------------------------------------------------------------ demo scenes
# Cue anchors: {start of a cue's text (after "[Speaker] "): (anchor, offset s)}. Anchors: "start", "<label>-"
# (request sent), "<label>" (answer on screen), "partN" (start of the N-th part). Other cues are spread between.
CLIP_CUES = {
    "C1": {"The student says": ("start", 0.4), "The TA answers at tier 1": ("t1", 0.8),
           "Now the student says": ("t2-", -3.2), "No button is pressed": ("t2-", 0.3),
           "Look at the badge": ("t2", 2.8), "The info bar says": ("t2", 7.6),
           "The student is stuck again": ("t3", 2.8), "The planner saw": ("t3", 8.5)},
    "C2": {"Here the student": ("start", 0.4), "The model wrote": ("full", 0.8), "Look at the badges": ("full", 3.5),
           "Now look at the info bar": ("part1", 0.3)},
    "C4": {"This is a fact question": ("start", 0.4), "Facts are not solutions": ("fact", 0.8)},
    "C5": {"Now in Vietnamese": ("start", 0.3), "The TA answers in Vietnamese": ("vi", 0.8),
           "Then I switch": ("zh-", -5.5), "The answer is in Traditional": ("zh", 1.0)},
    "C3": {"Hi, I am": ("start", 0.3), "Here, the show blocked": ("start", 6.0), "And the Verify log": ("part1", 0.3)},
}


def demo(scene, target):
    c = scene["clip"]
    if c == "C1":
        return clip("c1c2", target, part=("before", "split"))
    if c == "C2":
        z = 15.0
        main = clip("c1c2", target - z, part=("after", "split"))
        return concat([main, still(zoom_still(), z, "c2_zoom", fade_in=False)], "C2")
    if c == "C4":
        return clip("c4", target)
    if c == "C5":
        return clip("c5", target, weights={"vi": 1.0, "zh": 1.4})
    if c == "C3":
        s = still(blocked_still(), 11.0, "c3_blocked", fade_out=False)
        return concat([s, clip("c3", target - 11.0, freeze_marks=["verify"])], "C3")
    raise ValueError(c)


# ------------------------------------------------------------------ subtitles
def srt_time(s):
    ms = int(round(s * 1000))
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


def place(scene, t0, seg):
    """Cue times for one scene: anchored cues fixed, the others spread by length between them."""
    texts = cues_for(scene)
    win_a, win_b = t0 + 0.3, t0 + max(scene["dur"], seg["dur"] - PAD) - 0.2  # a clip may run a little longer
    fixed = {}
    pre = f"[{scene['speaker']}] "
    for i, txt in enumerate(texts):
        flat = txt.replace("\n", " ")[len(pre):]
        for k, (a, off) in CLIP_CUES.get(scene["clip"], {}).items():
            if flat.startswith(k):
                fixed[i] = min(max(t0 + seg["anchors"][a] + off, win_a), win_b - 1.5)
    fixed.setdefault(0, win_a)
    pts = sorted(fixed.items()) + [(len(texts), win_b)]
    starts = [0.0] * len(texts)
    for (i, a), (j, b) in zip(pts, pts[1:]):
        w = [len(texts[k]) + 12 for k in range(i, j)]
        acc = a
        for k in range(i, j):
            starts[k] = acc
            acc += (b - a) * w[k - i] / sum(w)
    cues = []
    for k, txt in enumerate(texts):
        nxt = starts[k + 1] if k + 1 < len(texts) else win_b + 0.2
        cues.append((starts[k], min(starts[k] + CUE_MAX, nxt - 0.08), txt))
    return cues


def fmt(s):
    s = round(s, 1)
    return f"{int(s // 60)}:{s % 60:04.1f}"


def main():
    for p in (SEG, B / "stills"):
        p.mkdir(parents=True, exist_ok=True)
    scenes = parse_script()
    T, cues, t = [], [], 0.0
    for sc in scenes:
        target = sc["dur"] + PAD
        if sc["png"]:
            seg = still(PRES / "slides" / "png" / sc["png"], target, sc["id"])
        else:
            seg = demo(sc, target)
        sc["start"], sc["end"] = t, t + seg["dur"]
        cues += place(sc, t, seg)
        T.append(seg)
        t += seg["dur"]
        print(f"{sc['id']} {sc['speaker']:9s} {fmt(sc['start'])}-{fmt(sc['end'])}  {sc['png'] or sc['clip']}")

    srt = "\n".join(f"{i}\n{srt_time(a)} --> {srt_time(b)}\n{txt}\n" for i, (a, b, txt) in enumerate(cues, 1))
    (B / "final_presentation.srt").write_text(srt, encoding="utf-8")
    shutil.copy(B / "final_presentation.srt", HERE / "final_presentation.srt")

    lst = SEG / "timeline.txt"
    lst.write_text("\n".join(f"file '{seg['file'].as_posix()}'" for seg in T), encoding="utf-8")
    clean = B / "final_presentation_silent.mp4"
    run([FF, "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-an", *ENC, str(clean)])
    # relative paths: the subtitles filter cannot take a Windows drive colon unescaped
    run([FF, "-y", "-i", clean.name, "-vf", f"subtitles=final_presentation.srt:force_style='{STYLE}'", "-an", *ENC,
         "final_presentation_subtitled.mp4"], cwd=B)
    write_timing(scenes, t, len(cues))
    print(f"total {fmt(t)} ({t:.1f}s), {len(cues)} subtitles -> build/final_presentation_*.mp4")


def write_timing(scenes, total, ncues):
    rows = "\n".join(
        f"| {i} | {s['id']} | {s['speaker_raw'] if s['speaker_raw'] == s['speaker'] else s['speaker_raw'] + ' (' + s['speaker'] + ')'} "
        f"| {fmt(s['start'])} | {fmt(s['end'])} | {s['dur']} s | {s['screen']} |"
        for i, s in enumerate(scenes, 1))
    per = {}
    for s in scenes:
        per[s["speaker"]] = per.get(s["speaker"], 0) + s["dur"]
    takes = ", ".join(f"{k} take {v}" for k, v in TAKES.items())
    md = f"""# Final presentation video: timing

Silent video (no audio track) for the team to add their own voices. Total **{fmt(total)}** ({total:.1f} s), {len(scenes)} scenes, {ncues} subtitle cues.

- `build/final_presentation_silent.mp4`: no subtitles. Put the voice tracks on this one.
- `build/final_presentation_subtitled.mp4`: the same video with the script burned in as subtitles (`[Speaker] line`).
- [`final_presentation.srt`](final_presentation.srt): the subtitles; each cue is one spoken line from [`../script.md`](../script.md), timed inside its scene. Use it as a teleprompter: start speaking when your first cue appears.

Each scene starts at **Start**. Speak during the scene's script duration; the last {PAD:.0f} s of every scene is a silent pause before the next slide. In demo clips, the subtitles are timed to what happens on screen (badges, answers), so follow them there. `build/` is not in git (rebuild it, see below).

| # | Scene | Speaker | Start | End | Speech | On screen |
|---|---|---|---|---|---|---|
{rows}

Speech per speaker: {", ".join(f"{k} {v // 60}:{v % 60:02d}" for k, v in per.items())}.

## Notes for the speakers (what the recorded clips show)

- **S08 (C1)**: as planned. Turn 1 `Hint 1/3 · Direction`, turn 2 `Hint 2/3 · Specific hint (auto)` with info bar `Hint 2/3 (auto: still stuck)`, turn 3 `Hint 3/3 · Short example (auto)`. More hints is never clicked. The clip runs about 4 s longer than 40 s.
- **S11 (C2)**: the badges are `Hint 3/3 · Short example`, orange `Rewritten 1×` and purple `Revised by critic`; the reply has a 2-line example and a question, no full script. But the **output check passed the draft** (info bar: `Output check: passed first try | Judge: rewritten as a hint`); the judge (critic) blocked it for technical errors. Three takes (two in the thread, one with the More-hints fallback) all gave this. Quan: replace "The model wrote too much code, so the output check blocked the draft. Then the judge asked for a rewrite." with "The code rules passed the draft, but the judge found errors in it and asked for a rewrite." and say "It shows that the code check passed, and the judge verdict" instead of "how many drafts were blocked". The last 15 s of S11 is a zoom on the info bar.
- **S20 (C4)**: `Hint 1/3 · Direction`, all three labels in full with `[S4]`, `Judge: pass`, the S4 passage open.
- **S21 (C5)**: the Vietnamese reply says the reason must be Traditional Chinese (BERTScore); the zh-TW reply gives `score = 0.7 × F1_TIoU + 0.3 × F1_TEXT`, Traditional characters only, `Judge: pass`.
- **S22 (C3)**: terminal still of `show_blocked.py --thread 2` (the C1/C2 thread: 2 drafts blocked by the critic, the turn-2 and the C2 draft; the still shows the C2 one), then Verify log: `Log intact (28 records)`.

Clips used: {takes} (`build/rec/<clip>_<take>/`). The waits for the model are cut to {KEEP_HEAD + KEEP_TAIL:.1f} s with a "Model wait cut (N s)" tag; the rest of each demo scene is the answer held on screen.

## Rebuild (one command)

After re-rendering a slide PNG (for example the `[PENDING RE-RUN]` values on slides 11 and 16) or editing `script.md`, run from the repo root in Git Bash:

```sh
NODE_PATH="<Stage 1 repo>/docs/video/node_modules" "$HOME/anaconda3/envs/mandarin-speech2text/python.exe" docs/presentation/video/edit_final.py
```

It re-encodes every slide from `slides/png/`, re-cuts the clips from the recorded frames, rewrites the SRT, this file and both MP4s (about 5 min). No model server is needed. `NODE_PATH` (Playwright) is only needed if `build/stills/blocked.png` is missing. Change scene lengths in `script.md` (`### S13 · Quan · 30 s`); the subtitle text is the `>` quote of each scene. If [PENDING RE-RUN] text in S18 changes, the subtitles follow.

## Re-record a clip

Needs the Kaggle servers (or Ollama) and the demo stack:

1. Demo DB: copy `backend/data/aita.db` to `build/demo/aita_demo.db` and delete all rows of `chat_messages` and `chat_threads`.
2. Backend (from `backend/`): `AITA_DATABASE_PATH=<abs>/build/demo/aita_demo.db AITA_LOG_DIR=<abs>/build/demo/logs AITA_CRITIC_ENABLED=true python -m uvicorn app.main:app --port 8100`
3. Frontend: `npm ci` in `frontend/`, then `node docs/presentation/video/vite_demo.mjs` (port 5180, `/api` proxied to 8100).
4. From `docs/presentation/video/`: `NODE_PATH=... node record_final.js c1c2 <take>`, then `c4`, `c5`, `c3` (C3 last: it opens the C1/C2 thread and verifies the log). Each answer's badges and info bar are printed and saved in `checks.json`.
5. Delete `build/stills/` if the C2 thread changed, then rebuild with `python edit_final.py c1c2=<take> ...`.
"""
    (HERE / "TIMING.md").write_text(md, encoding="utf-8")


if __name__ == "__main__":
    main()
