#!/usr/bin/env python3
"""
swipe.py - ریلزهایی که جمع کردی رو بر اساس «چند برابر حالت عادی همون پیج» رتبه‌بندی می‌کنه.

ورودی فایل TSV (ستون‌ها با Tab جدا) با این سرستون‌هاست:
  account  followers  median  views  hook
median یعنی ویوی معمول همون پیج. اگه برای ردیفی نباشه، ضریب اون ردیف حساب نمی‌شه.

  python3 swipe.py captured.tsv --out swipe.md
"""
import argparse
import json
import os
import re
import statistics
import sys

from fa_text import key, read_input, words

HERE = os.path.dirname(os.path.abspath(__file__))
REEL = os.path.join(HERE, "..", "ig-reel-fa")
sys.path.append(REEL)
try:
    from hookscore import run as score_hook
except ImportError:
    score_hook = None


def load(path):
    try:
        with open(path, encoding="utf-8") as f:
            d = json.load(f)
    except OSError:
        return []
    by = {h["id"]: h for h in d["hooks"]}
    return [(i, by[i]["name"], re.compile(by[i]["match"])) for i in d["classify_order"]]


def classify(hook, formulas):
    k = key(hook)
    return next(((i, n) for i, n, p in formulas if p.search(k)), (None, "نامشخص"))


def num(s):
    """۴۱۲٬۰۰۰ و 412K و ۱.۲M و «۴۰ هزار» رو می‌فهمه."""
    m = re.match(r"\s*([\d,.]+)\s*(k|m|هزار|میلیون)?", key(s or ""))
    if not m or not re.search(r"\d", m[1]):
        return None
    mult = {"k": 1e3, "هزار": 1e3, "m": 1e6, "میلیون": 1e6}.get(m[2], 1)
    raw = m[1].replace(",", "")
    if mult == 1:
        raw = raw.replace(".", "")
    try:
        return int(float(raw) * mult)
    except ValueError:
        return None


def rows_from(raw, formulas):
    lines = [x for x in raw.splitlines() if x.strip()]
    if not lines:
        return []
    head = [c.strip().lower() for c in lines[0].split("\t")]
    if "views" not in head or "hook" not in head:
        sys.exit("سرستون لازمه: account, followers, median, views, hook (با Tab جدا)")
    out = []
    for line in lines[1:]:
        r = dict(zip(head, (c.strip() for c in line.split("\t"))))
        v, m = num(r.get("views")), num(r.get("median"))
        if not v or not r.get("hook"):
            print(f"رد شد (ویو یا هوک نداره): {line}", file=sys.stderr)
            continue
        i, n = classify(r["hook"], formulas)
        out.append({"account": r.get("account", ""), "views": v, "median": m, "x": round(v / m, 1) if m else None,
                    "hook": r["hook"], "id": i, "formula": n, "words": len(words(r["hook"])),
                    "score": round(score_hook(r["hook"])[1]) if score_hook else None})
    return sorted(out, key=lambda r: -(r["x"] or 0))


def report(rows):
    accounts = len({r["account"] for r in rows})
    ranked = [r for r in rows if r["x"]]
    L = ["# فایل ایده‌ها (swipe)", "", f"{len(rows)} ریلز از {accounts} پیج", ""]
    for r in rows:
        L.append(f"- **{r['x']} برابر** | " if r["x"] else "- **بدون میانه** | ")
        L[-1] += (f"{r['account']} | {r['views']:,} ویو | " + (f"#{r['id']} " if r["id"] else "") + r["formula"]
                  + (f" | نمره‌ی هوک {r['score']}" if r["score"] is not None else "") + f"\n  «{r['hook']}»")
    if len(ranked) >= 6:
        n = len(ranked) // 3
        top, low = ranked[:n], ranked[-n:]
        cnt = {}
        for r in top:
            cnt[r["formula"]] = cnt.get(r["formula"], 0) + 1
        L += ["", "## الگوها", "- فرمول‌های یک‌سوم بالا: " + "، ".join(f"{k} ×{v}" for k, v in sorted(cnt.items(), key=lambda x: -x[1])),
              f"- میانه‌ی طول هوک: بالا {statistics.median(r['words'] for r in top):g} کلمه، پایین {statistics.median(r['words'] for r in low):g} کلمه"]
    L += ["", f"- هوک‌های نامشخص: {sum(r['id'] is None for r in rows)}. خودت بخونشون، شاید فرمول تازه‌ای باشن."]
    if len(rows) < 40 or accounts < 6:
        L.append("- **نمونه کوچیکه.** این‌ها سرنخن، نه نتیجه‌ی قطعی. به ۴۰ ریلز از ۶ پیج برسون.")
    return "\n".join(L) + "\n"


def main():
    ap = argparse.ArgumentParser(description="رتبه‌بندی ریلزهای جمع‌آوری‌شده")
    ap.add_argument("input", nargs="?", default="-")
    ap.add_argument("--hooks", default=os.path.join(REEL, "hooks.json"))
    ap.add_argument("--out")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    raw = read_input(a.input)
    formulas = load(a.hooks)
    if not formulas:
        print("توجه: hooks.json پیدا نشد (ig-reel-fa نصب نیست)، پس فرمول‌ها اسم‌گذاری نمی‌شن.", file=sys.stderr)
    rows = rows_from(raw, formulas)
    if not rows:
        sys.exit("ردیف قابل‌استفاده‌ای نبود.")
    print(json.dumps(rows, ensure_ascii=False, indent=2) if a.json else report(rows))
    if a.out:
        p = os.path.abspath(os.path.expanduser(a.out))
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8") as f:
            f.write(report(rows))


if __name__ == "__main__":
    main()
