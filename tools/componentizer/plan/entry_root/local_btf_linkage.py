#!/usr/bin/env python3
"""Make a private LLVM function's BTF FUNC linkage agree with its ELF linkage.

LLVM 18 retains the original global DISubprogram flag after IR internalization.
Only debug metadata is changed; LLVM instructions and function types are not.
"""
import argparse
import pathlib
import re


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=pathlib.Path)
    parser.add_argument("output", type=pathlib.Path)
    parser.add_argument("function")
    args = parser.parse_args()
    lines = args.source.read_text().splitlines(keepends=True)
    definitions = [line for line in lines if re.match(r"^define\b", line)
                   and re.search(r"@" + re.escape(args.function) + r"\(", line)]
    if len(definitions) != 1 or not re.search(r"\binternal\b", definitions[0]):
        parser.error("expected exactly one internal definition")
    marker = 'DISubprogram(name: "' + args.function + '"'
    matches = [i for i, line in enumerate(lines) if marker in line]
    if len(matches) != 1:
        parser.error("expected exactly one named debug subprogram")
    i = matches[0]
    if "DISPFlagLocalToUnit" not in lines[i]:
        old = "spFlags: DISPFlagDefinition"
        if lines[i].count(old) != 1:
            parser.error("unexpected debug subprogram flags")
        lines[i] = lines[i].replace(
            old, "spFlags: DISPFlagLocalToUnit | DISPFlagDefinition")
    args.output.write_text("".join(lines))


if __name__ == "__main__":
    main()
