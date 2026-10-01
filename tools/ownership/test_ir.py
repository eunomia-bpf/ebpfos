#!/usr/bin/env python3
"""Test typed field zero, address escape, operation table and lock scope."""
import os
import pathlib
import subprocess
import sys
import tempfile

plugin = pathlib.Path(sys.argv[1]).resolve()
fixture = pathlib.Path(__file__).with_name("ir_fixture.c")
with tempfile.TemporaryDirectory() as directory:
    env = dict(os.environ, E2_OWNERSHIP_DIR=directory)
    subprocess.run(["clang", "-O2", "-g", f"-fpass-plugin={plugin}", "-c",
                    str(fixture), "-o", str(pathlib.Path(directory) / "fixture.o")],
                   check=True, env=env)
    lines = (pathlib.Path(directory) / "ir_fixture.c.tsv").read_text().splitlines()
    assert any("\taccess\t" in s and "\thead\tR\texact\t" in s for s in lines)
    assert any("\taccess\t" in s and "\ttail\tW\texact\t" in s for s in lines)
    assert any("\tescape\t" in s and "\ttail\tconsume\t" in s for s in lines)
    assert any("\ttable\t" in s and "\te2_fops\t0\te2_read" in s for s in lines)
    assert any("\taccess\t" in s and "candidate:mutex" in s for s in lines)
print("IR field, escape, table and lock candidate: OK")
