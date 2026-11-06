"""Replay real cached or retained guest exports through old/current collectors."""
import argparse
import ast
import gzip
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
spec = importlib.util.spec_from_file_location("export_comparison", Path(__file__).with_name("compare.py"))
comparison = importlib.util.module_from_spec(spec)
spec.loader.exec_module(comparison)


def worker(args):
    from tools.aot import export
    receipt = json.loads(args.producer.read_text())
    command = receipt["command"][:]
    producer_run = Path(command[command.index("--run")+1])
    def set_option(name, value):
        command[command.index("--"+name)+1] = str(value)
    folder = args.output/"objects/batch-000"
    folder.mkdir(parents=True, exist_ok=True)
    set_option("run", args.output/"run/batch-000")
    set_option("output", folder/"objects")
    command += ["--cache", str(args.output/"cache" if args.replay_raw else args.cache)]
    if args.revision:
        text = subprocess.check_output(["git", "show", args.revision+":tools/aot/export.py"], cwd=ROOT)
        tree = ast.parse(text)
        functions = ast.Module(body=[node for node in tree.body if isinstance(node, ast.FunctionDef)
                                      and node.name in ("export_units", "_collect")], type_ignores=[])
        exec(compile(functions, args.revision+":tools/aot/export.py", "exec"), export.__dict__)
        # Retain the old native reader and input hashing for a fair memory baseline.
        from tools.aot import elf
        from tools.eval.whole_image import cache
        old_elf = ast.parse(subprocess.check_output(
            ["git","show",args.revision+":tools/aot/elf.py"],cwd=ROOT))
        namespace = dict(vars(elf))
        exec(compile(ast.Module(body=[node for node in old_elf.body if isinstance(node,ast.ClassDef)
                                     and node.name=="ELF"],type_ignores=[]),
                     args.revision+":tools/aot/elf.py","exec"),namespace)
        export.ELF = namespace["ELF"]
        old_cache = ast.parse(subprocess.check_output(
            ["git","show",args.revision+":tools/eval/whole_image/cache.py"],cwd=ROOT))
        method = next(node for cls in old_cache.body if isinstance(cls,ast.ClassDef) and cls.name=="Cache"
                      for node in cls.body if isinstance(node,ast.FunctionDef) and node.name=="file_content")
        namespace = dict(vars(cache))
        exec(compile(ast.Module(body=[method],type_ignores=[]),"baseline-cache","exec"),namespace)
        cache.Cache.file_content = namespace["file_content"]

    replays = []
    def no_guest(work, out, image, inputs, launch, label, **settings):
        if not args.replay_raw:
            raise AssertionError("warm qualification found a miss; no guest was started")
        shutil.copytree(producer_run/label, out/label)
        replays.append(str(producer_run/label))
    export.guest = no_guest
    sys.argv = [str(ROOT/"tools/aot/export.py"), *command[3:]]
    export.main()
    (folder/"receipt.json").write_text(json.dumps(dict(receipt, command=command, returncode=0, replayed_from=str(args.producer), replay_mode="raw" if args.replay_raw else "cache"))+chr(10))
    shutil.copyfile(folder/"objects/manifest.json", args.output/"objects/manifest.json")
    metrics = json.loads(gzip.decompress(
        (args.output/"run/batch-000/verdict-cache/cache-metrics.json.gz").read_bytes()))
    operations = metrics["operations"]
    if not args.replay_raw and operations.get("aot_verdict_executed", 0):
        raise AssertionError("warm qualification executed an export")
    (args.output/"operations.json").write_text(json.dumps(operations, indent=2)+chr(10))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--producer", type=Path, required=True)
    parser.add_argument("--cache", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--baseline", default="faadff59908bc7dfc7d75515bbcd58edabc4ed85")
    parser.add_argument("--worker", action="store_true")
    parser.add_argument("--replay-raw", action="store_true", help="copy retained actual guest outputs instead of loading any programs")
    parser.add_argument("--revision")
    args = parser.parse_args()
    if args.worker:
        worker(args)
        return
    args.output.mkdir(parents=True, exist_ok=False)
    report = dict(producer=str(args.producer), baseline=args.baseline, replay_raw=args.replay_raw, cases={})
    try:
        for label, revision in (("baseline",args.baseline),("streamed",None)):
            folder = args.output/label
            command = [sys.executable, str(Path(__file__).resolve()), "--worker",
                       "--producer", str(args.producer), "--cache", str(args.cache),
                       "--output", str(folder)]
            if args.replay_raw:
                command += ["--replay-raw"]
            if revision:
                command += ["--revision",revision]
            timing = comparison.measure(command, folder)
            report["cases"][label] = timing
            if timing["returncode"]:
                raise RuntimeError(label+" warm replay failed; see "+str(folder/"command.log"))
            report["cases"][label]["operations"] = json.loads((folder/"operations.json").read_text())
        report["differences"] = comparison.compare(args.output/"baseline", args.output/"streamed")
        if report["differences"]:
            raise RuntimeError("warm collector outputs differ")
    finally:
        (args.output/"comparison.json").write_text(json.dumps(report,indent=2)+chr(10))
    print(json.dumps(report),flush=True)


if __name__ == "__main__":
    main()
