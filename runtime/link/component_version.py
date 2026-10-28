"""Component BPF objects and global/cgroup entry links through the libbpf C library."""
import ctypes as C
import errno
import fcntl
from functools import cache
import os
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[2]


def build_library(work, *, kernel_source=None):
    work = Path(work).resolve()
    kernel = Path(kernel_source).resolve() if kernel_source else ROOT/'kernel'
    work.mkdir(parents=True, exist_ok=True)
    bpf = work/'libbpf'
    bpf.mkdir(exist_ok=True)
    archive = bpf/'libbpf.a'
    library = work/'libcomponent.so'
    with (work/'build.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        # SDK copies can retain timestamps older than objects from another SDK.
        subprocess.run(['make', '-B', '-s', '-C', kernel/'tools/lib/bpf',
                        'OUTPUT='+str(bpf)+'/', 'EXTRA_CFLAGS=-fPIC', str(archive)], check=True)
        temporary = work/('libcomponent.'+str(os.getpid())+'.so')
        subprocess.run(['clang-18', '-O2', '-g', '-std=gnu11', '-shared', '-fPIC',
                        '-Wall', '-Wextra', '-Werror',
                        '-I'+str(kernel/'tools/include/uapi'),
                        '-I'+str(kernel/'tools/lib'), ROOT/'runtime/link/component_version.c',
                        archive, '-lelf', '-lz', '-lzstd', '-lpthread', '-o', temporary], check=True)
        os.replace(temporary, library)
    return library


@cache
def _default_library():
    return build_library('/var/tmp/ebpfos-rt-components/library')


def _library(path=None):
    path = path or os.environ.get('RT_COMPONENT_LIBRARY')
    if not path:
        path = _default_library()
    lib = C.CDLL(str(path), use_errno=True)
    names = C.POINTER(C.c_char_p)
    pointer = C.c_void_p
    u32 = C.POINTER(C.c_uint32)
    for name in ('open', 'reopen'):
        function = getattr(lib, 'rt_component_version_'+name)
        function.argtypes = [C.c_char_p, names, C.c_size_t, names, C.c_size_t, C.POINTER(pointer)]
        function.restype = C.c_int
    lib.rt_component_version_close.argtypes = [pointer]
    lib.rt_component_version_close.restype = None
    lib.rt_component_version_load.argtypes = [pointer, C.c_char_p, C.c_char_p]
    lib.rt_component_version_load.restype = C.c_int
    for name in ('pin', 'unpin'):
        function = getattr(lib, 'rt_component_version_'+name)
        function.argtypes = [pointer, C.c_char_p]
        function.restype = C.c_int
    lib.rt_component_version_add_table.argtypes = [pointer, C.c_char_p, u32, names, C.c_size_t]
    lib.rt_component_version_add_table.restype = C.c_int
    lib.rt_component_version_bind_objects.argtypes = [pointer, C.c_char_p]
    lib.rt_component_version_bind_objects.restype = C.c_int
    lib.rt_component_version_table_count.argtypes = [pointer]
    lib.rt_component_version_table_count.restype = C.c_size_t
    lib.rt_component_version_table_name.argtypes = [pointer, C.c_size_t]
    lib.rt_component_version_table_name.restype = C.c_char_p
    lib.rt_component_version_table_fd.argtypes = [pointer, C.c_size_t]
    lib.rt_component_version_table_fd.restype = C.c_int
    lib.rt_component_map_info.argtypes = [C.c_int, u32, u32, u32, u32]
    lib.rt_component_map_info.restype = C.c_int
    lib.rt_component_link_tables.argtypes = [C.c_int, u32, u32]
    lib.rt_component_link_tables.restype = C.c_int
    lib.rt_component_version_count.argtypes = [pointer]
    lib.rt_component_version_count.restype = C.c_size_t
    lib.rt_component_version_member.argtypes = [pointer, C.c_size_t]
    lib.rt_component_version_member.restype = C.c_char_p
    lib.rt_component_version_program.argtypes = [pointer, C.c_size_t]
    lib.rt_component_version_program.restype = C.c_int
    lib.rt_component_version_link.argtypes = [pointer, C.c_char_p]
    lib.rt_component_version_link.restype = C.c_int
    lib.rt_component_version_bind_cgroup.argtypes = [pointer, C.c_char_p]
    lib.rt_component_version_bind_cgroup.restype = C.c_int
    lib.rt_component_version_update.argtypes = [pointer, C.c_int, pointer]
    lib.rt_component_version_update.restype = C.c_int
    # Existing libraries keep their ordinary operations. Epoch operations
    # require these additive symbols; old libraries omit epoch listing fields.
    for name, arguments in {
        'rt_component_version_link_epoch': [pointer, C.c_char_p],
        'rt_component_version_update_epoch': [pointer, C.c_int, pointer, C.c_int, C.c_int],
        'rt_component_link_epoch_info': [C.c_int, u32, u32, u32],
    }.items():
        function = getattr(lib, name, None)
        if function is not None:
            function.argtypes, function.restype = arguments, C.c_int
    lib.rt_component_link_open.argtypes = [C.c_char_p]
    lib.rt_component_link_open.restype = C.c_int
    lib.rt_component_link_pin.argtypes = [C.c_int, C.c_char_p]
    lib.rt_component_link_pin.restype = C.c_int
    lib.rt_component_link_detach.argtypes = [C.c_int]
    lib.rt_component_link_detach.restype = C.c_int
    lib.rt_component_link_info.argtypes = [C.c_int, u32, u32, u32, C.POINTER(C.c_uint64), u32, u32, C.POINTER(C.c_uint64)]
    lib.rt_component_link_info.restype = C.c_int
    lib.rt_component_program_info.argtypes = [C.c_int, u32, u32]
    lib.rt_component_program_info.restype = C.c_int
    lib.rt_component_program_type.argtypes = [C.c_uint32]
    lib.rt_component_program_type.restype = C.c_char_p
    lib.rt_component_libbpf_version.restype = C.c_char_p
    return lib


def _check(result):
    if result < 0:
        raise OSError(-result, os.strerror(-result))
    return result


def _epoch_function(library, name):
    function = getattr(library, name, None)
    if function is None:
        raise OSError(errno.EOPNOTSUPP, 'component library lacks epoch operations')
    return function


def _text(value):
    return os.fsencode(value) if value is not None else None


class ComponentVersion:
    """Own the program fds of one component version, opened through a skeleton.

    The catalog supplies the entire member/entry set. Linux source compilation,
    differential/shared-type checks and final inline-unit preparation precede
    publication. The kernel checks BTF/ABI, context and program permissions at
    create/update; the BPF verifier runs when this object is loaded.
    """

    def __init__(self, component, path, *, library=None, pinned=False):
        self.component = component
        self.lib = _library(library)
        self.handle = C.c_void_p()
        entries = sorted(set(component['entry_points']))
        members = sorted(set(component['members']) | set(entries))
        names = (C.c_char_p * len(members))(*[m.encode() for m in members])
        roots = (C.c_char_p * len(entries))(*[m.encode() for m in entries])
        function = self.lib.rt_component_version_reopen if pinned else self.lib.rt_component_version_open
        _check(function(_text(path), names, len(members), roots, len(entries), C.byref(self.handle)))
        try:
            for table in sorted(component.get('operations_tables', []), key=lambda t: t['symbol']):
                if table.get('path'):
                    raise OSError(errno.EOPNOTSUPP, 'nested operations tables require native BTF support')
                bindings = [b for b in component['bindings'] if b['table'] == table['symbol']]
                if any('.' in b['slot'] for b in bindings):
                    raise OSError(errno.EOPNOTSUPP, 'nested method slots require native BTF support')
                slots = (C.c_uint32 * len(bindings))(*[int(b['slot']) for b in bindings])
                bound = (C.c_char_p * len(bindings))(*[b['function'].encode() for b in bindings])
                _check(self.lib.rt_component_version_add_table(self.handle, _text(table['symbol']),
                                                               slots, bound, len(bindings)))
        except BaseException:
            self.close()
            raise

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()

    def _open(self):
        if not self.handle.value:
            raise ValueError('component version is closed')
        return self.handle

    def close(self):
        if self.handle.value:
            self.lib.rt_component_version_close(self.handle)
            self.handle = C.c_void_p()

    def load(self, *, logs=None, module=None):
        _check(self.lib.rt_component_version_load(self._open(), _text(logs), _text(module)))
        return self

    def pin(self, path):
        _check(self.lib.rt_component_version_pin(self._open(), _text(path)))
        return self

    def unpin(self, path):
        _check(self.lib.rt_component_version_unpin(self._open(), _text(path)))

    def programs(self):
        result = []
        for index in range(self.lib.rt_component_version_count(self._open())):
            fd = self.lib.rt_component_version_program(self.handle, index)
            row = dict(member=self.lib.rt_component_version_member(self.handle, index).decode(), fd=fd)
            if fd >= 0:
                identity, kind = C.c_uint32(), C.c_uint32()
                _check(self.lib.rt_component_program_info(fd, C.byref(identity), C.byref(kind)))
                row.update(id=identity.value, type=kind.value)
                row['type_name'] = self.lib.rt_component_program_type(kind.value).decode()
                row['staged'] = row['type_name'] == 'native'
            result.append(row)
        return result

    def tables(self):
        result = []
        for index in range(self.lib.rt_component_version_table_count(self._open())):
            fd = self.lib.rt_component_version_table_fd(self.handle, index)
            row = dict(name=self.lib.rt_component_version_table_name(self.handle, index).decode(), fd=fd)
            if fd >= 0:
                identity, source, kind, variable = [C.c_uint32() for _ in range(4)]
                _check(self.lib.rt_component_map_info(fd, C.byref(identity), C.byref(source),
                                                     C.byref(kind), C.byref(variable)))
                row.update(id=identity.value, source_btf_id=source.value,
                           type_btf_id=kind.value, variable_btf_id=variable.value)
            result.append(row)
        return result

    def program_fd(self, member):
        for program in self.programs():
            if program['member'] == member:
                return program['fd']
        raise OSError(errno.ENOENT, 'component member is absent: '+member)

    def link(self, *, module=None, epoch=False):
        function = (_epoch_function(self.lib, 'rt_component_version_link_epoch')
                    if epoch else self.lib.rt_component_version_link)
        return ComponentLink(_check(function(self._open(), _text(module))), self.lib)

    def bind(self, *, scope='global', module=None, cgroup=None, epoch=False):
        if epoch and scope != 'global':
            raise OSError(errno.EOPNOTSUPP, 'layout epochs require global binding')
        if scope == 'object':
            if module is not None:
                raise ValueError('object binding resolves modules when the version is loaded')
            return ComponentLink(_check(self.lib.rt_component_version_bind_objects(self._open(), _text(cgroup))), self.lib)
        if scope == 'cgroup':
            if cgroup is None or module is not None:
                raise ValueError('cgroup binding requires a cgroup path and vmlinux targets')
            return ComponentLink(_check(self.lib.rt_component_version_bind_cgroup(self._open(), _text(cgroup))), self.lib)
        if scope != 'global':
            raise OSError(errno.EOPNOTSUPP, 'unsupported component binding scope: '+scope)
        if cgroup is not None:
            raise ValueError('a cgroup path requires cgroup scope')
        return self.link(module=module, epoch=epoch)

    @property
    def libbpf_version(self):
        return self.lib.rt_component_libbpf_version().decode()


class ComponentLink:
    def __init__(self, fd, library):
        self.fd, self.lib = fd, library

    @classmethod
    def open(cls, pin, *, library=None):
        lib = _library(library)
        return cls(_check(lib.rt_component_link_open(_text(pin))), lib)

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()

    def close(self):
        if self.fd >= 0:
            os.close(self.fd)
            self.fd = -1

    def pin(self, path):
        _check(self.lib.rt_component_link_pin(self.fd, _text(path)))
        return self

    def update(self, version, *, expected=None, migration=None, reverse=None):
        previous = expected._open() if expected else None
        if migration is not None or reverse is not None:
            function = _epoch_function(self.lib, 'rt_component_version_update_epoch')
            _check(function(version._open(), self.fd, previous, migration or 0, reverse or 0))
        else:
            _check(self.lib.rt_component_version_update(version._open(), self.fd, previous))
        return self

    def unlink(self, *, pin=None):
        _check(self.lib.rt_component_link_detach(self.fd))
        if pin is not None:
            os.unlink(pin)

    def info(self):
        count, revision, detached, source = C.c_uint32(), C.c_uint64(), C.c_uint32(), C.c_uint32()
        cgroup = C.c_uint64()
        function = self.lib.rt_component_link_info
        _check(function(self.fd, None, None, C.byref(count), C.byref(revision), C.byref(detached), C.byref(source), C.byref(cgroup)))
        targets, programs = (C.c_uint32 * count.value)(), (C.c_uint32 * count.value)()
        _check(function(self.fd, targets, programs, C.byref(count), C.byref(revision), C.byref(detached), C.byref(source), C.byref(cgroup)))
        tables = C.c_uint32()
        _check(self.lib.rt_component_link_tables(self.fd, None, C.byref(tables)))
        ids = (C.c_uint32 * tables.value)()
        _check(self.lib.rt_component_link_tables(self.fd, ids, C.byref(tables)))
        epoch = {}
        function = getattr(self.lib, 'rt_component_link_epoch_info', None)
        if function is not None:
            flags, migration, reverse = C.c_uint32(), C.c_uint32(), C.c_uint32()
            _check(function(self.fd, C.byref(flags), C.byref(migration), C.byref(reverse)))
            epoch = dict(epoch_flags=flags.value, migration_prog_id=migration.value,
                         reverse_prog_id=reverse.value)
        return dict(**epoch, operations_ids=list(ids), count=count.value, revision=revision.value, detached=bool(detached.value),
                    source_btf_id=source.value, cgroup_id=cgroup.value,
                    members=[dict(target_btf_id=t, program_id=p) for t, p in zip(targets, programs)])
