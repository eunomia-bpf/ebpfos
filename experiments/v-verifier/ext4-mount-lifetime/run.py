# SPDX-License-Identifier: GPL-2.0-only
"""Check ext4 mount lifetimes around safe publication on a disposable snapshot."""
import json
from pathlib import Path
import struct
import sys

from runtime.tests.fixtures.safety_policy import component_files
from tools.aot.elf import ELF
from tools.eval.workloads.applications import runtime_dependencies
from tools.kvm_guest import guest

from check import check

HERE = Path(__file__).resolve().parent


def check_sites(vmlinux):
    """Reject a different x86-64 layout before arming the guest probes."""
    kernel = ELF(vmlinux, relocatable=False)
    bodies = {}
    addresses = {}
    for _, name, index, addr, size in kernel.functions():
        if name in {"ext4_fill_super", "ext4_put_super", "__brelse", "ext4_has_journal_option",
                    "__ext4_sb_bread_gfp", "kfree", "__kmalloc_cache_noprof", "ext4_group_desc_init",
                    "ext4_block_bitmap", "ext4_inode_bitmap", "ext4_inode_table",
                    "ext4_free_group_clusters", "ext4_free_inodes_count", "ext4_itable_unused_count"}:
            section = kernel.sections[index]
            pos = addr - section.header[3]
            assert name not in bodies
            bodies[name] = section.data[pos:pos + size]
            addresses[name] = addr
    fill = bodies["ext4_fill_super"]
    put = bodies["ext4_put_super"]
    assert bodies["ext4_has_journal_option"].startswith(bytes.fromhex("8b 4f 78 48 c7 c0"))
    # b_data into rcx/rax, then s_es into the same private object in r14.
    assert fill[0x3a2:0x3ae] == bytes.fromhex("498b4d28 4a8d0421 49894668")
    assert fill[0x9b8:0x9c4] == bytes.fromhex("498b4528 488d0c30 49894e68")
    # Store the accepted buffer in s_sbh, immediately before the installed probe.
    assert fill[0x524:0x528] == bytes.fromhex("4d896e60")
    assert put[0x2ef:0x2fa] == bytes.fromhex("49c786 58030000 00000000")
    # First allocation size in edx, result in rax before the null test.
    assert fill[0x29:0x33] == bytes.fromhex("bac0080000 bec00d0000")
    assert fill[0x38:0x41] == bytes.fromhex("41bcf4ffffff 4885c0")
    # Each probe observes the private base at the original 64-byte comparison.
    for name, low in (("block_bitmap", "8b0e"), ("inode_bitmap", "8b4e04"),
                      ("inode_table", "8b4e08")):
        assert bodies["ext4_" + name].startswith(bytes.fromhex(low + "488b8758030000 48833840"))
    for name, low in (("free_group_clusters", "0c"), ("free_inodes_count", "0e"),
                      ("itable_unused_count", "1c")):
        assert bodies["ext4_" + name].startswith(bytes.fromhex(
            "0fb74e" + low + "488b9758030000 31c0 48833a40"))
    group = bodies["ext4_group_desc_init"]
    for pos, code in ((0x23f, "488b8b58030000 48833940 4889442410 7209 8b4020"),
                      (0x2d4, "488b8358030000 48833840 720e 488b4c2410 8b4124"),
                      (0x36c, "488b8358030000 48833840 720e 488b4c2410 8b4128")):
        assert group[pos - 7:].startswith(bytes.fromhex(code))
    # The parent in rbx receives r15, then clears it on failed mounts.
    assert fill[0x7b:0x82] == bytes.fromhex("4c89bb 58030000")
    assert fill[0x832:0x83d] == bytes.fromhex("48c783 58030000 00000000")
    assert fill[0x88e:0x891] == bytes.fromhex("4c89ff")
    # put_super passes rbx in rdi before restoring registers and tail calling kfree.
    assert put[0x326:0x332] == bytes.fromhex("4889df 5b 415c 415d 415e 415f")
    # On the noload path, rdi carries the private pointer through both tests
    # to the call. Leave the redirectable instruction itself untouched.
    assert fill[0x1046:0x1057] == bytes.fromhex("488bbb58030000 f6477901 0f85ac000000")
    assert fill[0x1103:0x1117] == bytes.fromhex("f6435001 750e 488b4768 f6406004 0f85e3000000")
    # Capture the second return before checking for an error or storing s_es.
    assert fill[0x989:0x98c] == bytes.fromhex("4989c5")
    assert fill[0x993:0x999] == bytes.fromhex("483d00f0ffff")
    for name, pos, target in (("ext4_fill_super", 0x33, "__kmalloc_cache_noprof"),
                              ("ext4_fill_super", 0x984, "__ext4_sb_bread_gfp"),
                              ("ext4_fill_super", 0x1117, "ext4_has_journal_option"),
                              ("ext4_fill_super", 0x430, "__brelse"),
                              ("ext4_fill_super", 0x927, "__brelse"),
                              ("ext4_fill_super", 0x7f1, "__brelse"),
                              ("ext4_put_super", 0x2ea, "__brelse"),
                              ("ext4_fill_super", 0x891, "kfree"),
                              ("ext4_put_super", 0x332, "kfree")):
        call = bodies[name][pos:pos + 5]
        assert call[0] == (0xe9 if name == "ext4_put_super" and target == "kfree" else 0xe8)
        disp = int.from_bytes(call[1:], "little", signed=True)
        assert addresses[name] + pos + 5 + disp == addresses[target]

    notes, = (section.data for section in kernel.sections if section.name == ".notes")
    assert notes and b"GNU\0" in notes
    return notes


