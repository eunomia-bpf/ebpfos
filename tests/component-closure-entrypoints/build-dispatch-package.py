#!/usr/bin/env python3
"""Build the signed admission records for one two-role component package.

Two entrypoints of one BPF object are sealed as two component roles of one
object.  The import manifest the caller loads is produced by
`emit-dispatch-package.c` from the package manifest, so the routing table the
kernel binary-searches and the roles that are published both come from the same
manifest.
"""
import argparse
import hashlib
import pathlib
import struct
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/component-gen"))
import elf_audit

REALM = bytes.fromhex("43414c4c455845435554494f4e303031")
KERNEL_ABI = bytes.fromhex(
    "30fc0136de419c62cf4a21257c2188d382af4b02a1506865889a8089803df83b")
OBJECT = 0x43414C4C54455354
PROVIDER_TYPE = 0x43414C4C50524F56
SCHEMA = 0x43414C4C5343484D
CALL_ABI = 0x454243414C4C0001
IMPORT_ABI = 0x4558494D504F0001
# The publisher is an executor-root descriptor, so it must carry the
# executor-root ABI id and manifest schema, not the generic call ones.
ROOT_ABI, ROOT_SCHEMA = 0x4558524F4F540001, 0x4558524D414E0001
IMPORT_SCHEMA, PUBLISHER_TYPE = 0x4558494D414E0001, 0x4558525055420001
ROLE_ID = bytes.fromhex("01000000544f4f520000000000000000")
# The publish request is a 40-byte header plus one 16-byte role record per
# published role.  The publisher's declared context envelope, and therefore the
# verifier's bound on its request pointer, is exactly this size for the role
# count the package actually publishes.
PUBLISH_HEADER_BYTES = 40
PUBLISH_ROLE_BYTES = 16
EMPTY = hashlib.sha256(b"").digest()
# Authority bits the policy admits for a component role.  The policy validator
# allows only the executor-root publish bit, the machine-root and terminal-root
# capabilities (the latter two under the test-only policy), so the roles use
# those rather than inventing bits the ceiling would have to be widened for.
CAP_MACHINE_ROOT = 1 << 3
CAP_TERMINAL_ROOT = 1 << 4
EFFECT_MACHINE_STATE = 1 << 6
EFFECT_TERMINAL_WAIT = 1 << 7
PUBLISH_BIT = 1 << 63
# A component role that issues no KOperation call has no measured capability or
# effect, and the kernel requires the descriptor masks to equal exactly what it
# measures.  Claiming authority the program cannot exercise is a rejection.
ROLE_AUTHORITY = 0
ROLE_EFFECT = 0
EBPFOS_EXECUTOR_ROOT_PUBLISH_CAPABILITY = PUBLISH_BIT
EBPFOS_EXECUTOR_ROOT_PUBLISH_EFFECT = PUBLISH_BIT
EBPFOS_COMPONENT_F_TEST_ONLY = 1 << 0
# The caller holds the capabilities its import table names, so it is the only
# component descriptor that needs a non-zero mask.
AUTHORITY = CAP_MACHINE_ROOT | CAP_TERMINAL_ROOT
EFFECT = EFFECT_MACHINE_STATE | EFFECT_TERMINAL_WAIT
POLICY_CAPABILITY = PUBLISH_BIT | AUTHORITY
POLICY_EFFECT = PUBLISH_BIT | EFFECT


def h(label):
    return hashlib.sha256(label.encode()).digest()


def p16(b, o, v):
    struct.pack_into("<H", b, o, v)


def p32(b, o, v):
    struct.pack_into("<I", b, o, v)


def p64(b, o, v):
    struct.pack_into("<Q", b, o, v)


