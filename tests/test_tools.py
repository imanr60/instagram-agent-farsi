"""python3 -m unittest discover tests"""
import json, os, subprocess, sys, tempfile, unittest
S = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "skills")
for d in ("ig-viral-fa", "ig-caption-fa", "ig-human-fa", "ig-reel-fa"):
    sys.path.insert(0, os.path.join(S, d))
import beats, caption, hookscore, swipe, virastar
from fa_text import ZWNJ, words
HOOKS = os.path.join(S, "ig-reel-fa", "hooks.json")


class T(unittest.TestCase):
    def test_examples_classify_as_themselves(self):
        f = swipe.load(HOOKS)
        with open(HOOKS, encoding="utf-8") as fh:
            hooks = json.load(fh)["hooks"]
        bad = [(h["id"], swipe.classify(h["example"], f)) for h in hooks if swipe.classify(h["example"], f)[0] != h["id"]]
        self.assertEqual(bad, [])

    def test_words(self):
        for t in ("می‌خوام", "می خوام", "۱۸,۰۰۰", "۱۸٬۰۰۰"):
            self.assertEqual(len(words(t)), 1, t)

    def test_hook_ranking(self):
        good = hookscore.run("هیچ‌کس بهت نمی‌گه ۳۰ تا ریلز اولت دیده نمی‌شه")
        bad = hookscore.run("سلام بچه‌ها امروز می‌خوام درباره‌ی ولاگ حرف بزنم")
        self.assertGreater(good[1], 70)
        self.assertLess(bad[1], 30)
        self.assertTrue(bad[3])

    def test_beats(self):
        r = beats.analyse("۱۸ میلیون ضرر کردم.\nیه بند قرارداد بود.\nهمون بند ۱۸ میلیون می‌ارزید.", target=10)
        self.assertEqual(len(r["beats"]), 3)
        self.assertTrue(any("لوپ داره" in n for n in r["notes"]))
        self.assertIsNone(beats.analyse("  \n"))

    def test_caption(self):
        r = caption.analyse("۳ تا کافه توی استانبول\n\nسیوش کن.\n#استانبول_گردی", keywords=["کافه", "می‌خوام"])
        c = {x["check"]: x["status"] for x in r["checks"]}
        self.assertEqual(c["یک درخواست"], "خوب")
        self.assertEqual(c["کلمه‌های جستجو"], "هشدار")
        r = caption.analyse("متن\n" + " ".join(f"#تگ{i}" for i in range(6)))
        self.assertEqual(r["verdict"], "باید درست بشه")

    def test_virastar(self):
        t, _ = virastar.fix("من مي خوام كتاب ها رو ببینم ,خوبه?? خونه ی ما می‌خوام @a_b https://x.com/a?b=1,2 #می_خوام 1,000 ۲.۵")
        z = ZWNJ
        self.assertEqual(t, f"من می{z}خوام کتاب{z}ها رو ببینم، خوبه؟ خونه{z}ی ما می{z}خوام @a_b https://x.com/a?b=1,2 #می_خوام 1,000 ۲.۵")
        self.assertEqual(virastar.fix(t)[0], t)
        self.assertEqual(virastar.fix("قدیمی خوب بود\n\nهتل ها")[0], f"قدیمی خوب بود\n\nهتل{z}ها")

    def test_num(self):
        for s, v in {"۴۱۲٬۰۰۰": 412000, "412K": 412000, "۱.۲M": 1200000, "۴۰ هزار": 40000, "": None, "11,000": 11000}.items():
            self.assertEqual(swipe.num(s), v, s)

    def test_cli(self):
        with tempfile.TemporaryDirectory() as d:
            p, o = os.path.join(d, "a.tsv"), os.path.join(d, "x", "s.md")
            with open(p, "w", encoding="utf-8") as f:
                f.write("account\tfollowers\tmedian\tviews\thook\n@a\t۴۸۰۰\t۱۱۰۰\t۴۱۲۰۰\tهیچ‌کس بهت نمی‌گه\n@b\t9\t\t500\tسلام\n")
            r = subprocess.run([sys.executable, os.path.join(S, "ig-viral-fa", "swipe.py"), p, "--out", o], capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn("37.5 برابر", r.stdout)
            self.assertTrue(os.path.exists(o))


if __name__ == "__main__":
    unittest.main()
