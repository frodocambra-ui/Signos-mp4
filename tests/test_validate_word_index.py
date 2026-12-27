#!/usr/bin/env python3
"""Tests del validador de índice. Ejecutar desde la raíz del repo:

  python3 -m unittest discover -s tests -v
"""
import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "validate-word-index.py"
spec = importlib.util.spec_from_file_location("validate_word_index", SCRIPT)
validator = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = validator
spec.loader.exec_module(validator)


def make_repo(tmp: Path, splits: dict, videos: dict | None = None,
              manifest: dict | None = None, palabras: dict | None = None):
    indexes = tmp / "indexes"
    indexes.mkdir(parents=True, exist_ok=True)
    for name, names in splits.items():
        (indexes / f"{name}.json").write_text(
            json.dumps(names, ensure_ascii=False), encoding="utf-8")
    (indexes / "manifest.json").write_text(json.dumps(
        manifest if manifest is not None
        else {k: len(v) for k, v in splits.items()}), encoding="utf-8")
    if palabras is not None:
        (indexes / "palabras.json").write_text(
            json.dumps(palabras, ensure_ascii=False), encoding="utf-8")
    for folder_rel, names in (videos or {}).items():
        folder = tmp / folder_rel
        folder.mkdir(parents=True, exist_ok=True)
        for name in names:
            (folder / f"{name}.mp4").write_bytes(b"fake")
    return tmp, indexes


class ValidateWordIndexTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())

    def test_ok_counts_and_folders(self):
        splits = {"lse-palabras": ["adios", "gracias", "hola"]}
        root, indexes = make_repo(
            self.tmp, splits,
            videos={"videos/lse/palabras": ["adios", "gracias", "hola"]},
            palabras={"lse": ["adios", "gracias", "hola"]})
        report = validator.validate(root, indexes)
        self.assertEqual(report["counts"], {"lse-palabras": 3})
        self.assertTrue(report["folder_checked"])
        self.assertEqual(report["errors"], [])

    def test_duplicates_exact_case_and_accents(self):
        splits = {"lse-palabras": ["cafe", "café", "hola", "hola", "Hola"]}
        root, indexes = make_repo(self.tmp, splits)
        report = validator.validate(root, indexes)
        joined = "\n".join(report["errors"])
        self.assertIn("duplicados exactos", joined)
        self.assertIn("duplicados por acentos", joined)

    def test_enye_and_cedilla_are_not_collisions(self):
        # N/Ñ y C/Ç son letras distintas del abecedario, no duplicados.
        splits = {"lse-abecedario": ["C", "N", "Ñ"],
                  "lsc-abecedario": ["C", "Ç"]}
        root, indexes = make_repo(self.tmp, splits)
        report = validator.validate(root, indexes)
        self.assertEqual(report["errors"], [])

    def test_broken_names(self):
        splits = {"lse-palabras": ["bien", "con espacio", "doble--guion",
                                   "guion_bajo", "hola.mp4", "-mal"]}
        root, indexes = make_repo(self.tmp, splits)
        report = validator.validate(root, indexes)
        broken = [e for e in report["errors"] if "nombre roto" in e]
        self.assertEqual(len(broken), 5)

    def test_non_ascii_is_warning_not_error(self):
        splits = {"lse-palabras": ["año", "hola"]}
        root, indexes = make_repo(self.tmp, splits)
        report = validator.validate(root, indexes)
        self.assertEqual(report["errors"], [])
        self.assertTrue(any("no ASCII" in w for w in report["warnings"]))

    def test_manifest_mismatch(self):
        splits = {"lse-palabras": ["hola"]}
        root, indexes = make_repo(self.tmp, splits,
                                  manifest={"lse-palabras": 901})
        report = validator.validate(root, indexes)
        self.assertTrue(any("manifest lse-palabras=901" in e
                            for e in report["errors"]))

    def test_folder_mismatch_both_ways(self):
        # Como LSC el 27-12: vídeos nuevos en la carpeta sin indexar.
        splits = {"lsc-palabras": ["hola", "zoo"]}
        root, indexes = make_repo(
            self.tmp, splits,
            videos={"videos/lsc/palabras": ["a-baix-avall", "hola"]})
        report = validator.validate(root, indexes)
        joined = "\n".join(report["errors"])
        self.assertIn("vídeos sin indexar ['a-baix-avall']", joined)
        self.assertIn("indexadas sin vídeo ['zoo']", joined)

    def test_palabras_json_mismatch(self):
        splits = {"lse-palabras": ["adios", "hola"]}
        root, indexes = make_repo(self.tmp, splits,
                                  palabras={"lse": ["hola"]})
        report = validator.validate(root, indexes)
        self.assertTrue(any("palabras.json" in e for e in report["errors"]))

    def test_critical_missing_is_warning(self):
        splits = {"lsf-palabras": ["bonjour", "merci"]}
        root, indexes = make_repo(self.tmp, splits)
        report = validator.validate(root, indexes)
        self.assertIn("de-rien", report["critical_missing"]["lsf-palabras"])
        self.assertEqual(report["errors"], [])

    def test_extra_folder_with_mp4_warns_about_rglob(self):
        splits = {"lse-palabras": ["hola"]}
        root, indexes = make_repo(
            self.tmp, splits,
            videos={"videos/lse/palabras": ["hola"],
                    "videos/asl/palabras": ["hello"]})
        report = validator.validate(root, indexes)
        self.assertTrue(any("videos/asl/palabras" in w
                            for w in report["warnings"]))

    def test_same_video_two_names_warns(self):
        splits = {"lse-palabras": ["feliz-navidad", "hola"]}
        root, indexes = make_repo(
            self.tmp, splits,
            videos={"videos/lse/palabras": ["feliz-navidad", "hola"]})
        report = validator.validate(root, indexes, hashes=True)
        self.assertTrue(any("mismo vídeo con dos nombres" in w
                            for w in report["warnings"]))

    def test_no_videos_folder_is_explicit(self):
        splits = {"lse-palabras": ["hola"]}
        root, indexes = make_repo(self.tmp, splits)
        report = validator.validate(root, indexes)
        self.assertFalse(report["folder_checked"])
        self.assertTrue(any("sin carpeta videos/" in w
                            for w in report["warnings"]))


if __name__ == "__main__":
    unittest.main()
