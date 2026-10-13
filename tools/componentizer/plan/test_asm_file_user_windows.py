#!/usr/bin/env python3
"""File STAC/CLAC CFG controls; host diagnostics, never execute opcodes."""
import argparse
import gzip
import json
import os
import re
import subprocess
from pathlib import Path


CASES = {
    "linear": ("i32 noundef", "stac\nmovl %edi,%eax\nclac\nretq", True),
    "unreachable_transition": ("i32 noundef", "movl %edi,%eax\nretq\nstac\nretq", True),
    "branch_cleanup": ("i32 noundef", """stac
testl %edi,%edi
jz 1f
movl $7,%eax
jmp 2f
1: movl $3,%eax
2: clac
retq""", True),
    "two_windows": ("i32 noundef", "stac\nclac\nstac\nmovl %edi,%eax\nclac\nretq", True),
    "balanced_loop": ("i32 noundef", """movl %edi,%ecx
xorl %eax,%eax
testl %ecx,%ecx
jz 2f
1: stac
incl %eax
clac
decl %ecx
jnz 1b
2: retq""", True),
    "open_loop": ("i32 noundef", """stac
movl %edi,%ecx
xorl %eax,%eax
testl %ecx,%ecx
jz 2f
1: incl %eax
decl %ecx
jnz 1b
2: clac
retq""", True),
    "closed_call": ("", "call outside_effect\nstac\nmovl $0,%eax\nclac\nretq", True),
    "fault_cleanup": ("ptr noundef", """movl $0,%eax
stac
1: movq (%rdi),%rax
clac
retq
2: clac
retq
.pushsection __ex_table,"a"
.balign 4
.long 1b-.,2b-.,3
.popsection""", True),
    "fault_shared_close": ("ptr noundef", """movl $0,%eax
stac
1: movq (%rdi),%rax
2: clac
retq
.pushsection __ex_table,"a"
.balign 4
.long 1b-.,2b-.,3
.popsection""", True),
    "orphan_close": ("", "clac\nmovl $0,%eax\nretq", False),
    "nested": ("", "stac\nstac\nclac\nmovl $0,%eax\nretq", False),
    "open_return": ("", "stac\nmovl $0,%eax\nretq", False),
    "divergent_join": ("i32 noundef", """testl %edi,%edi
jz 1f
stac
1: clac
movl $0,%eax
retq""", False),
    "open_call": ("", "stac\ncall outside_effect\nclac\nmovl $0,%eax\nretq", False),
    "open_tail": ("i32 noundef", "stac\njmp outside_tail", False),
    "reopening_loop": ("", "1: stac\njmp 1b", False),
    "fault_open_return": ("ptr noundef", """movl $0,%eax
stac
1: movq (%rdi),%rax
clac
retq
2: retq
.pushsection __ex_table,"a"
.balign 4
.long 1b-.,2b-.,3
.popsection""", False),
    "fault_closed_join": ("ptr noundef", """movl $0,%eax
stac
1: movq (%rdi),%rax
clac
2: retq
.pushsection __ex_table,"a"
.balign 4
.long 1b-.,2b-.,3
.popsection""", False),
    "prefixed_open": ("", ".byte 0x66\nstac\nclac\nmovl $0,%eax\nretq", False),
    "transition_recovery": ("", """1: stac
2: clac
movl $0,%eax
retq
.pushsection __ex_table,"a"
.balign 4
.long 1b-.,2b-.,3
.popsection""", False),
}


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument("--plugin", type=Path, required=True,
                        help="Frozen ebpfos-asm-file-batch plugin")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=False)
    assembly = ".text\n" + "\n".join(
        f".globl {name}\n.type {name},@function\n{name}:\n{body}\n.size {name},.-{name}\n"
        for name, (_, body, _) in CASES.items())
    (out / "family.S").write_text(assembly)
    # IDs are structural fixture bindings only; no load/admission is attempted.
    ir = 'target triple = "x86_64-pc-linux-gnu"\n'
    ir += "declare void @outside_effect()\ndeclare i32 @outside_tail(i32)\n"
    ir += "".join(f"declare i32 @{name}({formal})\n" for name, (formal, _, _) in CASES.items())
    ir += '''!ebpfos.koperation.bindings=!{!0,!1,!2}
!0=!{!"user_access_open",i32 101}
!1=!{!"user_access_close",i32 102}
!2=!{!"fault_mov64",i32 103}
'''
    # The fault controls return full RAX, so their source declaration is i64.
    ir = re.sub(r"declare i32 @(fault_[A-Za-z_]+)\(", r"declare i64 @\1(", ir)
    (out / "input.ll").write_text(ir)
    catalog = dict(functions=[dict(function=name, size=1, source_candidates=[dict(
        object=str(out / "family.o"), nonrelocated_bytes_match=True)]) for name in CASES])
    (out / "catalog.json").write_text(json.dumps(catalog) + "\n")
    (out / "features.tsv").write_text("7 0\n")
    env = dict(os.environ, EBPFOS_ASM_FILES_CATALOG=str(out / "catalog.json"),
               EBPFOS_ASM_FILES_FEATURES=str(out / "features.tsv"),
               EBPFOS_ASM_FILES_IMAGE="none", EBPFOS_ASM_FILES_REPORT=str(out / "report.json"))
    commands = []

    def run(label, argv):
        command = list(map(str, argv))
        result = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env)
        with gzip.open(out / (label + ".log.gz"), "wb") as log:
            log.write(result.stdout)
        commands.append(dict(label=label, argv=command, returncode=result.returncode))
        (out / "commands.json").write_text(json.dumps(commands, indent=2) + "\n")
        assert result.returncode == 0, (label, result.stdout.decode(errors="replace"))

    run("assemble", ["llvm-mc-18", "-triple=x86_64-pc-linux-gnu", "-filetype=obj",
                     out / "family.S", "-o", out / "family.o"])
    run("lower", ["opt-18", "-load-pass-plugin=" + str(args.plugin.resolve()),
                  "-passes=ebpfos-asm-file-batch,default<O2>,verify", out / "input.ll",
                  "-S", "-o", out / "output.ll"])
    report = json.loads((out / "report.json").read_text())
    rows = {row["function"]: row for row in report["functions"]}
    output = (out / "output.ll").read_text()
    attributes = {number: body for number, body in re.findall(
        r'^attributes #(\d+) = \{(.*)\}$', output, re.M)}
    metadata = {int(number): int(value) for number, value in re.findall(
        r"^!(\d+) = !\{i32 (\d+)\}$", output, re.M)}
    controls = []
    for name, (formal, _, accepted) in CASES.items():
        row = rows[name]
        assert row["lifted"] == accepted, (name, row)
        if accepted:
            match = re.search(r"^define [^\n]*@" + name + r"\(([^\n]*)\)[^\n]*\{\n(.*?)^\}",
                              output, re.M | re.S)
            assert match, name
            body = match[2]
            if formal:
                assert formal in match[1], (name, match[1])
            assert "alloca ptr" not in body, (name, body)
            calls = [(line, metadata[int(node)]) for line, node in re.findall(
                r"^([^\n]*!ebpfos\.koperation\.func !(\d+)[^\n]*)$", body, re.M)]
            opens = [line for line, identifier in calls if identifier == 101]
            closes = [line for line, identifier in calls if identifier == 102]
            if name == "unreachable_transition":
                assert not opens and not closes, (name, body)
            else:
                assert opens and closes, (name, body)
            assert all("!ebpfos.asm.preserves-df !" in line for line in opens + closes), name
            for line in opens + closes:
                group = re.search(r" #(\d+)", line)
                assert group and '"ebpfos.koperation.source-memory-free"="1"' in attributes[group[1]], (name, line)
            assert all(re.search(r"\(ptr %[-\w.]+\)", line) for line in closes), (name, closes)
            if name.startswith("fault_"):
                assert any(identifier == 103 for _, identifier in calls), (name, calls)
            if name == "two_windows":
                assert len(opens) == len(closes) == 2, (name, calls)
            if name == "closed_call":
                assert "call void @outside_effect()" in body, body
        else:
            assert row.get("failure"), (name, row)
            # The file overlay may erase an unavailable declaration entirely.
            assert not re.search(r"^define [^\n]*@" + name + r"\(", output, re.M), name
            assert ("user" in row["failure"] or "CLAC" in row["failure"] or
                    (name == "transition_recovery" and "exception recovery required" in row["failure"])), (name, row)
        controls.append(dict(function=name, accepted=accepted, observed_lifted=row["lifted"],
                             diagnostic=row.get("failure", ""), executed=False))
    # Missing bindings must leave the assembly obligation unresolved.
    missing = ir.replace('!"user_access_close",i32 102', '!"user_access_close",i32 0')
    (out / "missing.ll").write_text(missing)
    env["EBPFOS_ASM_FILES_REPORT"] = str(out / "missing-report.json")
    run("missing-binding", ["opt-18", "-load-pass-plugin=" + str(args.plugin.resolve()),
                            "-passes=ebpfos-asm-file-batch,verify", out / "missing.ll",
                            "-S", "-o", out / "missing-output.ll"])
    missing_rows = {row["function"]: row for row in json.loads(
        (out / "missing-report.json").read_text())["functions"]}
    assert not missing_rows["linear"]["lifted"], missing_rows["linear"]
    assert "image descriptors" in missing_rows["linear"]["failure"], missing_rows["linear"]
    controls.append(dict(function="linear_missing_close_binding", accepted=False,
                         observed_lifted=False, diagnostic=missing_rows["linear"]["failure"], executed=False))
    (out / "controls.json").write_text(json.dumps(controls, indent=2) + "\n")
    print(f"FILE_USER_WINDOWS_HOST_PASS positives={sum(row['accepted'] for row in controls)} "
          f"refusals={sum(not row['accepted'] for row in controls)} executed=0")


if __name__ == "__main__":
    main()