def load_image_from_disk(path, section, relocations):
    """Image digest/count for a program whose relocations are all map/kfunc.

    Component entrypoints do not use this path: their identity is measured by
    the loader itself and read from the package manifest, because only the
    loader knows which helper closure an entry retains.
    """
    parsed = elf_audit.parse_elf(path)
    sec = parsed["section_by_name"][section]
    image = bytearray(parsed["data"][sec["offset"]:sec["offset"] + sec["size"]])
    for rel in parsed["relocations"]:
        if rel["target_index"] != sec["index"]:
            continue
        kind, value = relocations[rel["symbol"].encode()]
        off = rel["offset"]
        if kind == "map":
            image[off + 1] = (image[off + 1] & 0x0F) | 0x10
            struct.pack_into("<i", image, off + 4, 0)
            struct.pack_into("<i", image, off + 12, 0)
        else:
            image[off + 1] = (image[off + 1] & 0x0F) | 0x20
            struct.pack_into("<i", image, off + 4, value)
    return hashlib.sha256(image).digest(), len(image) // 8


def policy():
    b = bytearray(256)
    b[:8] = b"EBPFPOL1"
    p16(b, 8, 1)
    p16(b, 10, 256)
    p32(b, 12, 256)
    # TEST_ONLY admits the machine-root/terminal-root capability bits the roles
    # use; the pause is deliberate because the publisher is a root effect.
    p32(b, 16, 1 << 1)
    # Both domains and both verifier profiles are needed: the roles are
    # component providers, while the caller and publisher are executor-root.
    p32(b, 20, (1 << 2) | (1 << 3))
    b[24:40] = REALM
    p64(b, 40, 1)
    b[80:112] = h("dispatch-host-policy")
    p64(b, 112, (1 << 2) | (1 << 3))
    # The policy ceiling admits the component roles' authority bits and the
    # publisher's root bit, so no descriptor is rejected for exceeding policy.
    p64(b, 120, POLICY_CAPABILITY)
    p64(b, 128, POLICY_EFFECT)
    p32(b, 136, 1000000)
    p32(b, 140, 1000000)
    p32(b, 144, 512)
    p32(b, 148, 7800)
    p32(b, 152, 1)
    p64(b, 160, 10304)
    p64(b, 168, 7800)
    b[176:208] = KERNEL_ABI
    return bytes(b)


def resource(value_size):
    b = bytearray(96)
    p32(b, 0, 1)
    p32(b, 4, 7)
    p32(b, 8, 2)
    p32(b, 12, 4)
    p32(b, 16, value_size)
    p32(b, 20, 1)
    p64(b, 40, 4 + value_size)
    p64(b, 48, (value_size + 7) & ~7)
    return bytes(b)


def descriptor(name, pol_digest, image_digest, insns, *, domain, use,
               provider_type, abi, context, schema, initial, value_size=0,
               component_id=None, capability=0, effect=0, contract=None,
               interface=None, elf_digest=None, capability_extra=0,
               exact_insn=0, image_hex=None):
    b = bytearray(1024)
    b[:8] = b"EBPFDES1"
    p16(b, 8, 1)
    p16(b, 10, 1024)
    p32(b, 12, 1024)
    # F_TEST_ONLY must mirror the policy's test-only flag, or the descriptor is
    # rejected for not matching the policy it claims.
    p32(b, 16, capability_extra)
    p32(b, 20, domain)
    p32(b, 24, use)
    p32(b, 28, 1)
    p32(b, 32, 2 if domain == 2 else 3)
    b[40:56] = REALM
    p64(b, 56, 1)
    b[64:96] = pol_digest
    b[96:128] = h("dispatch-host-policy")
    b[128:144] = component_id or h(name)[:16]
    p64(b, 144, 1)
    p64(b, 152, provider_type)
    p64(b, 160, 1)
    p64(b, 168, 1)
    b[176:208] = h("predecessor-policy")
    b[208:240] = h("predecessor-content")
    b[240:272] = contract or h("dispatch-contract")
    b[272:304] = interface or h("dispatch-prototype")
    b[304:336] = h("dispatch-authority")
    b[336:368] = h(name + "-abstract")
    b[368:400] = h(name + "-concrete")
    b[400:432] = elf_digest
    b[432:464] = bytes.fromhex(image_hex) if image_hex else image_digest
    b[464:496] = initial
    p64(b, 496, abi)
    p32(b, 504, 1)
    p32(b, 508, context)
    p64(b, 512, schema)
    p64(b, 520, capability)
    p64(b, 528, effect)
    p32(b, 536, 31)
    p32(b, 540, 0x210 if domain == 2 else 0x410)
    p32(b, 544, exact_insn or insns)
    p32(b, 548, 1000000)
    p32(b, 552, 512)
    p32(b, 556, context)
    p64(b, 568, context)
    if value_size:
        p32(b, 564, 1)
        b[576:672] = resource(value_size)
    return bytes(b)


