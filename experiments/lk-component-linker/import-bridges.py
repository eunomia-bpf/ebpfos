#!/usr/bin/env python3
"""Generate typed BPF imports through the same L1 route as native callers.

Append to a generated function-route translation unit, never a Linux body.
Scalar results and borrowed, untagged named object pointers are supported.
Pointer results need a reference/lifetime contract and are refused here.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/componentizer/function_route"))
from generate import parse_btf  # noqa: E402


def spelling(types, ident, pointer=False):
    if not ident:
        return "void"
    kind, name, attrs, _ = types[ident]
    if kind == "TYPEDEF":
        return spelling(types, int(re.search(r"type_id=(\d+)", attrs)[1]), pointer)
    if kind in ("CONST", "VOLATILE", "RESTRICT"):
        qualifier = {"CONST": "const", "VOLATILE": "volatile", "RESTRICT": "restrict"}[kind]
        return qualifier + " " + spelling(types, int(re.search(r"type_id=(\d+)", attrs)[1]), pointer)
    if kind == "PTR" and not pointer:
        return spelling(types, int(re.search(r"type_id=(\d+)", attrs)[1]), True) + " *"
    if kind in ("STRUCT", "UNION") and pointer and re.fullmatch(r"[A-Za-z_]\w*", name):
        return kind.lower() + " " + name
    if kind == "INT" and not pointer:
        size = int(re.search(r"size=(\d+)", attrs)[1])
        if "BOOL" in attrs and size == 1:
            return "_Bool"
        if size in (1, 2, 4, 8):
            return ("s" if "SIGNED" in attrs else "u") + str(size * 8)
    raise ValueError(f"unsupported component import BTF type {ident}: {kind} {name}")


def function_type(types, symbol):
    funcs = [t for t in types.values() if t[0] == "FUNC" and t[1] == symbol]
    if len(funcs) != 1:
        raise ValueError(f"{symbol}: expected one BTF function")
    proto = types[int(re.search(r"type_id=(\d+)", funcs[0][2])[1])]
    ret = spelling(types, int(re.search(r"ret_type_id=(\d+)", proto[2])[1]))
    return ret, [spelling(types, ident) for _, ident in proto[3]]


def generate(types, source, symbols):
    records, body = [], ["\n/* Generated typed L1 component imports. */",
                         "#include <linux/btf.h>", "__bpf_kfunc_start_defs();"]
    for symbol in symbols:
        ret, args = function_type(types, symbol)
        if "*" in ret:
            raise ValueError(f"{symbol}: pointer result needs a lifetime contract")
        if len(args) > 5 or any(arg == "void" for arg in args):
            raise ValueError(f"{symbol}: unsupported kfunc argument count/variadic prototype")
        match = re.findall(r'\bebpfos_function_route_register\("' + re.escape(symbol) +
                           r'", (stub_\d+), &route_\d+\)', source)
        if len(match) != 1:
            raise ValueError(f"{symbol}: expected one generated native route")
        bridge = "bpf_ebpfos_component_import_" + hashlib.sha256(symbol.encode()).hexdigest()[:12]
        params = ", ".join(f"{arg} a{i}" for i, arg in enumerate(args)) or "void"
        values = ", ".join(f"a{i}" for i in range(len(args)))
        body += [f"__bpf_kfunc {ret} {bridge}({params})", "{",
                 f"\t{'return ' if ret != 'void' else ''}{match[0]}({values});", "}"]
        records.append({"symbol": symbol, "bridge": bridge, "return": ret, "args": args})
    body += ["__bpf_kfunc_end_defs();", "BTF_KFUNCS_START(ebpfos_component_import_ids)"]
    # This pinned kernel requires trusted object arguments by default. Do not
    # add __untrusted or __nullable annotations to relax that requirement.
    body += [f"BTF_ID_FLAGS(func, {r['bridge']})" for r in records]
    body += ["BTF_KFUNCS_END(ebpfos_component_import_ids)",
             "static int ebpfos_component_import_filter(const struct bpf_prog *prog, u32 id)", "{",
             "\tif (!btf_id_set8_contains(&ebpfos_component_import_ids, id))", "\t\treturn 0;",
             "\treturn !prog || !prog->aux || !prog->aux->ebpfos_component ||",
             "\t       prog->type != BPF_PROG_TYPE_RAW_TRACEPOINT || prog->sleepable;", "}",
             "static const struct btf_kfunc_id_set ebpfos_component_import_set = {",
             "\t.owner = THIS_MODULE,", "\t.set = &ebpfos_component_import_ids,",
             "\t.filter = ebpfos_component_import_filter,", "};",
             "static int __init ebpfos_component_import_init(void)", "{",
             "\treturn register_btf_kfunc_id_set(BPF_PROG_TYPE_RAW_TRACEPOINT,",
             "\t\t\t\t\t &ebpfos_component_import_set);", "}",
             "late_initcall(ebpfos_component_import_init);", ""]
    return source + "\n".join(body), records


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--vmlinux", type=Path, required=True)
    parser.add_argument("--bpftool", type=Path, required=True)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--bindings", type=Path, required=True)
    parser.add_argument("symbols", nargs="+")
    args = parser.parse_args()
    types = parse_btf(subprocess.check_output([args.bpftool, "btf", "dump", "file",
                                              args.vmlinux, "format", "raw"], text=True))
    source, records = generate(types, args.source.read_text(), args.symbols)
    args.output.write_text(source)
    args.bindings.write_text(json.dumps(records, indent=2) + "\n")


if __name__ == "__main__":
    main()
