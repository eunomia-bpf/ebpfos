#!/usr/bin/env python3
"""Check that MC identity and proof scope gate descriptor generation."""

import json
import pathlib
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools/componentizer/plan"))
from opcode_koperation import mc_instruction, validated_recipes  # noqa: E402


class GeneratorTest(unittest.TestCase):
    def test_pause_encoding(self):
        self.assertEqual(mc_instruction("pause"), ("PAUSE", bytes.fromhex("f390")))
        recipes = validated_recipes(pathlib.Path(__file__).with_name("recipes.json"))
        self.assertEqual(len(recipes), 1)
        self.assertEqual(recipes[0]["native"], bytes.fromhex("f39031c0"))

    def test_privileged_opcode_cannot_borrow_pause_proof(self):
        path = pathlib.Path(__file__).with_name("recipes.json")
        recipe = json.loads(path.read_text())[0]
        recipe.update(opcode="CLI", abi_asm="cli")
        with tempfile.TemporaryDirectory() as temporary:
            candidate = pathlib.Path(temporary) / "recipes.json"
            candidate.write_text(json.dumps([recipe]))
            with self.assertRaisesRegex(ValueError, "proof does not model"):
                validated_recipes(candidate)

    def test_rejects_unbound_encoding(self):
        with self.assertRaises(ValueError):
            mc_instruction("invlpg (%rax); cli")


if __name__ == "__main__":
    unittest.main()
