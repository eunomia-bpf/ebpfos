#!/usr/bin/env python3
"""IRQ effect-leaf structural controls. Host diagnostics; no opcode execution."""
import argparse
import gzip
import json
import os
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SOURCE = r'''
typedef unsigned long word;
typedef unsigned int narrow;
extern void observe_word(word);
#define LEAF __attribute__((noinline,used))
#define SNAPSHOT(v) asm volatile("# source flags\n pushfq; popq %0" : "=r"(v) : : "memory")
#define CLI() asm volatile("cli" : : : "memory")
#define STI() asm volatile("sti" : : : "memory")
LEAF void opaque_a(word *__restrict state) {
 word value; SNAPSHOT(value); CLI(); *state=value;
}
LEAF void opaque_b(word *__restrict state) {
 word value=*state; if (value&512) STI();
}
static LEAF void opaque_c(word *__restrict state) {
 word value; SNAPSHOT(value); CLI(); *state=value;
}
static LEAF void opaque_d(word *__restrict state) {
 word value=*state; if (!(value&512)) return; STI();
}
LEAF void changed_saved_word(word *state) {
 word value; SNAPSHOT(value); CLI(); *state=value^1;
}
LEAF void save_observation(word *state) {
 word value; SNAPSHOT(value); CLI(); *state=value; observe_word(value);
}
LEAF void restore_observation(word *state) {
 word value=*state; observe_word(value); if (value&512) STI();
}
LEAF void enabled_arm_effect(word *state) {
 word value=*state; if (value&512) { observe_word(value); STI(); }
}
LEAF void different_bit(word *state) {
 word value=*state; if (value&256) STI();
}
LEAF void narrow_save(word *state) {
 word value; SNAPSHOT(value); CLI(); *(narrow *)state=(narrow)value;
}
LEAF void narrow_restore(word *state) {
 narrow value=*(narrow *)state; if (value&512) STI();
}
LEAF void volatile_save(word *state) {
 word value; SNAPSHOT(value); CLI(); *(volatile word *)state=value;
}
LEAF void volatile_restore(word *state) {
 word value=*(volatile word *)state; if (value&512) STI();
}
LEAF void atomic_save(word *state) {
 word value; SNAPSHOT(value); CLI(); __atomic_store_n(state,value,__ATOMIC_SEQ_CST);
}
LEAF void atomic_restore(word *state) {
 word value=__atomic_load_n(state,__ATOMIC_SEQ_CST); if (value&512) STI();
}
LEAF void offset_save(word *state) {
 word value; SNAPSHOT(value); CLI(); state[1]=value;
}
'''
POSITIVE = {"opaque_a": True, "opaque_b": False, "opaque_c": True, "opaque_d": False}
NEGATIVE = {
    "changed_saved_word": ("cli", r"xor i64 .*?, 1"),
    "save_observation": ("cli", r"call void @observe_word"),
    "restore_observation": ("sti", r"call void @observe_word"),
    "enabled_arm_effect": ("sti", r"call void @observe_word"),
    "different_bit": ("sti", r"and i64 .*?, 256"),
    "narrow_save": ("cli", r"store i32"),
    "narrow_restore": ("sti", r"load i32"),
    "volatile_save": ("cli", r"store volatile i64"),
    "volatile_restore": ("sti", r"load volatile i64"),
    "atomic_save": ("cli", r"store atomic i64"),
    "atomic_restore": ("sti", r"load atomic i64"),
    "offset_save": ("cli", r"getelementptr"),
}


def functions(text):
    pattern = r"^define ([^\n]*?)@([A-Za-z_][A-Za-z_0-9]*)\(([^\n]*?)\)([^\n]*?)\{\n(.*?)^\}"
    return {m[2]: (m[1], m[3], m[4], m[5])
            for m in re.finditer(pattern, text, re.M | re.S)}


def semantic_attributes(text, suffix):
    group = re.search(r"#(\d+)", suffix)
    if not group:
        return ""
    match = re.search(r"^attributes #" + group[1] + r" = \{ (.*?) \}$", text, re.M)
    assert match, suffix
    attributes = match[1]
    # The existing target transition deliberately removes native backend
    # entry/CPU settings. All semantic and formal attributes stay unchanged.
    for name in ("target-cpu", "target-features", "tune-cpu", "fentry-call",
                 "patchable-function-entry", "patchable-function-prefix"):
        attributes = re.sub(r'"' + name + r'"(?:="[^"]*")?\s*', "", attributes)
    return " ".join(attributes.split())


