#!/usr/bin/env python3
"""Run against the scanner built by run.py: test.py results/e2-NAME/scan."""
import pathlib
import subprocess
import sys


def check(tool):
    fixture = pathlib.Path(__file__).with_name("fixture.c")
    output = subprocess.check_output([tool, str(fixture), "-std=gnu11"], text=True)
    actual = {(parts[1], parts[2]) for line in output.splitlines()
              if len(parts := line.split("\t")) == 8 and parts[0] == "pipe_inode_info"}
    assert {("head", "R"), ("tail", "W"), ("head", "RW"), ("tail", "R")} <= actual, actual
    print("field read, write and read/write classification: OK")
