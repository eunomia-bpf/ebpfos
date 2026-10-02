#!/usr/bin/env python3
"""Emit a diagnostic BPF entry for a C function with unused pointer inputs."""

import argparse
import gzip
from pathlib import Path
import re


def read_ir(path):
    if path.suffix == ".gz":
        with gzip.open(path, "rt") as stream:
            return stream.read()
    return path.read_text()


def wrapper(ir, name):
    match = re.search(r"^define [^\n]*\bi32 @" + re.escape(name) +
                      r"\(([^\n]*)\)[^\n]*\{\n(.*?)^\}", ir,
                      re.MULTILINE | re.DOTALL)
    if not match:
        raise ValueError(f"no i32 definition for {name}")
    arguments, body = match.groups()
    parameters = arguments.split(", ") if arguments else []
    if not parameters:
        raise ValueError("function has no pointer inputs")
    for parameter in parameters:
        value = re.search(r"(%[-\w.]+)$", parameter)
        if not parameter.startswith("ptr ") or not value:
            raise ValueError(f"non-pointer or unnamed input: {parameter}")
        if re.search(r"(?<![-\w.])" + re.escape(value[1]) + r"(?![-\w.])", body):
            raise ValueError(f"input is used: {value[1]}")
    types = ", ".join("void *" for _ in parameters)
    nulls = ", ".join("(void *)0" for _ in parameters)
    return ("// SPDX-License-Identifier: GPL-2.0\n"
            "/* Diagnostic entry: source IR proves each pointer input unused. */\n"
            "#define SEC(name) __attribute__((section(name), used))\n"
            f"extern int {name}({types});\n"
            "SEC(\"syscall\") int ops_provider(void *ctx)\n"
            "{\n"
            f"    return {name}({nulls});\n"
            "}\n"
            "char LICENSE[] SEC(\"license\") = \"GPL\";\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ir", type=Path, required=True)
    parser.add_argument("--function", required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(wrapper(read_ir(args.ir), args.function))


if __name__ == "__main__":
    main()
