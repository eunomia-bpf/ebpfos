"""Source-built native component installation and object lifetime in KVM."""
import csv
import ctypes as C
import errno
import json
import os
from pathlib import Path
import socket
import subprocess
import sys

from runtime.link.api import Components, ComponentVersion, NativeComponent
from runtime.link.component_version import _library
from runtime.tests.component_guest import Observer


def main(mode):
    checks, observations, hits, observers = [], [], [], []
    def check(name, value):
        checks.append(dict(check=name, passed=int(bool(value))))
        if not value:
            raise AssertionError(name)
    def refused(name, action):
        try:
            action()
        except OSError as error:
            check(name, error.errno in (errno.EAGAIN, errno.EBUSY))
        else:
            raise AssertionError(name+' succeeded')
    def command(*args, success=True):
        result = subprocess.run([sys.executable, '/repo/tools/rt.py', 'components', *map(str,args)], capture_output=True, text=True)
        with Path('/output/commands.jsonl').open('a') as f:
            f.write(json.dumps(dict(argv=list(map(str,args)), returncode=result.returncode,
                                    stdout=result.stdout, stderr=result.stderr))+'\n')
        check('command_status', (result.returncode == 0) == success)
        return json.loads(result.stdout if success else result.stderr)
    family = int(Path('/sys/module/component_socket_fixture/parameters/family').read_text())
    def create():
        return socket.socket(family, socket.SOCK_STREAM)
    def observe(phase, sock, expected=(errno.ENOMSG, errno.EINVAL)):
        values = []
        for action in [lambda: sock.getsockopt(0x1234,0), lambda: sock.shutdown(socket.SHUT_RDWR)]:
            try:
                action()
            except OSError as error:
                values.append(error.errno)
            else:
                values.append(0)
        observations.append(dict(phase=phase, getsockopt_errno=values[0], shutdown_errno=values[1]))
        check(phase, tuple(values) == expected)
    def finish(observer, phase):
        hits.append(dict(phase=phase, counts=observer.counts()))
        observer.close()
    def inspect(version, tag):
        lib = version.lib
        lib.bpf_map_get_info_by_fd.argtypes = [C.c_int,C.c_void_p,C.POINTER(C.c_uint32)]
        lib.bpf_prog_get_info_by_fd.argtypes = [C.c_int,C.c_void_p,C.POINTER(C.c_uint32)]
        lib.bpf_map_lookup_elem.argtypes = [C.c_int,C.c_void_p,C.c_void_p]
        table = version.tables()[0]
        info, size = (C.c_uint32*6)(), C.c_uint32(24)
        check(tag+'_map_info',lib.bpf_map_get_info_by_fd(table['fd'],info,C.byref(size)) == 0)
        value, key = C.create_string_buffer(info[3]), C.c_uint32()
        check(tag+'_map_lookup',lib.bpf_map_lookup_elem(table['fd'],C.byref(key),value) == 0)
        ids = [int.from_bytes(value.raw[i:i+8],sys.byteorder) for i in range(0,len(value.raw)-7,8)]
        programs = version.programs()
        check(tag+'_all_map_members',sorted(n for n in ids if n) == sorted(p['id']for p in programs))
        for program in programs:
            info, size = (C.c_uint32*6)(), C.c_uint32(24)
            check(tag+'_program_info',lib.bpf_prog_get_info_by_fd(program['fd'],info,C.byref(size)) == 0)
            program.update(jit_bytes=info[4],translated_bytes=info[5])
        check(tag+'_code_kind',all((p['jit_bytes']==p['translated_bytes']==0)if p['staged']else
                                  (p['jit_bytes']>0 and p['translated_bytes']>0)for p in programs))
        Path('/output/programs-'+tag+'.json').write_text(json.dumps(programs)+'\n')
    def descriptor_btf():
        lib = _library()
        lib.btf__parse_elf.argtypes = [C.c_char_p,C.c_void_p]
        lib.btf__parse_elf.restype = C.c_void_p
        lib.libbpf_get_error.argtypes = [C.c_void_p]
        lib.libbpf_get_error.restype = C.c_long
        lib.btf__load_into_kernel.argtypes = [C.c_void_p]
        lib.btf__free.argtypes = [C.c_void_p]
        results = []
        for cohort in ['old','new']:
            for version in ['before','after']:
                value = lib.btf__parse_elf(('/inputs/frozen-'+cohort+'-'+version+'.o').encode(),None)
                check('parse_'+cohort+'_'+version,lib.libbpf_get_error(value) == 0 and bool(value))
                try:
                    result = lib.btf__load_into_kernel(value)
                    check('load_'+cohort+'_'+version,result == (0 if version=='after'else -errno.EINVAL))
                    results.append(dict(cohort=cohort,version=version,returncode=result))
                finally:
                    lib.btf__free(value)
        Path('/output/descriptor-btf.json').write_text(json.dumps(results)+'\n')
    try:
        with create() as sock:
            observe('original', sock)
        if mode == 'oracle':
            return
        descriptor_btf()
        component = Components.open('/inputs/catalog.json.gz').get('operations:rt_component_socket_ops')
        first, second = NativeComponent('/inputs/first'), NativeComponent('/inputs/second')
        common = ['--catalog','/inputs/catalog.json.gz','--component',component['id']]
        with first.load(component, module='component_socket_fixture', pin='/sys/fs/bpf/source_first') as one, \
             ComponentVersion(component, '/inputs/first.o') as bpf:
            check('source_members_native', len(one.programs()) == 3 and all(p['staged'] for p in one.programs()))
            inspect(one,'source_first')
            check('source_module_installed', Path('/sys/module/'+first.module).is_dir())
            try:
                first.load(component, module='component_socket_fixture')
            except OSError as error:
                check('module_collision_preserves_resident', error.errno == errno.EEXIST and Path('/sys/module/'+first.module).is_dir())
            else:
                raise AssertionError('module collision succeeded')
            with create() as sock:
                observe('loaded_unselected', sock)
            bpf.load(module='component_socket_fixture').pin('/sys/fs/bpf/verified')
            inspect(bpf,'verified')
            traced = Observer(bpf,'verified',native_module='component_socket_fixture')
            observers.append(traced)
            loaded = command('load',*common,'--native-bundle','/inputs/second','--module','component_socket_fixture','--pin','/sys/fs/bpf/source_second')
            check('command_native_count', loaded['staged_native'] == 3)
            with ComponentVersion(component, '/sys/fs/bpf/source_second', pinned=True) as two:
                inspect(two,'source_second')
                with one.bind(scope='object') as link:
                    link.pin('/sys/fs/bpf/source_link')
                    check('whole_table_published', link.info()['operations_ids'] == [one.tables()[0]['id']])
                    group = Path('/sys/fs/cgroup/rt_source')
                    group.mkdir()
                    try:
                        with two.bind(scope='object',cgroup=group) as selection:
                            check('native_cgroup_binding',selection.info()['cgroup_id'] != 0 and
                                  selection.info()['operations_ids'] == [two.tables()[0]['id']])
                            (group/'cgroup.procs').write_text(str(os.getpid()))
                            with create() as sock:
                                observe('native_cgroup_selected',sock,(errno.ENOSPC,errno.EROFS))
                            Path('/sys/fs/cgroup/cgroup.procs').write_text(str(os.getpid()))
                            with create() as sock:
                                observe('native_global_peer',sock,(errno.EOVERFLOW,errno.EFBIG))
                    finally:
                        Path('/sys/fs/cgroup/cgroup.procs').write_text(str(os.getpid()))
                        group.rmdir()
                    with create() as sock:
                        observe('source_first_temporary', sock, (errno.EOVERFLOW,errno.EFBIG))
                    retained = create()
                    observe('source_first_retained', retained, (errno.EOVERFLOW,errno.EFBIG))
                    link.update(bpf, expected=one)
                    observe('retained_after_update', retained, (errno.EOVERFLOW,errno.EFBIG))
                    with create() as sock:
                        observe('verified_new_object', sock, (errno.EOVERFLOW,errno.EFBIG))
                    one.unpin('/sys/fs/bpf/source_first')
                    one.close()
                    refused('native_retained_before_object_close', lambda: first.uninstall(wait=0.2))
                    command('update',*common,'--version-pin','/sys/fs/bpf/source_second',
                            '--expected-version-pin','/sys/fs/bpf/verified','--link-pin','/sys/fs/bpf/source_link')
                    check('second_whole_table_published',link.info()['operations_ids'] == [two.tables()[0]['id']])
                    retained.close()
                    first.uninstall(wait=10)
                    check('old_native_module_retired', not Path('/sys/module/'+first.module).exists())
                    with create() as sock:
                        observe('source_second_temporary', sock, (errno.ENOSPC,errno.EROFS))
                    retained = create()
                    observe('source_second_retained', retained, (errno.ENOSPC,errno.EROFS))
                    command('unlink','--link-pin','/sys/fs/bpf/source_link')
                    check('detached', link.info()['detached'])
                    observe('source_second_after_detach', retained, (errno.ENOSPC,errno.EROFS))
                    with create() as sock:
                        observe('original_after_detach', sock)
                two.close()
                result = command('unload',*common,'--version-pin','/sys/fs/bpf/source_second',
                                 '--native-bundle','/inputs/second',success=False)
                check('unload_retained_errno', result['errno'] in (errno.EAGAIN,errno.EBUSY))
                check('unpin_preserves_live_object_code', not Path('/sys/fs/bpf/source_second').exists() and Path('/sys/module/'+second.module).exists())
                observe('source_second_after_unpin',retained,(errno.ENOSPC,errno.EROFS))
                retained.close()
                command('unload',*common,'--version-pin','/sys/fs/bpf/source_second','--native-bundle','/inputs/second')
                check('retired_native_module_removed', not Path('/sys/module/'+second.module).exists())
            check('verified_methods_observed', traced.counts()[:2] == [1,1])
            finish(traced, 'verified_methods_and_original_cleanup')
            bpf.unpin('/sys/fs/bpf/verified')
        # Failed load and failed pin must remove only the newly installed body.
        try:
            first.load(component,module='missing_source_module')
        except OSError:
            check('failed_load_removes_new_module', not Path('/sys/module/'+first.module).exists())
        else:
            raise AssertionError('missing target module succeeded')
        existing = Path('/sys/fs/bpf/existing')
        existing.mkdir()
        try:
            first.load(component,module='component_socket_fixture',pin=existing)
        except OSError as error:
            check('failed_pin_preserves_directory', error.errno == errno.EEXIST and existing.is_dir())
            check('failed_pin_removes_new_module', not Path('/sys/module/'+first.module).exists())
        else:
            raise AssertionError('existing pin directory overwritten')
        existing.rmdir()
        check('all_pins_removed', not list(Path('/sys/fs/bpf').iterdir()))
    finally:
        for observer in observers:
            observer.close()
        for name, fields, rows in [('checks.csv',['check','passed'],checks),
                                   ('observations.csv',['phase','getsockopt_errno','shutdown_errno'],observations)]:
            with (Path('/output')/name).open('w',newline='') as f:
                writer = csv.DictWriter(f,fields,lineterminator='\n');writer.writeheader();writer.writerows(rows)
        Path('/output/call-hits.json').write_text(json.dumps(hits)+'\n')


main(sys.argv[1])
