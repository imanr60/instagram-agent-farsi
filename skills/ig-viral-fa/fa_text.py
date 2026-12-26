"""fa_text.py - ابزار مشترک متن فارسی. همین فایل در چند اسکیل کپی شده تا هر کدوم تنها هم کار کنه."""
import re

ZWNJ = "\u200c"
_DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩٬٫", "01234567890123456789,.")
_LETTERS = str.maketrans({"ي": "ی", "ى": "ی", "ك": "ک", "ۀ": "ه", "أ": "ا", "إ": "ا", "ـ": None})
_MARKS = re.compile(r"[\u064b-\u065f\u0670]")
WORD_RE = re.compile(r"[\w$%]+(?:\.\d+)?")
EMOJI_RE = re.compile(r"[\U0001F300-\U0001FAFF\u2600-\u27BF]")


def key(text):
    """شکل یکدست برای مقایسه: رقم لاتین، حروف فارسی، بدون اعراب و نیم‌فاصله. فقط برای تطبیق، نه نمایش."""
    t = _MARKS.sub("", text.translate(_LETTERS)).translate(_DIGITS)
    return t.replace(ZWNJ, "").replace("\u200d", "").lower()


def words(text):
    """کلمه‌ها. «می‌خوام» یک کلمه است و «۱۸,۰۰۰» هم یکی."""
    t = re.sub(r"(?<=\d),(?=\d)", "", key(text))
    t = re.sub(r"\b(ن?می) (?=\w)", r"\1", t)        # «می خوام» هم یک کلمه حساب می‌شه
    return WORD_RE.findall(t)


# «یه/یک» و «اول» عمداً نیستن، چون بیشتر وقت‌ها عدد واقعی نیستن. «نه» هم با «نه» منفی قاطی می‌شه.
NUMBERS = set("صفر دو سه چهار چار پنج شیش شش هفت هشت ده یازده دوازده سیزده چهارده پونزده پانزده "
              "شونزده شانزده هفده هجده نوزده بیست سی چهل پنجاه شصت هفتاد هشتاد نود صد دویست سیصد "
              "پونصد پانصد هزار میلیون میلیارد نصف دوبرابر سهبرابر".split())
MONEY = set("تومن تومان تومنی ریال دلار یورو لیر درهم درصد".split())


def is_number(token):
    if re.search(r"\d", token):
        return True
    base = token[:-2] if token.endswith("تا") and len(token) > 3 else token
    return base in NUMBERS or token in MONEY


def concrete(text):
    """عدد، مبلغ و درصد. اسم خاص رو نمی‌شناسه چون فارسی حرف بزرگ نداره."""
    return [w for w in words(text) if is_number(w)]


def read_input(path):
    import sys
    for s in (sys.stdout, sys.stderr, sys.stdin):
        if hasattr(s, "reconfigure"):
            s.reconfigure(encoding="utf-8")
    if path == "-":
        return sys.stdin.read()
    with open(path, encoding="utf-8-sig") as f:
        return f.read()
