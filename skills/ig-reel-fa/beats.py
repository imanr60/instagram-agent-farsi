#!/usr/bin/env python3
"""
beats.py - سناریوی ریلز رو قبل از ضبط زمان‌بندی می‌کنه.

زمان‌ها تخمینی‌ان. پیش‌فرض ۱۴۰ کلمه در دقیقه فقط نقطه‌ی شروعه: یه بار متنت رو بلند بخون،
زمان بگیر و عدد خودت رو با --wpm بده.

  python3 beats.py script.txt --target 30
  python3 beats.py script.txt --wpm 155
"""
import argparse
import json
import re
import sys

from fa_text import concrete, read_input, words

HOOK_MAX, BEAT_MAX, ABSTRACT_RUN = 3.0, 4.0, 3
STOP = set("و از به با در که این اون آن رو را یه یک تا هم من تو ما شما بود شد است هست برای واسه یا اگه ولی اما "
           "کن کرد کردم کنم کنی میشه شده دیگه خیلی همه هر چی چه نه داره دارم داری".split())


def split_beats(raw, wps):
    out = []
    for line in filter(None, (x.strip() for x in raw.splitlines())):
        if len(words(line)) / wps <= BEAT_MAX * 1.5:
            out.append(line)
            continue
        buf = ""
        for part in filter(None, (p.strip() for p in re.findall(r"[^.!?؟…]+[.!?؟…]*", line))):
            cand = f"{buf} {part}".strip()
            if buf and len(words(cand)) / wps > BEAT_MAX:
                out.append(buf)
                buf = part
            else:
                buf = cand
        if buf:
            out.append(buf)
    return [b for b in out if words(b)]


def analyse(raw, wpm=140, target=None):
    wps, clock, rows = wpm / 60, 0.0, []
    for i, t in enumerate(split_beats(raw, wps), 1):
        d = len(words(t)) / wps
        rows.append({"n": i, "start": round(clock, 1), "dur": round(d, 1), "text": t, "concrete": len(concrete(t))})
        clock += d
    if not rows:
        return None
    notes = []
    if rows[0]["dur"] > HOOK_MAX:
        notes.append(f"هوک {rows[0]['dur']} ثانیه‌ست. به {int(HOOK_MAX * wps)} کلمه یا کمتر برسونش.")
    if not rows[0]["concrete"]:
        notes.append("هوک عدد یا مبلغ نداره. اگه اسم خاص یا تصویر مشخصی داره، مشکلی نیست.")
    long = [r["n"] for r in rows if r["dur"] > BEAT_MAX]
    if long:
        notes.append(f"بخش {'، '.join(map(str, long))} بیشتر از ۴ ثانیه‌ست. جمله رو بشکن یا وسطش تصویر رو عوض کن.")
    run = 0
    for r in rows:
        run = 0 if r["concrete"] else run + 1
        if run == ABSTRACT_RUN:
            notes.append(f"بخش‌های {r['n'] - 2} تا {r['n']} هیچ عددی ندارن. یه عدد، اسم یا جزئیات واقعی اضافه کن.")
    f, l = (({w for w in words(rows[i]["text"]) if len(w) > 1} - STOP) for i in (0, -1))
    loop = sorted(f & l) if len(rows) > 1 else []
    notes.append(f"لوپ داره: «{'، '.join(loop[:3])}» از هوک آخرش هم تکرار شده." if loop else
                 "لوپ نداره. یه کلمه از هوک رو توی جمله‌ی آخر تکرار کن.")
    if target:
        diff = clock - target
        n = int(abs(diff) * wps)
        notes.append("طولش به هدف می‌خوره." if abs(diff) <= target * .1 else
                     f"{diff:.1f} ثانیه بلندتره، حدود {n} کلمه کم کن." if diff > 0 else
                     f"{-diff:.1f} ثانیه کوتاه‌تره. اگه حرفت کامله، همین‌طوری نگهش دار.")
    return {"wpm": wpm, "target": target, "seconds": round(clock, 1),
            "words": sum(len(words(r["text"])) for r in rows), "beats": rows, "notes": notes}


def main():
    ap = argparse.ArgumentParser(description="زمان‌بندی سناریوی ریلز")
    ap.add_argument("input", nargs="?", default="-")
    ap.add_argument("--wpm", type=float, default=140)
    ap.add_argument("--target", type=float)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    if a.wpm <= 0:
        ap.error("--wpm باید بزرگ‌تر از صفر باشه")
    r = analyse(read_input(a.input), a.wpm, a.target)
    if not r:
        sys.exit("سناریو خالیه.")
    if a.json:
        print(json.dumps(r, ensure_ascii=False, indent=2))
        return
    print(f"زمان‌بندی: {r['words']} کلمه، حدود {r['seconds']} ثانیه\n" + "=" * 50)
    for b in r["beats"]:
        m, s = divmod(b["start"], 60)
        print(f"[{int(m)}:{s:04.1f}] ({b['dur']}s) {b['text']}")
    print("-" * 50)
    for n in r["notes"]:
        print("- " + n)


if __name__ == "__main__":
    main()
