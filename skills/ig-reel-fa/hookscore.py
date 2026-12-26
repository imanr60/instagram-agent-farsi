#!/usr/bin/env python3
"""
hookscore.py - به خط اول ریلز (هوک) از پنج جهت نمره می‌ده و چند هوک رو رتبه‌بندی می‌کنه.

این ابزار پیش‌بینی ویو نیست. نسخه‌ی اصلی انگلیسی روی ۷۴ هوک واقعی تست شده بود: هوک‌های ضعیف
رو خوب تشخیص می‌داد، ولی بین هوک موفق و ناموفق یک سازنده تقریباً فرقی نمی‌دید.
این نسخه‌ی فارسی روی داده‌ی واقعی فارسی اعتبارسنجی نشده. باهاش هوک‌های ضعیف رو حذف کن،
و برای بقیه به نمودار ریتنشن خودت اعتماد کن.

  python3 hookscore.py hooks.txt          # هر خط یک هوک
  python3 hookscore.py --hook "متن هوک"
  python3 hookscore.py hooks.txt --json
"""
import argparse
import json
import re
import statistics
import sys

from fa_text import EMOJI_RE, concrete, is_number, key, read_input, words

STAKES = {key(w) for w in """
نکن نکنید نکنین نگو نده نزن نذار نرو نخر نباید هیچ هیچکس هیچوقت هیچکی هرگز اشتباه اشتباهه اشتباهات
غلط باختم ضرر ضررش خراب شکست پول پولم پولت هزینه مجانی رایگان مفت راز پنهان دروغ دروغه حقیقت واقعیت
بدترین بهترین متنفرم پشیمون پشیمونم حیف هدر الکی کلاهبرداری خطر خطرناک هشدار مشکل مشکلت ولی اما
بدون بهجای بجای قبل فقط هنوز دیگه اخراج حذف پاک ول ترک نشد نبود ندارم نداره نداری ندارن نشه کاش جز مگه
نمیدونستم نمیدونی کسی
""".split()}
OPENERS = ["سلام", "درود", "خب", "خوب", "بچه ها", "بچهها", "دوستان", "امروز", "راستش", "ببینید", "ببینین",
           "ببین", "میخوام", "میخواستم", "امیدوارم", "وقت بخیر", "همراهان", "عزیزان", "در این", "توی این"]
IMPERATIVES = {key(w) for w in "نکن بس بدزد کپی پاک امتحان ببین بخون سیو ذخیره بساز بنویس بفرست بردار شروع ول نگاه نخر نرو بخر برو".split()}
DEALBREAKERS = [
    (r"^\s*(?:صبر کن|وایسا|اسکرول نکن|رد نشو|نرو پایین)", "با «اسکرول نکن» شروع شده. به‌جای خواستن توجه، دلیلش رو بده."),
    (r"(?:تو|توی|در) این (?:ویدیو|ویدئو|ریلز|کلیپ)|(?:میخوام|قراره) (?:بهتون|براتون|بهت|برات|درباره|راجع)", "مقدمه‌چینی. حذفش کن و مستقیم برو سر اصل حرف."),
    (r"^\s*(?:سلام|درود|وقت بخیر)", "با سلام شروع شده. دو ثانیه‌ی اول جای سلام نیست."),
    (r"(?:^|\s)#\w+", "هشتگ توی هوک. جای هشتگ آخر کپشنه."),
]
YOU = re.compile(r"^(?:تو|شما|خودت|خودتون|بهت|برات|ازت|باهات|بهتون|براتون|داری|دارین|نداری|هستی|بودی|شدی|"
                 r"(?:پیج|ریلز|ریلزها|ریلزا|ویدیو|ویدیوها|کپشن|فالوورها|فالوورا|پول|وقت|کار|بیو|مشتری|مشکل|اول)ت|"
                 r"ن?می\w+(?:ی|ین|ید))$")
ME = re.compile(r"^(?:من|منو|خودم|برام|بهم|ازم|ما|\w{2,}م)$")
CHECKS = {"length": "طول", "specific": "مشخص بودن", "stakes": "چیزی در خطر", "front": "شروع قوی", "address": "مخاطب"}


