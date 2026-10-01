#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Narrow experiment: express one x86 bsrq idiom as target-neutral LLVM IR."""

import re
import sys
from pathlib import Path


def main() -> None:
    source = Path(sys.argv[1]).read_text()
    pattern = re.compile(
        r'(?m)^(  )(%\d+) = tail call i32 asm "bsrq \$1,\$\{0:q\}", '
        r'"=r,r,0,~\{dirflag\},~\{fpsr\},~\{flags\}"'
        r'\(i64 (%\d+), i32 -1\) #\d+, !dbg !\d+, !srcloc !\d+$'
    )

    def replace(match: re.Match[str]) -> str:
        indent, result, operand = match.groups()
        return (
            f"{indent}%bsr.clz = call i64 @llvm.ctlz.i64(i64 {operand}, i1 false)\n"
            f"{indent}%bsr.index = sub i64 63, %bsr.clz\n"
            f"{indent}{result} = trunc i64 %bsr.index to i32"
        )

    transformed, count = pattern.subn(replace, source)
    if count != 1:
        raise SystemExit(f"expected one bsrq idiom, found {count}")
    transformed = transformed.replace(
        "attributes #0 =",
        "declare i64 @llvm.ctlz.i64(i64, i1 immarg)\n\nattributes #0 =",
        1,
    )
    Path(sys.argv[2]).write_text(transformed)


if __name__ == "__main__":
    main()
