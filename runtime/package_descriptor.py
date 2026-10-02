"""Serialize the typed fields required to seal an L1 provider."""

import struct
import subprocess
import re


DESCRIPTOR_SIZE = 1024
CALL_ABI_ID = 0x454243414C4C0001
IRQ_ABI_ID = 0x454243414C4C0002


def provider_descriptor(abi_id=CALL_ABI_ID, context_size=304, prog_type=31):
    data = bytearray(DESCRIPTOR_SIZE)
    struct.pack_into("<8sHHI", data, 0, b"EBPFDES1", 1,
                     DESCRIPTOR_SIZE, DESCRIPTOR_SIZE)
    struct.pack_into("<II", data, 20, 3, 12)  # component, call provider
    struct.pack_into("<QII", data, 496, abi_id, 1, context_size)
    struct.pack_into("<I", data, 536, prog_type)
    return bytes(data)


def effect_imports(object_path):
    result = subprocess.run(
        ["llvm-nm-18", "--undefined-only", "--just-symbol-name",
         str(object_path)], check=True, capture_output=True, text=True)
    imports = set(result.stdout.splitlines())
    effects = sorted(name for name in imports
                     if name.startswith("bpf_ebpfos_effect_"))
    unknown = imports - set(effects)
    if unknown:
        raise ValueError(f"unresolved BPF imports: {sorted(unknown)}")
    return effects


def effect_names_header(effects):
    return ("/* Generated from BPF imports and kernel BTF. */\n"
            "static const char *const effect_names[] = {\n" +
            "".join(f'    "{name}",\n' for name in effects) + "};\n")


def btf_function_ids(raw):
    return {name: int(number) for number, name in re.findall(
        r"^\[(\d+)\] FUNC '([^']+)'\s", raw, re.M)}
