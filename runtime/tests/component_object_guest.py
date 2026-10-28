"""Real component-table object creation and retained-file controls."""
import csv
import ctypes as C
import errno
import json
import os
from pathlib import Path
import socket
import stat
import subprocess
import sys
from runtime.link.api import Components, ComponentVersion, ComponentLink
from runtime.tests.component_guest import Observer

NAME = 'operations:rt_component_file_ops'
CATALOG = '/inputs/catalog.json.gz'
libc = C.CDLL(None, use_errno=True)
libc.ioctl.restype = C.c_long


def main(mode, kind='file'):
    inode = kind == 'inode'
    sockets = kind == 'socket'
    name, module, members = {
        'file': (NAME, 'component_object_fixture', ['rt_component_ioctl','rt_component_seek']),
        'inode': ('operations:rt_component_inode_ops', 'component_inode_fixture',
                  ['rt_component_getattr','rt_component_setattr']),
        'socket': ('operations:rt_component_socket_ops', 'component_socket_fixture',
                   ['rt_component_getsockopt','rt_component_shutdown','rt_component_socket_release']),
    }[kind]
    checks, observations, observers, calls, files = [], [], [], [], []
    paths = {}
    def check(name, condition):
        checks.append(dict(check=name, passed=int(bool(condition))))
        if not condition:
            raise AssertionError(name)
    def opened(existing=None):
        path = paths[existing] if existing is not None else '/mnt/component/'+str(len(files))
        if sockets:
            family = int(Path('/sys/module/component_socket_fixture/parameters/family').read_text())
            fd = socket.socket(family, socket.SOCK_STREAM).detach()
        else:
            fd = os.open(path, os.O_CREAT|os.O_RDWR, 0o600) if inode else os.open('/dev/rt-component', os.O_RDWR)
        paths[fd] = path
        files.append(fd)
        return fd
    def observe(phase, fd, delta=(10, 20)):
        if inode or sockets:
            values = []
            def getsockopt():
                value, length = C.c_int(), C.c_int(4)
                if libc.getsockopt(fd, 0x1234, 0, C.byref(value), C.byref(length)):
                    raise OSError(C.get_errno(), 'getsockopt')
            def shutdown():
                if libc.shutdown(fd, socket.SHUT_RDWR):
                    raise OSError(C.get_errno(), 'shutdown')
            operations = [getsockopt,shutdown] if sockets else [lambda: os.fstat(fd), lambda: os.fchmod(fd, 0o600)]
            for operation in operations:
                try:
                    operation()
                    values.append(0)
                except OSError as error:
                    values.append(error.errno)
            expected = {(10,20): [errno.ENOMSG,errno.EINVAL],
                        (110,220): [errno.EOVERFLOW,errno.EFBIG],
                        (1110,2220): [errno.ENOSPC,errno.EROFS]}[delta]
            labels = ['getsockopt_errno','shutdown_errno'] if sockets else ['getattr_errno','setattr_errno']
            observations.append(dict(phase=phase, fd=fd, **dict(zip(labels,values))))
        else:
            values = [os.lseek(fd, 7, os.SEEK_SET), libc.ioctl(fd, 7, 0)]
            expected = [7+delta[0], 7+delta[1]]
            observations.append(dict(phase=phase, fd=fd, seek=values[0], ioctl=values[1]))
        check(phase, values == expected)
    def close_temporary():
        if sockets:
            fd = opened();files.remove(fd);os.close(fd)
    def record(phase, observer, *, native=False):
        counts = observer.counts()
        row = dict(phase=phase, counts=counts[:2] if sockets else counts)
        calls.append(row)
        if sockets and native:
            # Both versions use the same resident cleanup function. Report
            # one observer for that function, without assigning it to a version.
            calls.append(dict(phase=phase.split('_')[0]+'_native_cleanup',
                              counts=[], native_counts=counts[2:]))
    def inspect_socket_version(version, tag):
        if not sockets: return
        # Read the kernel's public info prefixes and immutable map value.
        # Operations-map lookup returns program IDs in aligned method slots,
        # with zero non-method bytes; no Linux layout is written here.
        lib = version.lib
        lib.bpf_map_get_info_by_fd.argtypes = [C.c_int,C.c_void_p,C.POINTER(C.c_uint32)]
        lib.bpf_prog_get_info_by_fd.argtypes = [C.c_int,C.c_void_p,C.POINTER(C.c_uint32)]
        lib.bpf_map_lookup_elem.argtypes = [C.c_int,C.c_void_p,C.c_void_p]
        table = version.tables()[0]
        info, size = (C.c_uint32*6)(), C.c_uint32(24)
        result = lib.bpf_map_get_info_by_fd(table['fd'],info,C.byref(size))
        if result: raise OSError(-result,'map info')
        value, key = C.create_string_buffer(info[3]), C.c_uint32()
        result = lib.bpf_map_lookup_elem(table['fd'],C.byref(key),value)
        if result: raise OSError(-result,'operations lookup')
        ids = [int.from_bytes(value.raw[i:i+8],sys.byteorder) for i in range(0,len(value.raw)-7,8)]
        programs = version.programs();by_name = {p['member']:p['id'] for p in programs}
        expected = [by_name[b['function']] for b in component['bindings']]
        check(tag+'_complete_map_members',sorted(n for n in ids if n) == sorted(expected))
        for program in programs:
            info, size = (C.c_uint32*6)(), C.c_uint32(24)
            result = lib.bpf_prog_get_info_by_fd(program['fd'],info,C.byref(size))
            if result: raise OSError(-result,'program info')
            program.update(jit_bytes=info[4],translated_bytes=info[5])
        check(tag+'_real_code_kinds',all(
            (p['jit_bytes']==p['translated_bytes']==0) if p['staged'] else
            (p['jit_bytes']>0 and p['translated_bytes']>0) for p in programs))
        Path('/output/programs-'+tag+'.json').write_text(json.dumps(programs)+'\n')
    def refused(name, function, expected):
        try:
            function()
        except OSError as error:
            check(name+'_errno_'+str(error.errno), error.errno == expected)
            return
        raise AssertionError(name+' unexpectedly succeeded')
    def move(group):
        (group/'cgroup.procs').write_text(str(os.getpid()))
    def command(*args, success=True):
        process = subprocess.run([sys.executable, '/repo/tools/rt.py', 'components', *map(str,args)],
                                 capture_output=True, text=True)
        with Path('/output/commands.jsonl').open('a') as stream:
            stream.write(json.dumps(dict(argv=list(map(str,args)), returncode=process.returncode,
                                        stdout=process.stdout, stderr=process.stderr))+'\n')
        check('command_status', (process.returncode == 0) == success)
        return json.loads(process.stdout if success else process.stderr)
    root = Path('/sys/fs/cgroup');group = root/'component'
    try:
        if not inode and not sockets:
            major, minor = map(int, Path('/sys/class/misc/rt-component/dev').read_text().split(':'))
            if not Path('/dev/rt-component').exists():
                os.mknod('/dev/rt-component', stat.S_IFCHR|0o600, os.makedev(major,minor))
        original = opened();observe('native', original)
        if mode == 'oracle':
            for i in range(4):observe('native_new_'+str(i), opened())
            return
        component = Components.open(CATALOG).get(name)
        check('discovered_members', component['members'] == members)
        with ComponentVersion(component, '/inputs/first.o') as first, \
             ComponentVersion(component, '/inputs/second.o') as second:
            check('embedded_map_marker', len(first.tables()) == 1 and first.tables()[0]['fd'] == -1)
            first.load(module=module, logs='/output/first-logs').pin('/sys/fs/bpf/api_first')
            second.load(module=module, logs='/output/second-logs').pin('/sys/fs/bpf/api_second')
            inspect_socket_version(first,'api_first');inspect_socket_version(second,'api_second')
            if sockets:
                check('native_release_is_staged', [p['staged']for p in first.programs()] == [False,False,True])
            table = first.tables()[0]
            check('native_btf_map', table['source_btf_id'] > 1 and table['type_btf_id'] > 0 and table['variable_btf_id'] > 0)
            one, two = Observer(first, 'object-first', native_module=module), Observer(second, 'object-second', native_module=module)
            observers += [one,two]
            check('loaded_unselected', one.counts() == two.counts() == [0]*len(members))
            with first.bind(scope='object') as link:
                link.pin('/sys/fs/bpf/api_link')
                if inode:
                    # An unrelated live inode must not retain this component's maps.
                    Path('/output/unrelated-inode').write_text('retained through module unload\n')
                check('complete_table_link', link.info()['count'] == 0 and link.info()['operations_ids'] == [table['id']])
                refused('owner_conflict', lambda: second.bind(scope='object'), errno.EBUSY)
                observe('old_native_file', original)
                if inode: observe('reopen_old_native_inode', opened(original))
                selected = opened();observe('selected_global', selected, (110,220))
                duplicate = os.dup(selected);files.append(duplicate)
                observe('duplicate_selected_file', duplicate, (110,220))
                close_temporary()
                link.update(second, expected=first)
                refused('stale_update', lambda: link.update(first, expected=first), errno.EPERM)
                observe('retained_first', selected, (110,220))
                if inode: observe('reopen_first_inode_after_update', opened(selected), (110,220))
                changed = opened();observe('new_second', changed, (1110,2220))
                close_temporary()
                check('updated_map_ids', link.info()['operations_ids'] == [second.tables()[0]['id']])
            with ComponentLink.open('/sys/fs/bpf/api_link') as link:
                observe('pin_keeps_selection', opened(), (1110,2220))
                link.unlink(pin='/sys/fs/bpf/api_link')
            observe('detach_future_native', opened())
            observe('detach_keeps_first_file', selected, (110,220))
            observe('detach_keeps_second_file', changed, (1110,2220))
            if inode: observe('reopen_second_inode_after_detach', opened(changed), (1110,2220))
            group.mkdir()
            with first.bind(scope='object') as global_link, second.bind(scope='object', cgroup=group) as local:
                observe('global_fallback', opened(), (110,220))
                move(group)
                private = opened();observe('creator_cgroup', private, (1110,2220))
                move(root)
                observe('move_keeps_object', private, (1110,2220))
                observe('peer_uses_global', opened(), (110,220))
                local.unlink()
                move(group);observe('detach_restores_global', opened(), (110,220));move(root)
                observe('old_cgroup_file_retained', private, (1110,2220))
            group.rmdir()
            observe('final_close_restores_native', opened())
            record('api_first',one,native=True);record('api_second',two)
            check('api_jit_executed', all(v > 0 for v in one.counts()+two.counts()))
            one.close();two.close()
        common = ['--catalog', CATALOG, '--component', name]
        for version in ['first','second']:
            command('load', *common, '--module', module, '--object', '/inputs/'+version+'.o',
                    '--pin', '/sys/fs/bpf/cli_'+version)
        listed = command('list', *common, '--version-pin', '/sys/fs/bpf/cli_first')
        check('command_lists_table', len(listed['tables']) == 1 and listed['tables'][0]['id'] > 0)
        if sockets:
            check('command_lists_staged_release', listed['staged_native'] == 1 and [p['staged']for p in listed['programs']] == [False,False,True])
        with ComponentVersion(component, '/sys/fs/bpf/cli_first', pinned=True) as first, \
             ComponentVersion(component, '/sys/fs/bpf/cli_second', pinned=True) as second:
            inspect_socket_version(first,'command_first');inspect_socket_version(second,'command_second')
            one, two = Observer(first, 'command-object-first', native_module=module), Observer(second, 'command-object-second', native_module=module)
            observers += [one,two]
            command('bind', *common, '--version-pin', '/sys/fs/bpf/cli_first', '--scope', 'object', '--pin', '/sys/fs/bpf/cli_link')
            a = opened();observe('command_first', a, (110,220))
            close_temporary()
            command('update', *common, '--version-pin', '/sys/fs/bpf/cli_second', '--expected-version-pin', '/sys/fs/bpf/cli_first',
                    '--link-pin', '/sys/fs/bpf/cli_link')
            observe('command_retained_first', a, (110,220))
            if inode: observe('command_reopen_first_inode', opened(a), (110,220))
            b = opened();observe('command_second', b, (1110,2220))
            close_temporary()
            failed = command('update', *common, '--version-pin', '/sys/fs/bpf/cli_first', '--expected-version-pin', '/sys/fs/bpf/cli_first',
                             '--link-pin', '/sys/fs/bpf/cli_link', success=False)
            check('command_stale_errno', failed['errno'] == errno.EPERM)
            command('unlink', '--link-pin', '/sys/fs/bpf/cli_link')
            observe('command_future_native', opened())
            observe('command_old_second_retained', b, (1110,2220))
            group.mkdir()
            command('bind', *common, '--version-pin', '/sys/fs/bpf/cli_first', '--scope', 'object', '--cgroup', group,
                    '--pin', '/sys/fs/bpf/cli_group')
            observe('command_cgroup_peer_native', opened())
            move(group);held = opened();observe('command_cgroup_created', held, (110,220));move(root)
            observe('command_cgroup_move_retained', held, (110,220))
            command('unlink', '--link-pin', '/sys/fs/bpf/cli_group');group.rmdir()
            observe('command_cgroup_detach_retained', held, (110,220))
            record('command_first',one,native=True);record('command_second',two)
            check('command_jit_executed', all(v > 0 for v in one.counts()+two.counts()))
            one.close();two.close()
        for pin in ['api_first','api_second','cli_first','cli_second']:
            command('unload', *common, '--version-pin', '/sys/fs/bpf/'+pin)
        check('pins_removed', not list(Path('/sys/fs/bpf').iterdir()))
        observe('existing_object_after_unpin', selected, (110,220))
        if inode: observe('reopen_inode_after_unpin', opened(selected), (110,220))
    finally:
        move(root)
        for fd in files:os.close(fd)
        for observer in observers:observer.close()
        fields = ['phase','fd','getsockopt_errno','shutdown_errno'] if sockets else ['phase','fd','getattr_errno','setattr_errno'] if inode else ['phase','fd','seek','ioctl']
        for name, fields, rows in [('checks.csv',['check','passed'],checks),
            ('observations.csv',fields,observations)]:
            with (Path('/output')/name).open('w',newline='')as stream:
                writer = csv.DictWriter(stream,fields,lineterminator='\n');writer.writeheader();writer.writerows(rows)
        Path('/output/jit-hits.json').write_text(json.dumps(calls)+'\n')


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else 'file')
