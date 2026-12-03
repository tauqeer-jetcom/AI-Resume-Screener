import csv
import tempfile
import unittest
from pathlib import Path

from project1 import ResumeProfile, Experience, export_results, extract_resume_text


class ResumeScreenerTests(unittest.TestCase):
    def test_profile_list_fields_default_to_empty(self):
        profile = ResumeProfile()
        self.assertEqual(profile.skills, [])
        self.assertEqual(profile.experiences, [])
        self.assertEqual(Experience().skills_used, [])

    def test_unsupported_resume_extension_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "resume.txt"
            path.write_text("sample", encoding="utf-8")
            with self.assertRaises(ValueError):
                extract_resume_text(path)

    def test_csv_export_writes_header_and_rows(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "reports" / "results.csv"
            export_results(
                [{"file": "candidate.pdf", "name": "Sample Candidate",
                  "score": 82.5, "details": {"evidence": ["Python"]}}],
                output,
            )
            with output.open(encoding="utf-8-sig", newline="") as file:
                rows = list(csv.DictReader(file))
            self.assertEqual(rows[0]["name"], "Sample Candidate")
            self.assertIn("Python", rows[0]["details"])


if __name__ == "__main__":
    unittest.main()