def node(text, line, name):
    ident = re.search(r"!" + re.escape(name) + r" !(\d+)", line)
    assert ident, (name, line)
    record = re.search(r"^!" + ident[1] + r" = (.*?)$", text, re.M)
    assert record, ident[1]
    return record[1]


def run(args, out, label, env=None):
    result = subprocess.run(list(map(str, args)), capture_output=True, env=env)
    with gzip.open(out / (label + ".log.gz"), "wb") as log:
        log.write(result.stdout + result.stderr)
    assert result.returncode == 0, (label, result.stderr.decode(errors="replace"))
    return list(map(str, args))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--plugin", type=Path, required=True)
    parser.add_argument("--bindings", type=Path,
                        default=ROOT / ".build/p-protected-call/bindings.so")
    parser.add_argument("--btf", type=Path,
                        default=ROOT / ".build/p-l1-image-852c2c8c4/image/vmlinux")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    source = args.out / "leaves.c"
    original = args.out / "source.ll"
    bound = args.out / "bound.ll"
    lifted = args.out / "lifted.ll"
    source.write_text(SOURCE)
    commands = []
    commands.append(run(["clang-18", "-target", "x86_64-pc-linux-gnu", "-O2",
                         "-fno-discard-value-names", "-S", "-emit-llvm", source,
                         "-o", original], args.out, "clang"))
    commands.append(run(["opt-18", "-load-pass-plugin=" + str(args.bindings.resolve()),
                         "-passes=ebpfos-koperation-bindings,verify", "-S", original,
                         "-o", bound], args.out, "bindings",
                        {**os.environ, "EBPFOS_TYPE_BTF": str(args.btf.resolve())}))
    commands.append(run(["opt-18", "-load-pass-plugin=" + str(args.plugin.resolve()),
                         "-passes=p-x86-lower,verify", "-S", bound, "-o", lifted],
                        args.out, "lower"))
    before, after = bound.read_text(), lifted.read_text()
    originals, results = functions(before), functions(after)
    rows = []
    for name in (*POSITIVE, *NEGATIVE):
        assert name in originals and name in results, name
        old_prefix, old_args, old_suffix, old_body = originals[name]
        prefix, formal, suffix, body = results[name]
        assert (prefix, formal) == (old_prefix, old_args), (name, "linkage/formal changed")
        assert semantic_attributes(before, old_suffix) == semantic_attributes(after, suffix), name
        if name in POSITIVE:
            writes = POSITIVE[name]
            calls = [line for line in body.splitlines() if "!ebpfos.koperation.memory" in line]
            assert len(calls) == 1, (name, body)
            call = calls[0]
            assert node(after, call, "ebpfos.koperation.memory") == (
                "!{i32 0, i32 8, i1 " + ("true" if writes else "false") + "}"), name
            assert node(after, call, "ebpfos.asm.preserves-df") == "!{}", name
            assert re.fullmatch(r"!\{i32 [1-9][0-9]*\}", node(after, call, "ebpfos.koperation.func")), name
            assert 'asm sideeffect "cli"' not in body and 'asm sideeffect "sti"' not in body, name
            assert "load i64" not in body and "store i64" not in body, name
            assert "ret void" in body, name
        else:
            opcode, effect = NEGATIVE[name]
            assert 'asm sideeffect "' + opcode + '"' in old_body, name
            assert 'asm sideeffect "' + opcode + '"' in body, (name, "source transition removed")
            assert "!ebpfos.koperation.memory" not in body, (name, "effect leaf collapsed")
            assert re.search(effect, old_body) and re.search(effect, body), (name, effect)
        rows.append({"control": name, "lowered": name in POSITIVE,
                     "linkage_and_formals_preserved": True, "executed": False})
    with gzip.open(args.out / "controls.json.gz", "wt") as output:
        json.dump({"commands": commands, "controls": rows}, output, indent=2)
    print("IRQ_EFFECT_LEAVES_HOST_PASS positives=4 refusals=12 executed=0")


if __name__ == "__main__":
    main()
