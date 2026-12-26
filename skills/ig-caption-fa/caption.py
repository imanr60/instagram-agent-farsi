#!/usr/bin/env python3
"""
caption.py - کپشن فارسی رو چک می‌کنه و نشون می‌ده قبل از «... بیشتر» چی دیده می‌شه.
برش ۱۲۵ کاراکتر تقریبیه و به گوشی و فونت بستگی داره. با --truncate عوضش کن.

  python3 caption.py caption.txt --keywords "ولاگ سفر,زندگی در استانبول"
"""
import argparse
import json
import re
import sys

from fa_text import EMOJI_RE, ZWNJ, concrete, key, read_input

LIMIT, TRUNCATE, TAG_LIMIT = 2200, 125, 5
TAG_RE = re.compile(r"(?:^|(?<=\s))#[\w\u200c]+")
LINK_RE = re.compile(r"https?://\S+|\bwww\.\S+|\b[a-z0-9-]+\.(?:com|ir|co|io|net|org|me)/\S*", re.I)
ASKS = [
    (r"(?:کامنت|کامنتا|کامنتها) (?:کن|کنید|بذار|بگو|بنویس|بزار)|(?:تو|توی|زیر) کامنت|(?:بنویس|بنویسید) [«\"]", "کامنت"),
    (r"(?:دایرکت|دایرکتم|دی ?ام) (?:بده|بدید|بدین|کن|پیام)|(?:تو|توی) دایرکت", "دایرکت"),
    (r"(?:سیو|ذخیره)(?:ش|شو)? ?(?:رو )?(?:کن|کنید|کنین)", "سیو"),
    (r"(?:بفرست|بفرستش|شیر کن|به اشتراک بذار|برای (?:دوستت|کسی).{0,25}بفرست)", "ارسال"),
    (r"(?:فالو|دنبال)(?:م)? (?:کن|کنید|کنین)", "فالو"),
    (r"لینک.{0,12}بیو", "لینک بیو"),
    (r"(?:ورق بزن|سوایپ کن)", "ورق زدن"),
    (r"(?:تو|شما) (?:چی|چطور|کدوم)[^؟?\n]*[؟?]|نظرت چیه|کدومو? (?:انتخاب|ترجیح)", "سؤال"),
]
FILLER = {key(t) for t in "#viral #fyp #explore #explorepage #foryou #reels #love #follow #like4like #instagood "
          "#اکسپلور #وایرال #ریلز #فالو #لایک #اینستاگرام #اکسپلورر #ایران #ترند".split()}


def analyse(text, cut=TRUNCATE, keywords=()):
    t = text.strip()
    first = t.split("\n")[0].strip()
    window, k = t[:cut], key(t)
    tags = TAG_RE.findall(t)
    filler = [x for x in tags if key(x) in FILLER]
    links = LINK_RE.findall(t)
    asks = [n for p, n in ASKS if re.search(p, k)]
    emoji = EMOJI_RE.findall(t)
    out = []
    add = lambda s, n, d: out.append({"status": s, "check": n, "detail": d})

    add("رد" if not t or len(t) > LIMIT else "خوب", "طول", f"{len(t)} از {LIMIT} کاراکتر")
    if first.startswith(("#", "@")):
        add("رد", "خط اول", "با هشتگ یا منشن شروع شده")
    elif re.match(r"\s*(?:سلام|درود|وقت بخیر)", key(first)):
        add("هشدار", "خط اول", "با سلام شروع شده و جای هوک رو گرفته")
    elif len(first) > cut:
        add("هشدار", "خط اول", f"{len(first)} کاراکتره و وسط جمله بریده می‌شه")
    else:
        add("خوب", "خط اول", f"{len(first)} کاراکتر، کامل دیده می‌شه")
    add("خوب" if concrete(window) else "هشدار", "جزئیات مشخص",
        "عدد داره" if concrete(window) else "قبل از «بیشتر» عددی نیست. اگه اسم یا صحنه‌ی مشخصی داره، کافیه")
    if len(tags) > TAG_LIMIT:
        add("رد", "هشتگ", f"{len(tags)} تا، بیشتر از سقف {TAG_LIMIT}")
    elif filler:
        add("هشدار", "هشتگ", "کلی و بی‌اثر: " + " ".join(filler))
    else:
        add("خوب", "هشتگ", f"{len(tags)} تا")
    if any(ZWNJ in x for x in tags):
        add("هشدار", "نیم‌فاصله در هشتگ", "ممکنه هشتگ نصفه بشه. به‌جاش از _ استفاده کن")
    body = re.sub(r"(?:\s*#[\w\u200c]+)+\s*$", "", t)     # هشتگ‌های آخر کپشن سر جاشون هستن
    if TAG_RE.search(body[:cut]) and not first.startswith("#"):
        add("هشدار", "جای هشتگ", "توی بخش قابل‌دیدنه. ببرش آخر کپشن")
    add("هشدار" if links else "خوب", "لینک", "لینک توی کپشن کلیک نمی‌شه. ببرش بیو یا دایرکت" if links else "لینک مرده نداره")
    add("خوب" if len(asks) == 1 else "هشدار", "یک درخواست",
        asks[0] if len(asks) == 1 else "درخواستی پیدا نشد" if not asks else f"{len(asks)} درخواست: {'، '.join(asks)}. یکی رو نگه دار")
    dens = len(emoji) * 100 / max(len(t), 1)
    add("هشدار" if dens > 4 else "خوب", "ایموجی", f"{len(emoji)} تا")
    kws = [x.strip() for x in keywords if x.strip()]
    if kws:
        miss = [x for x in kws if key(x) not in k]
        add("خوب" if not miss else "هشدار" if len(miss) < len(kws) else "رد", "کلمه‌های جستجو",
            f"{len(kws) - len(miss)} از {len(kws)} هست" + (f". نیست: {'، '.join(miss)}" if miss else ""))
    st = {c["status"] for c in out}
    return {"visible": window, "truncated": len(t) > cut, "checks": out,
            "verdict": "باید درست بشه" if "رد" in st else "بازبینی کن" if "هشدار" in st else "آماده‌ست"}


def main():
    ap = argparse.ArgumentParser(description="بررسی کپشن فارسی")
    ap.add_argument("input", nargs="?", default="-")
    ap.add_argument("--truncate", type=int, default=TRUNCATE)
    ap.add_argument("--keywords", default="", help="با ویرگول جدا کن (, یا ،)")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    r = analyse(read_input(a.input), a.truncate, re.split("[,،]", a.keywords))
    if a.json:
        print(json.dumps(r, ensure_ascii=False, indent=2))
    else:
        print("چیزی که توی فید دیده می‌شه:\n" + "-" * 50)
        print(r["visible"] + (" ... بیشتر" if r["truncated"] else ""))
        print("-" * 50)
        for c in r["checks"]:
            print(f"[{c['status']}] {c['check']}: {c['detail']}")
        print(f"\nنتیجه: {r['verdict']}")
    sys.exit(1 if r["verdict"] == "باید درست بشه" else 0)


if __name__ == "__main__":
    main()
