#!/usr/bin/env python3
"""
virastar.py - ویرایش متن فارسی اینستاگرام: املا و نیم‌فاصله رو درست می‌کنه،
و کلیشه، لحن قاطی و جمله‌ی بلند رو نشون می‌ده تا خودت بازنویسی کنی.
نیم‌فاصله‌ی درست رو نگه می‌داره. به لینک، منشن و هشتگ دست نمی‌زنه.
این ابزار تشخیص هوش مصنوعی نیست و چنین نمره‌ای نمی‌ده.

  python3 virastar.py draft.txt --out clean.txt
"""
import argparse
import json
import os
import re
import statistics
import sys

from fa_text import ZWNJ, key, read_input, words

HERE = os.path.dirname(os.path.abspath(__file__))
FA = "آ-یءئؤ"
PROTECT = re.compile(r"https?://\S+|www\.\S+|[\w.+-]+@[\w-]+\.\w+|[@#][\w.\u200c]+|\{\{.*?\}\}")
FIXES = [
    ("حروف عربی به فارسی", re.compile("[يىك]"), lambda m: "ک" if m[0] == "ك" else "ی"),
    ("رقم عربی به فارسی", re.compile("[٠-٩]"), lambda m: "۰۱۲۳۴۵۶۷۸۹"[ord(m[0]) - 0x660]),
    ("حذف کشیده", re.compile(f"(?<=[{FA}])ـ+|ـ+(?=[{FA}])"), ""),
    ("نیم‌فاصله‌ی اضافه", re.compile(f"{ZWNJ}{{2,}}"), ZWNJ),
    ("نیم‌فاصله‌ی سرگردان", re.compile(rf"{ZWNJ}+(?=[\s.,،؛:!?؟]|$)|(?:(?<=\s)|^){ZWNJ}+", re.M), ""),
    ("نیم‌فاصله بعد از می/نمی", re.compile(rf"(?<![{FA}{ZWNJ}])(ن?می) +(?=[{FA}]{{2}})"), rf"\1{ZWNJ}"),
    ("نیم‌فاصله قبل از ها", re.compile(rf"(?<=[{FA}]) +(?=(?:ها|های|هایی|هام|هات|هاش|هامون|هاتون|هاشون)(?![{FA}{ZWNJ}]))"), ZWNJ),
    ("نیم‌فاصله قبل از ترین", re.compile(rf"(?<=[{FA}]) +(?=ترین(?![{FA}{ZWNJ}]))"), ZWNJ),
    ("نیم‌فاصله در «ه‌ی»", re.compile(rf"(?<=[{FA}]ه) +(?=ی(?![{FA}{ZWNJ}]))"), ZWNJ),
    ("علامت‌های فارسی", re.compile(rf"(?<=[{FA}])\s*(?:\?+|,+|;+)"), lambda m: {"?": "؟", ",": "،", ";": "؛"}[m[0].strip()[0]]),
    ("فاصله قبل از علامت", re.compile(rf"(?<=[{FA}\d]) +(?=[.،؛:!؟](?:\s|$|[{FA}]))"), ""),
    ("فاصله بعد از علامت", re.compile(rf"(?<=[،؛؟])(?=[{FA}\d])"), " "),
    ("علامت تکراری", re.compile(r"([!؟])\1+"), r"\1"),
    ("فاصله‌ی دوتایی", re.compile(r"(?<=\S) {2,}(?=\S)"), " "),
]
FORMAL = re.compile(r"(?<!\w)(?:است|می ?باشد|می ?باشند|هستند|نمایید|نموده|گردید|جهت|اگر|می ?شود|می ?کنند|می ?خواهم|آن ?ها)(?!\w)")
CASUAL = re.compile(r"(?<!\w)(?:رو|واسه|اگه|می ?شه|می ?خوام|می ?کنن|یه|اینا|اونا|دیگه|بهم|توی|چی|خونه)(?!\w)")


def fix(text):
    kept, log = [], {}

    def hide(m):
        kept.append(m[0])
        return f"\ue000{len(kept) - 1}\ue001"
    t = PROTECT.sub(hide, text)
    for name, rx, rep in FIXES:
        t, n = rx.subn(rep, t)
        if n:
            log[name] = n
    return re.sub("\ue000(\\d+)\ue001", lambda m: kept[int(m[1])], t), log


def review(text):
    with open(os.path.join(HERE, "kelishe.json"), encoding="utf-8") as f:
        terms = json.load(f)["terms"]
    k, notes = key(text), []
    for t in terms:
        if re.search(r"(?<!\w)" + " ?".join(re.escape(key(p)) for p in t["term"].split(ZWNJ)) + r"(?!\w)", k):
            notes.append(f"کلیشه: «{t['term']}». {t['fix']}")
    if FORMAL.search(k) and CASUAL.search(k):
        notes.append(f"لحن قاطیه: «{FORMAL.search(k)[0]}» کتابیه و «{CASUAL.search(k)[0]}» محاوره‌ای. یکی رو انتخاب کن.")
    if re.search(r"(?:فقط|صرفا) [^.!؟\n]{2,50}(?:نیست|نبود)[^.!؟\n]{0,5}[،,؛.] ?(?:بلکه|یه|یک)", k):
        notes.append("قالب «فقط X نیست، Y هست» زیادی تکراریه. مستقیم بگو چی هست.")
    sents = [len(words(s)) for s in re.split(r"[.!?؟…\n]+", text) if words(s)]
    if any(n > 25 for n in sents):
        notes.append(f"جمله‌ی {max(sents)} کلمه‌ای داری. بشکنش.")
    if len(sents) >= 5 and statistics.pstdev(sents) < 1.5:
        notes.append("طول همه‌ی جمله‌ها تقریباً یکیه. یکی دو تا رو کوتاه‌تر کن.")
    return notes


def main():
    ap = argparse.ArgumentParser(description="ویراستار فارسی")
    ap.add_argument("input", nargs="?", default="-")
    ap.add_argument("--out")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    clean, log = fix(read_input(a.input))
    notes = review(clean)
    if a.json:
        print(json.dumps({"text": clean, "fixed": log, "notes": notes}, ensure_ascii=False, indent=2))
    else:
        print(clean.rstrip() + "\n" + "-" * 50)
        print("درست شد: " + ("، ".join(f"{k} ({v})" for k, v in log.items()) or "چیزی لازم نبود"))
        for n in notes:
            print("- " + n)
    if a.out:
        with open(a.out, "w", encoding="utf-8") as f:
            f.write(clean)


if __name__ == "__main__":
    main()
