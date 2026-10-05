#!/usr/bin/env python3
"""Build the pinned kernel with upstream Clang LTO and save linked LLVM IR."""

import argparse
import hashlib
from pathlib import Path
import shlex
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[3]
MODULES = ("BLK_DEV_RAM", "BLK_DEV_NULL_BLK", "DUMMY", "VETH")


def run(argv, log, cwd=None):
    with log.open("w") as output:
        subprocess.run([str(arg) for arg in argv], cwd=cwd, stdout=output,
                       stderr=subprocess.STDOUT, check=True)


def digest(path):
    sha = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            sha.update(block)
    return sha.hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--config", type=Path,
                        default=ROOT / ".build/kernel-x86_64/.config")
    parser.add_argument("--gitlink", help="pinned kernel commit to archive")
    parser.add_argument("--no-modules", action="store_true",
                        help="build only vmlinux for a minimal kernel config")
    parser.add_argument("--jobs", type=int, default=4)
    parser.add_argument("--reuse-build", action="store_true",
                        help="save LTO IR from an already completed pinned build")
    args = parser.parse_args()
    out = args.out.resolve()
    source, build = out / "kernel-src", out / "build"
    source.mkdir(parents=True, exist_ok=True)
    build.mkdir(parents=True, exist_ok=True)
    saved_gitlink = out / "gitlink.txt"
    gitlink = (saved_gitlink.read_text().strip() if args.reuse_build and
               saved_gitlink.exists() else args.gitlink or subprocess.check_output(
                   ["git", "ls-tree", "HEAD", "kernel"],
                   cwd=ROOT, text=True).split()[2])
    saved_gitlink.write_text(gitlink + "\n")
    if not (source / "Makefile").exists():
        with (out / "archive.tar").open("wb") as archive:
            subprocess.run(["git", "-C", str(ROOT / "kernel"), "archive", gitlink],
                           stdout=archive, check=True)
        run(["tar", "-xf", out / "archive.tar", "-C", source],
            out / "archive-extract.log")
        (out / "archive.tar").unlink()
    if not args.reuse_build:
        shutil.copyfile(args.config, build / ".config")
        config = source / "scripts/config"
        run([config, "--file", build / ".config", "-d", "LTO_NONE",
             "-e", "LTO_CLANG_FULL",
             *(argument for name in (() if args.no_modules else MODULES)
               for argument in ("-m", name))],
            out / "config-edit.log")
        run(["make", "-C", source, f"O={build}", "LLVM=1",
             "PAHOLE=" + str(ROOT / "scripts/pahole-globals.sh"),
             "LD=" + str(ROOT / "scripts/lld-native-vars.sh"), "olddefconfig"],
            out / "config.log")
        if "CONFIG_LTO_CLANG_FULL=y" not in (build / ".config").read_text():
            raise RuntimeError("upstream Clang full LTO was not selected")
        run(["nice", "-n", "10", "make", "-C", source, f"O={build}",
             "LLVM=1", "PAHOLE=" + str(ROOT / "scripts/pahole-globals.sh"),
             "LD=" + str(ROOT / "scripts/lld-native-vars.sh"), f"-j{args.jobs}", "bzImage",
             *([] if args.no_modules else ["modules"])],
            out / "build.log")
    saved = build / ".vmlinux.o.cmd"
    line = saved.read_text().splitlines()[0].split(" ; ", 1)[0]
    command = shlex.split(line.split(":=", 1)[1])
    command.insert(1, "--save-temps")
    linked = out / "lto-vmlinux.o"
    command[command.index("-o") + 1] = str(linked)
    (out / "lto-link-command.txt").write_text(shlex.join(command) + "\n")
    run(command, out / "lto-link.log", cwd=build)
    optimized = sorted(out.glob("lto-vmlinux.o.*.opt.bc"))
    if not optimized:
        raise RuntimeError("ld.lld did not save optimized whole-program IR")
    ir = optimized[-1]
    image = build / "arch/x86/boot/bzImage"
    (out / "inputs.txt").write_text(
        f"gitlink={gitlink}\nconfig_sha256={digest(build / '.config')}\n"
        f"image={image}\nimage_sha256={digest(image)}\n"
        f"vmlinux_ir={ir}\nvmlinux_ir_sha256={digest(ir)}\n"
        + subprocess.check_output(["clang", "--version"], text=True).splitlines()[0]
        + "\n")
    print(ir)


if __name__ == "__main__":
    main()
