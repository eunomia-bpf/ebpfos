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


def map_info(fd, lib):
    """Observe an already duplicated map FD; leave copied load inputs intact."""
    info = {}
    for line in Path('/proc/self/fdinfo', str(fd)).read_text().splitlines():
        key, separator, value = line.partition(':')
        if separator and key in ('map_id', 'map_type', 'key_size', 'value_size', 'max_entries'):
            info[key] = int(value.strip())
    if 'map_id' not in info:
        return None
    # The stable bpf_map_info prefix identifies this component's own map.
    class MapInfo(C.Structure):
        _fields_ = [('type',C.c_uint32),('id',C.c_uint32),('key_size',C.c_uint32),
            ('value_size',C.c_uint32),('max_entries',C.c_uint32),('flags',C.c_uint32),('name',C.c_char*16)]
    class Query(C.Structure):
        _fields_ = [('fd',C.c_uint32),('size',C.c_uint32),('info',C.c_uint64)]
    native = MapInfo()
    query = Query(fd,C.sizeof(native),C.addressof(native))
    if lib.syscall(321,15,C.byref(query),C.sizeof(query)) < 0:
        info['info_error'] = C.get_errno()
        return info
    info['name'] = native.name.decode(errors='replace')
    if info['name'] == 'uc1_redis_state' and native.key_size == 4:
        class Lookup(C.Structure):
            _fields_ = [('fd',C.c_uint32),('pad',C.c_uint32),('key',C.c_uint64),
                ('value',C.c_uint64),('flags',C.c_uint64)]
        key = C.c_uint32(0)
        value = C.create_string_buffer(native.value_size)
        lookup = Lookup(fd,0,C.addressof(key),C.addressof(value),0)
        rc = lib.syscall(321,1,C.byref(lookup),C.sizeof(lookup))
        info['key0_read_error'] = C.get_errno() if rc < 0 else 0
        info['key0_all_zero'] = not any(value.raw) if rc == 0 else None
    return info


def retained_log_load(function, lib, pid, raw, record, destination, level, log_bytes, cpu_seconds):
    """Retain only the logger buffer when its child is killed; no new verdict."""
    import mmap
    from types import FunctionType
    path = destination.with_name('live-' + destination.stem + '.log')
    record['retained_log_buffer'] = str(path)
    record['retained_log_boundary'] = 'partial bytes only if syscall does not finish; no terminal verdict'
    with path.open('w+b') as file:
        file.truncate(log_bytes)
        with mmap.mmap(file.fileno(), log_bytes, access=mmap.ACCESS_WRITE) as mapping:
            buffer = [(C.c_char * log_bytes).from_buffer(mapping)]
            class LoggerC:
                def __getattr__(self, name):
                    return getattr(C, name)
                def create_string_buffer(self, size, *args):
                    if not args and size == log_bytes:
                        return buffer[0]
                    return C.create_string_buffer(size, *args)
            # Use the unchanged direct loader with only its log allocation
            # backed by this file. copy_load and its supplied buffers are intact.
            namespace = dict(function.__globals__, C=LoggerC())
            load = FunctionType(function.__code__, namespace, function.__name__,
                                function.__defaults__, function.__closure__)
            try:
                return load(lib, pid, raw, record, destination, level, log_bytes, cpu_seconds)
            finally:
                buffer.clear()


def guest_main():
    retain_log = '--retain-live-log' in sys.argv
    if retain_log:
        sys.argv.remove('--retain-live-log')
    import census_core
    original = census_core.direct_load

    def observe(lib, pid, raw, record, destination, level, log_bytes, cpu_seconds):
        copy = census_core.copy_load

        def copied(*args, **kwargs):
            args = list(args)
            duplicate = args[2]
            maps = {}
            def observed_duplicate(fd):
                retained = duplicate(fd)
                try:
                    info = map_info(retained,lib)
                    if info is not None:
                        maps[fd] = dict(source_fd=fd,copied_fd=retained,**info)
                except (OSError,ValueError) as error:
                    maps[fd] = dict(source_fd=fd,copied_fd=retained,observation_error=str(error))
                return retained
            args[2] = observed_duplicate
            storage, attr, keep = copy(*args, **kwargs)
            try:
                result = buffers(attr)
                result['map_objects'] = list(maps.values())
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
            return (retained_log_load(original, lib, pid, raw, record, destination, level, log_bytes, cpu_seconds)
                    if retain_log else original(lib, pid, raw, record, destination, level, log_bytes, cpu_seconds))
        finally:
            census_core.copy_load = copy

    census_core.direct_load = observe
    census_core.main()


def host_main():
    retain_log = '--retain-live-log' in sys.argv
    if retain_log:
        sys.argv.remove('--retain-live-log')
    log_bytes = None
    if '--log-bytes' in sys.argv:
        index = sys.argv.index('--log-bytes')
        log_bytes = int(sys.argv[index + 1])
        del sys.argv[index:index + 2]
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
        if retain_log:
            args[4] = args[4].replace('/census-load.py ', '/census-load.py --retain-live-log ', 1)
        if log_bytes is not None:
            # Forward the existing census logger's buffer option only.
            args[4] = args[4].replace('/census-load.py ',
                '/census-load.py --log-bytes %d ' % log_bytes, 1)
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
