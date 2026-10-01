#!/usr/bin/env python3
"""Generate two minimal struct_ops attachment candidates from kernel BTF."""
import argparse
import json
import pathlib
import re

TARGETS = (("file_operations", "read", "struct_ops.s"),
           ("net_device_ops", "ndo_start_xmit", "struct_ops"))


def one(raw, header, name, member, section, output):
    record = re.search(rf"^\[(\d+)\] STRUCT '{name}' size=(\d+) vlen=(\d+)$",
                       raw, re.M)
    if not record:
        raise ValueError(f"missing BTF struct {name}")
    declaration = re.search(rf"\bstruct {name} \{{(.*?)\n\}};", header, re.S)
    if not declaration:
        raise ValueError(f"missing C declaration of {name}")
    callback = re.search(rf"^\s*(.*?)\(\*{member}\)\((.*?)\);$",
                         declaration.group(1), re.M)
    if not callback:
        raise ValueError(f"missing callback {name}.{member}")
    result_type, args = callback.groups()
    arg_types = [arg.strip() for arg in args.split(",")]
    signature = ", ".join(f"{arg} arg{i}" for i, arg in enumerate(arg_types))
    unused = "\n".join(f"    (void)arg{i};" for i in range(len(arg_types)))
    source = (f"/* Generated from BTF struct {name}, member {member}. */\n"
              '#include "vmlinux.h"\n'
              '#define SEC(s) __attribute__((section(s), used))\n'
              f'SEC("{section}") {result_type} candidate({signature})\n'
              '{\n' + unused + '\n    return 0;\n}\n'
              f'SEC(".struct_ops.link") struct {name} registration = {{\n'
              f'    .{member} = candidate,\n}};\n'
              'char LICENSE[] SEC("license") = "GPL";\n')
    (output / f"{name}.bpf.c").write_text(source)
    return {"type": name, "btf_id": int(record.group(1)),
            "size": int(record.group(2)), "members": int(record.group(3)),
            "callback": member, "prototype": f"{result_type} ({', '.join(arg_types)})"}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--raw", type=pathlib.Path, required=True)
    parser.add_argument("--header", type=pathlib.Path, required=True)
    parser.add_argument("--output", type=pathlib.Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    raw, header = args.raw.read_text(), args.header.read_text()
    data = [one(raw, header, *target, args.output) for target in TARGETS]
    (args.output / "manifest.json").write_text(json.dumps(data, indent=2) + "\n")


if __name__ == "__main__":
    main()
