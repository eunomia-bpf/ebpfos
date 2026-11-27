"""Manual log15 replay adapter: retain copied buffers, change no load inputs.

Host imports the existing exporter only when explicitly invoked here. Guest
delegates to the unchanged census logger and observes its already-copied data.
No product module imports or calls this adapter.
"""
import ctypes as C
import json
from pathlib import Path
import sys


def buffers(attr):
    result = dict(insn_count=attr.insn_cnt, func_info_record_size=attr.func_info_rec_size,
                  line_info_record_size=attr.line_info_rec_size, prog_btf_fd=attr.prog_btf_fd,
                  attach_btf_id=attr.attach_btf_id, prog_flags=attr.prog_flags)
    for name, size in (('insns', attr.insn_cnt * 8),
                       ('func_info', attr.func_info_cnt * attr.func_info_rec_size),
                       ('line_info', attr.line_info_cnt * attr.line_info_rec_size),
                       ('native_seqs', attr.native_seqs_size),
                       ('ebpfos_field_accesses', attr.ebpfos_field_access_cnt * 16),
                       ('trusted_stack_sizes', attr.trusted_stack_size_cnt * 4)):
        address = getattr(attr, name)
        result[name] = C.string_at(address, size).hex() if address and size else ''
    return result


def btf_bytes(fd, lib):
    class BTFInfo(C.Structure):
        _fields_ = [('btf', C.c_uint64), ('btf_size', C.c_uint32), ('id', C.c_uint32),
                    ('name', C.c_uint64), ('name_len', C.c_uint32), ('kernel_btf', C.c_uint32)]
    class Query(C.Structure):
        _fields_ = [('fd', C.c_uint32), ('size', C.c_uint32), ('info', C.c_uint64)]
    info = BTFInfo()
    query = Query(fd, C.sizeof(info), C.addressof(info))
    # x86_64 is the existing census guest's syscall ABI.
    if lib.syscall(321, 15, C.byref(query), C.sizeof(query)) < 0:
        raise OSError(C.get_errno(), 'BPF_OBJ_GET_INFO_BY_FD(BTF size)')
    data = C.create_string_buffer(info.btf_size)
    info.btf = C.addressof(data)
    if lib.syscall(321, 15, C.byref(query), C.sizeof(query)) < 0:
        raise OSError(C.get_errno(), 'BPF_OBJ_GET_INFO_BY_FD(BTF bytes)')
    return data.raw[:info.btf_size]


def guest_main():
    import census_core
    original = census_core.direct_load

    def observe(lib, pid, raw, record, destination, level, log_bytes, cpu_seconds):
        copy = census_core.copy_load

        def copied(*args, **kwargs):
            storage, attr, keep = copy(*args, **kwargs)
            try:
                result = buffers(attr)
                if attr.prog_btf_fd:
                    try:
                        result['btf'] = btf_bytes(attr.prog_btf_fd, lib).hex()
                    except OSError as error:
                        result['btf_error'] = str(error)
                result.update(candidates=record.get('candidates'), boundary='unchanged copied syscall buffers before normal load')
                destination.with_name('site-inputs-' + destination.name).write_text(json.dumps(result) + '\n')
            except (OSError, ValueError) as error:
                record['site_capture_error'] = str(error)
            return storage, attr, keep

        census_core.copy_load = copied
        try:
            return original(lib, pid, raw, record, destination, level, log_bytes, cpu_seconds)
        finally:
            census_core.copy_load = copy

    census_core.direct_load = observe
    census_core.main()


def host_main():
    mount_bpffs = '--mount-bpffs' in sys.argv
    if mount_bpffs:
        sys.argv.remove('--mount-bpffs')
    from tools.aot import export
    original = export.guest

    def observed(*args, **kwargs):
        args = list(args)
        supplied = dict(args[3])
        supplied['census_core.py'] = supplied['census-load.py']
        supplied['census-load.py'] = Path(__file__).resolve()
        args[3] = supplied
        if mount_bpffs:
            # Ordinary libbpf PIN_BY_NAME maps need bpffs, which the minimal
            # guest does not mount. This is guest setup, not a map fixture or
            # a change to any program, load flag, verifier input or verdict.
            args[4] = ('/bin/busybox mkdir -p /sys/fs/bpf\n'
                '/bin/busybox mount -t bpf bpf /sys/fs/bpf '
                '> /output/bpffs-mount.stdout 2> /output/bpffs-mount.stderr\n'
                'echo $? > /output/bpffs-mount.rc\n' + args[4])
        return original(*args, **kwargs)

    export.guest = observed
    export.main()


if __name__ == '__main__':
    if Path(sys.argv[0]).name == 'census-load.py':
        guest_main()
    else:
        host_main()