def stage_recorder(files, perf, slang):
    """Resolve the recorder and the libraries shipped beside its terminal library."""
    libdir = "lib/x86_64-linux-gnu"
    recorder = {"perf": perf, f"{libdir}/libslang.so.2": slang}
    for name, source in runtime_dependencies(recorder, [(slang.parent, libdir)]).items():
        # Preserve the runtime already selected for the publication command.
        files.setdefault(name, source)
    files.update(recorder)


def run(tree, component, perf, slang, out):
    if not __debug__:
        raise RuntimeError("Mount checks require assertions")
    notes = check_sites(tree / "inputs/native.vmlinux")
    out.mkdir()
    expected = json.loads((HERE / "config.json").read_text())
    name, = expected["entry_points"]
    config = component / "component.json"
    obj = component / "version.o"
    manifest = json.loads(config.read_text())
    assert manifest == expected
    image = ELF(obj, machine=247)
    assert not any(s.name == ".bpf.native" and s.data for s in image.sections)
    code, = (s.data for s in image.sections if s.name == "component/" + name)
    assert code and len(code) % 8 == 0 and 0x85 not in code[::8]
    files = component_files(out)
    snapshot = "runtime/measure/host_contention.py"
    files[snapshot] = HERE.parents[2] / snapshot
    (out / "expected.notes").write_bytes(notes)
    files["expected.notes"] = out / "expected.notes"
    files.update({"reader/component.json": config, "reader/version.o": obj})
    stage_recorder(files, perf, slang)
    disk = tree / "inputs/workloads/compilation/workload-data.ext4"
    # Pin the snapshot geometry independently of the recorded hit counts.
    with disk.open("rb") as stream:
        stream.seek(1024)
        sb = stream.read(1024)
    assert struct.unpack_from("<H", sb, 56) == (0xef53,)
    assert struct.unpack_from("<I", sb, 4) == (1048576,)
    assert struct.unpack_from("<I", sb, 336) == (0,)
    assert struct.unpack_from("<II", sb, 20) == (0, 2)
    assert struct.unpack_from("<I", sb, 32) == (32768,)
    assert struct.unpack_from("<H", sb, 254) == (64,)
    before = disk.stat()
    args = ["-drive", "if=virtio,format=raw,snapshot=on,file=" + str(disk)]
    (out / "inputs.json").write_text(json.dumps(dict(notes=notes.hex(), args=args, size=before.st_size,
        mtime=before.st_mtime_ns, instructions=len(code) // 8, component=str(component))))
    guest(out / "staging", out, tree / "inputs/native.bzImage", files,
          (HERE / "launch.sh").read_text(), "guest", memory_mib=4096,
          extra_qemu_args=args, retire_staging=True)
    after = disk.stat()
    assert (before.st_size, before.st_mtime_ns) == (after.st_size, after.st_mtime_ns)
    check(out)


if __name__ == "__main__":
    run(*(Path(arg).resolve() for arg in sys.argv[1:]))
