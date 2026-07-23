"""
Unit tests for Document Loading and Text Extraction Layer.
"""

import os
import tempfile
import unittest
from rpi.parser import ResumeParser
from rpi.models.document import TextDocument
from rpi.exceptions import ValidationException, UnsupportedFileException

class TestDocumentExtraction(unittest.TestCase):

    def setUp(self):
        self.parser = ResumeParser()
        self.test_dir = tempfile.mkdtemp()

    def test_txt_extraction(self):
        txt_path = os.path.join(self.test_dir, "sample.txt")
        with open(txt_path, "w", encoding="utf-8") as f:
            f.write("John Doe\nSoftware Engineer\n5 years of experience in Python.")

        doc = self.parser.parse(txt_path)
        from rpi.models.resume_document import ResumeDocument
        self.assertIsInstance(doc, ResumeDocument)

    def test_empty_file_validation(self):
        empty_path = os.path.join(self.test_dir, "empty.txt")
        with open(empty_path, "w", encoding="utf-8") as f:
            pass

        with self.assertRaises(ValidationException):
            self.parser.parse(empty_path)

    def test_unsupported_file_format(self):
        unsupported_path = os.path.join(self.test_dir, "sample.exe")
        with open(unsupported_path, "w") as f:
            f.write("test")

        with self.assertRaises(UnsupportedFileException):
            self.parser.parse(unsupported_path)

    def test_missing_file(self):
        missing_path = os.path.join(self.test_dir, "non_existent.pdf")
        with self.assertRaises(ValidationException):
            self.parser.parse(missing_path)

if __name__ == "__main__":
    unittest.main()