def cms(payload, cert, key, output):
    raw = output.with_suffix(".payload")
    raw.write_bytes(payload)
    subprocess.run(["openssl", "cms", "-sign", "-binary", "-noattr",
                    "-nosmimecap", "-md", "sha256", "-in", str(raw),
                    "-signer", str(cert), "-inkey", str(key),
                    "-outform", "DER", "-out", str(output)], check=True)
    raw.unlink()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--objects", type=pathlib.Path, required=True)
    ap.add_argument("--output", type=pathlib.Path, required=True)
    ap.add_argument("--cert", type=pathlib.Path, required=True)
    ap.add_argument("--key", type=pathlib.Path, required=True)
    ap.add_argument("--call-btf-id", type=int, required=True)
    ap.add_argument("--publish-btf-id", type=int, required=True)
    ap.add_argument("--import-manifest", type=pathlib.Path, required=True)
    ap.add_argument("--package-manifest", type=pathlib.Path, required=True)
    # Measured by the loader's own builder; the kernel re-measures at seal and
    # compares, so these cannot be recomputed here.
    ap.add_argument("--caller-insns", type=int, required=True)
    ap.add_argument("--caller-digest", required=True)
    ap.add_argument("--publisher-insns", type=int, required=True)
    ap.add_argument("--publisher-digest", required=True)
    a = ap.parse_args()
    a.output.mkdir()

    pol = policy()
    pd = hashlib.sha256(b"eBPFOS-policy-v1\0" + pol).digest()
    (a.output / "policy.bin").write_bytes(pol)
    cms(b"eBPFOS-policy-v1\0" + pol, a.cert, a.key, a.output / "policy.p7s")

    contract = h("dispatch-contract")
    proto = h("dispatch-prototype")

    # The import manifest is produced from the package manifest, not written
    # here; this builder only delivers it and binds the caller to its digest.
    imp = a.import_manifest.read_bytes()
    if len(imp) != 10304:
        raise SystemExit(f"import manifest size {len(imp)} != 10304")
    (a.output / "caller.manifest.bin").write_bytes(imp)

    # Each entrypoint is its own component role; both share contract and
    # prototype, so the import table can describe either with one ceiling.
    #
    # The per-entrypoint identity comes from the measured package manifest, not
    # from a second parse of the object, so the descriptor describes exactly the
    # image the loader will build and the manifest has bound.
    import json
    measured = json.loads(a.package_manifest.read_text())
    names = {"syscall/dispatch_entry_one": "entry-one",
             "syscall/dispatch_entry_two": "entry-two"}
    entries = []
    for item in measured["entrypoints"]:
        entries.append((names[item["section"]],
                        bytes.fromhex(item["load_image_sha256"]),
                        item["instructions"]))
    if len(entries) != 2:
        raise SystemExit("package manifest must describe two entrypoints")

    for name, image_digest, insns in entries:
        # initial_map_sha256 is the loader's own printed. The kernel re-measures
        # the program image at seal time and requires this field to equal it, so
        # a role descriptor can only be admitted for the exact closure image the
        # package manifest measured.
        value = descriptor(
            name, pd, image_digest, insns, domain=3, use=12,
            provider_type=PROVIDER_TYPE, abi=CALL_ABI, context=304,
            schema=SCHEMA, initial=EMPTY, capability=ROLE_AUTHORITY,
            capability_extra=EBPFOS_COMPONENT_F_TEST_ONLY,
            effect=ROLE_EFFECT, contract=contract, interface=proto,
            component_id=h("dispatch-component")[:16],
            exact_insn=insns,
            elf_digest=hashlib.sha256(
                (a.objects / "dispatch.bpf.o").read_bytes()).digest())
        (a.output / f"{name}.descriptor.bin").write_bytes(value)
        cms(b"eBPFOS-admission-v1\0" + value, a.cert, a.key,
            a.output / f"{name}.p7s")

    call_n = a.caller_insns
    call_img = bytes.fromhex(a.caller_digest)
    caller = descriptor(
        "caller", pd, call_img, call_n, domain=2, use=11,
        provider_type=0x43414C4C45520001, abi=IMPORT_ABI, context=304,
        schema=IMPORT_SCHEMA, initial=hashlib.sha256(imp).digest(),
        value_size=len(imp), capability=AUTHORITY, effect=EFFECT,
        exact_insn=a.caller_insns, image_hex=a.caller_digest,
        capability_extra=EBPFOS_COMPONENT_F_TEST_ONLY,
        elf_digest=hashlib.sha256(
            (a.objects / "caller-dispatch.bpf.o").read_bytes()).digest())
    (a.output / "caller.descriptor.bin").write_bytes(caller)
    cms(b"eBPFOS-admission-v1\0" + caller, a.cert, a.key,
        a.output / "caller.p7s")

    pub_n = a.publisher_insns
    pub_img = bytes.fromhex(a.publisher_digest)
    # One manifest role per published role: the kernel validates each entry
    # against the sealed provider's own identity, so both roles are emitted at
    # their exact struct offsets rather than at one hand-placed block.
    root = bytearray(6200)
    p32(root, 0, 1)
    p32(root, 4, 2)
    p64(root, 8, OBJECT)
    # The kernel requires the manifest ceiling to equal the union of the role
    # authorities it measures; these roles issue no KOperation call, so the
    # measured union is zero and the manifest must say zero.
    p64(root, 16, 0)
    contents = []
    base = 24
    for offset, name, role in ((0, "entry-one", 0x43414C4C524F4C45),
                               (1, "entry-two", 0x43414C4C524F4C46)):
        at = base + offset * 96
        desc = (a.output / f"{name}.descriptor.bin").read_bytes()
        content = hashlib.sha256(b"eBPFOS-content-v1\0" + desc).digest()
        contents.append(content)
        p64(root, at, role)
        p64(root, at + 8, PROVIDER_TYPE)
        p64(root, at + 16, SCHEMA)
        p64(root, at + 24, ROLE_AUTHORITY)
        root[at + 32:at + 64] = content
        root[at + 64:at + 96] = contract
    # platform_digest trails the 64 role slots
    plat = 24 + 64 * 96
    root[plat:plat + 32] = h("dispatch-platform")
    (a.output / "publisher.manifest.bin").write_bytes(root)

    role_count = len(entries)
    publish_bytes = PUBLISH_HEADER_BYTES + role_count * PUBLISH_ROLE_BYTES
    publisher = descriptor(
        "publisher", pd, pub_img, pub_n, domain=2, use=10,
        provider_type=PUBLISHER_TYPE, abi=ROOT_ABI, context=publish_bytes,
        schema=ROOT_SCHEMA, initial=hashlib.sha256(root).digest(),
        value_size=len(root), component_id=ROLE_ID,
        capability=EBPFOS_EXECUTOR_ROOT_PUBLISH_CAPABILITY,
        effect=EBPFOS_EXECUTOR_ROOT_PUBLISH_EFFECT,
        exact_insn=a.publisher_insns, image_hex=a.publisher_digest,
        capability_extra=EBPFOS_COMPONENT_F_TEST_ONLY,
        elf_digest=hashlib.sha256(
            (a.objects / "publisher.bpf.o").read_bytes()).digest())
    (a.output / "publisher.descriptor.bin").write_bytes(publisher)
    cms(b"eBPFOS-admission-v1\0" + publisher, a.cert, a.key,
        a.output / "publisher.p7s")

    print("DISPATCH_PACKAGE_BUILD_PASS roles=%d publish_bytes=%d "
          "entry_insns=%s caller_insns=%d publisher_insns=%d" % (
              role_count, publish_bytes,
              ",".join(str(item[2]) for item in entries), call_n, pub_n))


if __name__ == "__main__":
    main()
