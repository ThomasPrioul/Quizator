import json
import tempfile
import unittest
from pathlib import Path

from quizator import build_site

QUESTION = {"id": "q-1", "category": "Thème", "question": "Vrai ?", "choices": ["Oui", "Non"],
            "answer": "Oui", "explanation": "Parce que.", "sources": [{"title": "Source", "excerpt": "Extrait"}]}


class SiteTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        root = Path(self.temporary.name)
        self.theme, self.output, self.media = root / "theme", root / "dist", root / "medias"
        (self.theme / "css").mkdir(parents=True)
        self.media.mkdir()
        (self.theme / "icon.png").write_bytes(b"png")
        (self.theme / "css" / "theme.css").write_text(":root { --color-accent: red; }", "utf-8")
        (self.theme / "app.json").write_text(json.dumps({
            "id": "demo", "lang": "fr", "icon": {"src": "icon.png", "sizes": "64x64", "type": "image/png"},
            "theme_color": {"light": "#ffffff", "dark": "#000000"}, "stylesheets": ["css/theme.css"],
            "binary_choices": ["Oui", "Non"],
        }), "utf-8")
        (self.theme / "labels.json").write_text(json.dumps({
            "app": {"title": "Démo <quiz>", "short_name": "Démo", "brand_name": "Démo <quiz>"},
        }), "utf-8")

    def tearDown(self):
        self.temporary.cleanup()

    def test_builds_a_themed_offline_site_from_generic_questions(self):
        build_site(self.theme, self.output, [QUESTION], {}, self.media, {"notes/a.md": "# A"}, {"extra": 1})

        data = json.loads((self.output / "data.json").read_text("utf-8"))
        self.assertEqual((data["schema"], data["questions"], data["extra"]), (2, [QUESTION], 1))
        page = (self.output / "index.html").read_text("utf-8")
        self.assertIn("<title>Démo &lt;quiz&gt;</title>", page)
        self.assertIn("<strong>Démo &lt;quiz&gt;</strong>", page)
        self.assertIn('<link rel="stylesheet" href="./css/theme.css">', page)
        self.assertNotIn("{{", page)
        config = page.split('<script id="quizator-config" type="application/json">')[1].split("</script>")[0]
        self.assertNotIn("<", config)
        self.assertEqual(json.loads(config)["labels"]["app"]["title"], "Démo <quiz>")
        manifest = json.loads((self.output / "manifest.webmanifest").read_text("utf-8"))
        self.assertEqual((manifest["name"], manifest["icons"][0]["src"]), ("Démo <quiz>", "./icon.png"))
        self.assertTrue((self.output / "css" / "quiz.css").is_file())
        self.assertFalse((self.output / "app.json").exists())
        self.assertFalse((self.output / "labels").exists())
        worker = (self.output / "service-worker.js").read_text("utf-8")
        self.assertIn("demo-", worker)
        self.assertIn("./notes/a.md", worker)
        self.assertNotIn("__", worker)

    def test_builds_with_a_brand_logo(self):
        logo = "logo & titre.svg"
        (self.theme / logo).write_text("<svg></svg>", "utf-8")
        config_path = self.theme / "app.json"
        config = json.loads(config_path.read_text("utf-8"))
        config["brand_logo"] = logo
        config_path.write_text(json.dumps(config), "utf-8")

        build_site(self.theme, self.output, [QUESTION], {}, self.media)

        page = (self.output / "index.html").read_text("utf-8")
        self.assertIn('<strong><img class="brand-logo" src="./logo &amp; titre.svg" alt=""></strong>', page)
        self.assertIn('aria-label="Accueil du quiz"', page)
        self.assertTrue((self.output / logo).is_file())
        self.assertIn(logo, (self.output / "service-worker.js").read_text("utf-8"))

    def test_home_places_play_all_next_to_themes_without_redundant_text(self):
        build_site(self.theme, self.output, [QUESTION], {}, self.media)

        page = (self.output / "index.html").read_text("utf-8")
        heading = page.split('<div class="home-heading">', 1)[1].split("</div>", 1)[0]
        summary = page.split('<div class="home-summary">', 1)[1].split("</div>", 1)[0]
        overall = page.split('<div class="overall">', 1)[1].split('<div class="home-heading">', 1)[0]
        score_line = overall.split('<div class="overall-score-line">', 1)[1].split("</div>", 1)[0]
        self.assertIn('id="play-all"', heading)
        self.assertIn("<h2>Choisir un thème</h2>", heading)
        self.assertNotIn("Questions réussies / total", heading)
        self.assertNotIn('class="home-intro"', page)
        self.assertIn('id="home-title"', summary)
        self.assertIn('<div class="overall">', summary)
        self.assertIn('class="overall-label"', score_line)
        self.assertIn('id="overall-score"', score_line)
        self.assertIn('id="overall-detail"', overall)

    def test_rejects_invalid_brand_logos(self):
        config_path = self.theme / "app.json"
        config = json.loads(config_path.read_text("utf-8"))
        for logo in ("", "absent.svg", None, 42):
            with self.subTest(logo=logo):
                config_path.write_text(json.dumps(config | {"brand_logo": logo}), "utf-8")
                with self.assertRaisesRegex(ValueError, "brand_logo"):
                    build_site(self.theme, self.output, [QUESTION], {}, self.media)

    def test_rejects_questions_breaking_the_theme_contract(self):
        cases = (
            QUESTION | {"choices": ["Vrai", "Faux"], "answer": "Vrai"},
            QUESTION | {"image": "absente"},
            QUESTION | {"context_before_answer": ""},
            QUESTION | {"sources": [{"title": "Source"}]},
        )
        for question in cases:
            with self.subTest(question=question), self.assertRaises(ValueError):
                build_site(self.theme, self.output, [question], {}, self.media)


if __name__ == "__main__":
    unittest.main()