def clamp(n):
    return max(0.0, min(100.0, n))


def tense(w):
    return w in STAKES or (w.startswith("نمی") and len(w) > 4)


def run(text):
    w, k = words(text), key(text)
    n = len(w)
    r = {}
    score = 100 if 4 <= n <= 12 else (100 - (4 - n) * 20 if n < 4 else 100 - (n - 12) * 11)
    r["length"] = (clamp(score), f"{n} کلمه، حدود {n / 2.33:.1f} ثانیه (هدف: ۴ تا ۱۲ کلمه)")

    c = concrete(text)
    r["specific"] = (clamp(45 + 30 * len(c)) if c else 15.0,
                     "عددها: " + "، ".join(c[:3]) if c else "عدد یا مبلغ نداره. اگه اسم خاص داره، این نمره رو جدی نگیر")

    s = sorted({x for x in w if tense(x)})
    r["stakes"] = ({0: 20.0, 1: 70.0}.get(len(s), 100.0), "، ".join(s[:4]) if s else "چیزی در خطر نیست")

    pos = next((i for i, x in enumerate(w) if tense(x) or is_number(x)), None)
    base = 30.0 if pos is None else 100.0 if pos <= 3 else 70.0 if pos <= 6 else 40.0
    weak = next((o for o in OPENERS if re.match(rf"\s*{o}\b", k)), None)
    r["front"] = (clamp(base - (30 if weak else 0)),
                  ("کلمه‌ی مهمی پیدا نشد" if pos is None else f"اولین کلمه‌ی مهم: کلمه‌ی {pos + 1}")
                  + (f"، شروع ضعیف با «{weak}»" if weak else ""))

    if any(YOU.match(x) for x in w):
        r["address"] = (100.0, "با مخاطب حرف می‌زنه")
    elif w and w[0] in IMPERATIVES:
        r["address"] = (90.0, "با فعل امری شروع شده")
    elif any(ME.match(x) for x in w):
        r["address"] = (70.0, "اول شخص")
    else:
        r["address"] = (35.0, "معلوم نیست با کی حرف می‌زنه")

    flags = [m for p, m in DEALBREAKERS if re.search(p, k)]
    if EMOJI_RE.search(text):
        flags.append("ایموجی توی هوک. جاش رو به کلمه بده.")
    vals = [v[0] for v in r.values()]
    overall = clamp(statistics.mean(vals) * .6 + min(vals) * .4 - 15 * len(flags))
    verdict = "قوی" if overall >= 70 and min(vals) >= 55 and not flags else "متوسط" if overall >= 50 else "ضعیف"
    return r, overall, verdict, flags


def main():
    ap = argparse.ArgumentParser(description="نمره‌ی هوک ریلز فارسی")
    ap.add_argument("input", nargs="?", default="-")
    ap.add_argument("--hook")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    lines = [a.hook] if a.hook else [x.strip() for x in read_input(a.input).splitlines() if x.strip()]
    if a.hook:
        sys.stdout.reconfigure(encoding="utf-8")
    if not lines:
        sys.exit("هوکی پیدا نشد.")
    rows = sorted(((h, *run(h)) for h in lines), key=lambda x: -x[2])
    if a.json:
        print(json.dumps([{"hook": h, "score": round(o, 1), "verdict": v, "flags": f,
                           "checks": {k: {"score": s, "detail": d} for k, (s, d) in r.items()}}
                          for h, r, o, v, f in rows], ensure_ascii=False, indent=2))
        return
    print("رتبه‌بندی هوک‌ها\n" + "=" * 50)
    for i, (h, r, o, v, f) in enumerate(rows, 1):
        print(f"\n{i}. {o:.0f} از ۱۰۰ ({v}): {h}")
        for k, (s, d) in r.items():
            if len(rows) == 1 or s == min(x[0] for x in r.values()):
                print(f"   - {CHECKS[k]}: {s:.0f} | {d}")
        for m in f:
            print(f"   ! {m}")
    if rows[0][2] < 50:
        print("\nبهترینش هم زیر ۵۰ شد. هنوز هوک رو پیدا نکردی، یکی دیگه بنویس.")


if __name__ == "__main__":
    main()
