#!/usr/bin/env python3
"""Replay saved Kbuild compile commands with the planner inventory plugin."""

import argparse
import os
from pathlib import Path
import shlex
import subprocess


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build", type=Path, required=True)
    parser.add_argument("--plugin", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("sources", nargs="+", help="kernel source paths relative to Kbuild root")
    args = parser.parse_args()
    build, plugin, out = (path.resolve() for path in
                          (args.build, args.plugin, args.out))
    inventory = out / "inventory"
    inventory.mkdir(parents=True, exist_ok=True)
    (out / "ir").mkdir(exist_ok=True)
    for source in args.sources:
        obj = Path(source).with_suffix(".o")
        saved = build / obj.parent / ("." + obj.name + ".cmd")
        line = saved.read_text().splitlines()[0].split(":=", 1)[1].split(" ; ", 1)[0]
        original = shlex.split(line)
        command = []
        skip = False
        for token in original:
            if skip:
                skip = False
            elif token == "-o":
                skip = True
            elif not token.startswith(("-fpass-plugin=", "-Wp,-MMD,")):
                command.append(token)
        target = out / "ir" / (str(obj).replace("/", "_") + ".ll")
        command += ["-fpass-plugin=" + str(plugin), "-emit-llvm", "-S", "-o", str(target)]
        env = dict(os.environ, P_PLAN_DIR=str(inventory))
        subprocess.run(command, cwd=build, env=env, check=True)
        print(f"{source}\t{target}")


if __name__ == "__main__":
    main()
