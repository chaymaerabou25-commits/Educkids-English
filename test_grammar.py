"""Run from the project root with python -m unittest -v test_grammar."""
import io
import json
from pathlib import Path
import runpy
import tempfile
import unittest
from unittest.mock import MagicMock, patch

from app.database import connection
from app.grammar import COURSES, defaults, variants, voice_clip
from app.services.progress import get_stats


class GrammarTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = runpy.run_path(str(Path(__file__).with_name("app.py")))["app"]
        cls.app.config["TESTING"] = True

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.enterContext(patch.object(connection, "DATABASE", str(Path(temp.name) / "test.db")))
        self.client = self.app.test_client()
        with self.client.session_transaction() as sess:
            sess["user"] = "Mia"
        self.first = "/courses/grammar/present-simple"
        self.second = "/courses/grammar/future-simple"

    def submit(self, slug, score):
        c = COURSES[slug]
        words = c["order"].split()
        with self.client.session_transaction() as sess:
            sess["grammar_voice"] = [slug] if score == 3 else []
        return self.client.post(f"/courses/grammar/{slug}/finish", data={
            "choice": c["choice"][0 if score >= 1 else 1],
            "word": words if score >= 2 else words[::-1],
            "adult": "no",
        })

    def test_pages_and_locks(self):
        page = self.client.get("/courses").get_data(as_text=True)
        self.assertIn("Learn with Foxy", page)
        self.assertNotIn("Story time", page)
        self.assertIn("Story time", self.client.get("/learn").get_data(as_text=True))
        for path in ("/lesson", "/games/reading", "/games", self.first):
            self.assertEqual(self.client.get(path).status_code, 200)
        self.assertEqual(self.client.get(self.second).status_code, 403)
        self.assertEqual(self.submit("future-simple", 3).status_code, 403)
        self.assertEqual(self.client.post("/api/generate-lesson", json={"grammar_course":"future-simple"}).status_code, 403)
        self.assertEqual(self.app.test_client().get(self.first).status_code, 302)

    def test_scores_and_replays(self):
        for stars in (0, 1, 2, 3, 1, 3):
            result = self.submit("present-simple", stars).get_json()
            self.assertEqual(result["stars"], stars)
            self.assertEqual(self.client.get(self.second).status_code, 200 if result["best"] >= 2 else 403)
        self.assertEqual(get_stats("Mia")["stars"], 3)
        self.assertEqual(self.submit("future-simple", 3).get_json()["best"], 3)
        self.assertEqual(self.submit("past-continuous", 2).get_json()["best"], 2)
        self.assertEqual(get_stats("Mia")["stars"], 8)
        with self.client.session_transaction() as sess:
            sess["user"] = "Tom"
        self.assertEqual(self.client.get(self.second).status_code, 403)
        self.assertEqual(get_stats("Tom")["stars"], 0)

    def check(self, answer, audio=b"sound"):
        with patch("app.grammar.get_gemini_client") as client:
            client.return_value.models.generate_content.return_value.text = json.dumps(answer)
            return self.client.post(self.first + "/check-voice", data={"audio": (io.BytesIO(audio), "v.webm", "audio/webm")})

    def test_voice_check(self):
        spoken = COURSES["present-simple"]["spoken"]
        wrong = self.check({"heard": "she plays", "correct": True}).get_json()
        self.assertFalse(wrong["correct"])  # mots manquants : refusé même si Gemini dit juste
        self.assertFalse(self.check({"heard": spoken, "correct": False}).get_json()["correct"])
        self.assertEqual(self.submit("present-simple", 2).get_json()["stars"], 2)
        self.assertTrue(self.check({"heard": spoken, "correct": True}).get_json()["correct"])
        with self.client.session_transaction() as sess:
            sess["grammar_voice"] = ["present-simple"]
        c = COURSES["present-simple"]
        result = self.client.post(self.first + "/finish", data={
            "choice": c["choice"][0], "word": c["order"].split()}).get_json()
        self.assertEqual(result["stars"], 3)
        again = self.client.post(self.first + "/finish", data={
            "choice": c["choice"][0], "word": c["order"].split()}).get_json()
        self.assertEqual(again["stars"], 2)  # la validation vocale ne sert qu'une fois

    def test_voice_check_errors(self):
        self.assertEqual(self.client.post(self.first + "/check-voice").status_code, 400)
        self.assertEqual(self.check({}, audio=b"").status_code, 400)
        with patch("app.grammar.get_gemini_client", side_effect=RuntimeError):
            reply = self.client.post(self.first + "/check-voice", data={"audio": (io.BytesIO(b"x"), "v.webm")})
        self.assertEqual(reply.status_code, 503)
        self.assertEqual(self.client.post(self.second + "/check-voice", data={"audio": (io.BytesIO(b"x"), "v.webm")}).status_code, 403)

    def test_incomplete_submission(self):
        self.assertEqual(self.client.post(self.first + "/finish", data={"stars": 3}).status_code, 400)

    def test_generated_and_fallback_examples(self):
        data = {"grammar_course": "present-simple"}
        course = COURSES[data["grammar_course"]]
        rows = [row[-1] for row in variants(course)]
        mock = MagicMock()
        with patch("app.grammar.get_gemini_client", return_value=mock):
            for supplied, expected in [(rows, rows), (["bad", *rows[1:]], [defaults(course)[0], *rows[1:]]),
                                       ({}, defaults(course))]:
                mock.models.generate_content.return_value.text = json.dumps(supplied)
                self.assertEqual(self.client.post("/api/generate-lesson", json=data).json["examples"], expected)
        with patch("app.grammar.get_gemini_client", side_effect=RuntimeError):
            self.assertEqual(self.client.post("/api/generate-lesson", json=data).json["examples"], defaults(course))

    def test_voice_request(self):
        voice_clip.cache_clear()
        self.addCleanup(voice_clip.cache_clear)
        text = COURSES["present-simple"]["spoken"]
        with patch.dict("os.environ", {"GEMINI_API_KEY": ""}):
            self.assertEqual(self.client.post(self.first + "/voice", data={"text":text}).status_code, 503)
        mock_audio = {"steps":[{"type":"model_output","content":[{"type":"audio","data":"UklGRg=="}]}]}
        with patch.dict("os.environ", {"GEMINI_API_KEY":"test"}), patch(
                "app.grammar.urlopen", return_value=io.BytesIO(json.dumps(mock_audio).encode())):
            self.assertEqual(self.client.post(self.first + "/voice", data={"text":text}).data, b"RIFF")
        self.assertEqual(self.client.post(self.first + "/voice", data={"text":"unknown"}).status_code, 400)
        with patch.dict("os.environ", {"GEMINI_API_KEY": "test"}), patch(
                "app.grammar.urlopen", side_effect=lambda *a, **k: io.BytesIO(json.dumps(mock_audio).encode())):
            for praise in ("Great job!", "Nice try! Listen and say it again."):
                self.assertEqual(self.client.post(self.first + "/voice", data={"text": praise}).data, b"RIFF")
