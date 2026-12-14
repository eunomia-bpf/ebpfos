"""Check the user-facing commands and files without requiring KVM in CI."""
import ast
import gzip
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess

import pytest
from elftools.elf.elffile import ELFFile
from runtime.cli import parser
from tools.kvm_guest import case_option

ROOT = Path(__file__).resolve().parents[2]
EXAMPLES = ROOT / "examples"
LOCAL_PACKAGES = ("apache-fastpath", "unbound-fastpath")
NAMES = ["hello", "mmap-min-addr", "redis-get", "bbr-local-port", "pg-wakeup", *LOCAL_PACKAGES]


@pytest.mark.parametrize("name", NAMES)
def test_documented_commands_and_inputs(name):
    directory = EXAMPLES / name
    readme = (directory / "README.md").read_text()
    commands = [line for block in re.findall(r"```sh\n(.*?)```", readme, re.S)
                for line in block.splitlines() if line.startswith("ebpfos ")]
    assert 3 <= len(commands) <= 5
    for command in commands:
        args = parser().parse_args(shlex.split(command)[1:])
        if "component build" in command:
            source, function = args.target.rsplit(":", 1)
            assert (directory / source).is_file()
            assert re.search(r"\b" + re.escape(function) + r"\s*\(", (directory / source).read_text())
        if "list --catalog" in command:
            assert (directory / args.catalog).is_file()
    for target in re.findall(r"\]\(([^)]+)\)", readme):
        if not target.startswith("http"):
            path = target.partition("#")[0] or "README.md"
            assert (directory / path).resolve().is_file(), target
    assert "/workspaces/" not in readme
    for file in directory.iterdir():
        if file.suffix == ".py":
            ast.parse(file.read_text(), filename=str(file))
        elif file.suffix == ".sh":
            subprocess.run(["sh", "-n", str(file)], check=True)
    catalog = json.loads((directory / "catalog.json").read_text())
    assert catalog["components"]
    assert any(directory.glob("*.c"))
    if name in LOCAL_PACKAGES:
        package = directory / "package"
        targets = set()
        for row in (package / "image.tsv").read_text().splitlines():
            obj, program, target, _, frames = row.split("\t")
            with (package / obj).open("rb") as stream:
                elf = ELFFile(stream)
                assert elf["e_machine"] == "EM_BPF"
                assert elf.get_section_by_name("component/" + program) is not None
            assert (package / frames).stat().st_size > 0
            targets.add(target)
        assert targets == {entry for item in catalog["components"] for entry in item["entry_points"]}


@pytest.mark.guest
@pytest.mark.parametrize("name", NAMES)
def test_release_example(request, name, tmp_path):
    inputs = case_option(request, "--inputs", type=Path)
    bundle = case_option(request, "--bundle", type=Path)
    console = case_option(request, "--console", type=Path)
    if inputs is None or bundle is None or console is None:
        pytest.skip("provide prepared example inputs, installed command and release bundle in --guest-config")
    output = request.config.getoption("--guest-results").resolve() / name
    output.mkdir(parents=True, exist_ok=True)
    case = inputs.resolve() / name
    if name in LOCAL_PACKAGES:
        # Only the server and client dependencies come from the staged case.
        # Old package files or output trees there must not enter this guest.
        for script in ("run.py", "run.sh"):
            (tmp_path / script).symlink_to(EXAMPLES / name / script)
        shutil.copytree(EXAMPLES / name / "package", tmp_path / "package", copy_function=os.symlink)
        shutil.copytree(case / "payload", tmp_path / "payload", copy_function=os.symlink)
        case = tmp_path
    shell = "sh run.sh" if name in ("bbr-local-port", "pg-wakeup", *LOCAL_PACKAGES) else "python3 run.py"
    environment = dict(os.environ, PYTHONPATH=str(ROOT))
    with (output / "console.log").open("w") as log:
        result = subprocess.run(
            [str(console), "--bundle", str(bundle), "vm",
             "--image", "aot" if name == "hello" else "native", "--out", str(output),
             "--idle-timeout", "180", "--command", shell],
            cwd=case, env=environment, stdout=log, stderr=subprocess.STDOUT)
    assert result.returncode == 0, (output / "console.log").read_text()[-4000:]
    filename = "scopes.json" if name == "hello" else "result.json"
    data = json.loads(gzip.decompress((output / "vm" / (filename + ".gz")).read_bytes()))
    (output / "readback.json").write_text(json.dumps(data, indent=2) + "\n")
    assert len(data["observations"]) == (2 if name in ("pg-wakeup", *LOCAL_PACKAGES) else 3)
