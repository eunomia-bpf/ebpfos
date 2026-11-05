"""Recover optimized LLVM IR for every module in an LTO kernel build."""

import argparse
import csv
import hashlib
from pathlib import Path
import shlex
import shutil
import subprocess


def digest(path):
    sha = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            sha.update(block)
    return sha.hexdigest()


def bitcode_for_object(build, object_path, out):
    source = build / object_path
    if source.read_bytes()[:4] == b"BC\xc0\xde":
        shutil.copyfile(source, out)
        return
    command_file = source.parent / ("." + source.name + ".cmd")
    saved = command_file.read_text().split(":=", 1)[1].split(" ; ", 1)[0]
    command = shlex.split(saved)
    if Path(command[0]).name != "clang" or "-c" not in command:
        raise RuntimeError(f"no Clang compile command for {object_path}")
    command[command.index("-o") + 1] = str(out)
    command.insert(1, "-emit-llvm")
    subprocess.run(command, cwd=build, check=True,
                   stdout=(out.parent / (out.stem + ".compile.log")).open("w"),
                   stderr=subprocess.STDOUT)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    build, out = args.build.resolve(), args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    for module in (build / "modules.order").read_text().splitlines():
        members = (build / module).with_suffix(".mod").read_text().splitlines()
        name = Path(module).with_suffix("").as_posix().replace("/", "__")
        folder = out / name
        folder.mkdir(exist_ok=True)
        bitcodes = []
        for index, member in enumerate(members):
            bitcode = folder / f"member-{index}.bc"
            bitcode_for_object(build, Path(member), bitcode)
            bitcodes.append(bitcode)
        linked = folder / "linked.o"
        command = ["ld.lld", "-m", "elf_x86_64", "-mllvm",
                   "-import-instr-limit=5", "--fatal-warnings", "-z",
                   "noexecstack", "--save-temps", "-r", "-o", linked,
                   *bitcodes]
        with (folder / "link.log").open("w") as log:
            subprocess.run([str(arg) for arg in command], cwd=build,
                           stdout=log, stderr=subprocess.STDOUT, check=True)
        optimized = folder / "linked.o.0.4.opt.bc"
        if not optimized.exists():
            raise RuntimeError(f"no optimized IR for {module}")
        with optimized.open('rb') as hash_input:
            rows.append((module, str(optimized), hashlib.file_digest(hash_input, 'sha256').hexdigest(),
                         ",".join(members)))
        print(f"{module}: {optimized}", flush=True)
    with (out / "modules.tsv").open("w", newline="") as stream:
        writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
        writer.writerow(("module", "optimized_ir", "sha256", "members"))
        writer.writerows(rows)
