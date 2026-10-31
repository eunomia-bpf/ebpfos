"""Component BPF objects, global entry links and verified selection rules."""
import ctypes as C
import errno
import fcntl
from functools import cache
import os
import json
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
                        '-I'+str(kernel/'include/uapi'),
                        '-I'+str(kernel/'tools/lib'), ROOT/'runtime/link/component_version.c',
                        ROOT/'runtime/link/kernel_rule.c', ROOT/'runtime/link/cgroup_rule.c',
                        ROOT/'runtime/link/state_contract.c',
                        ROOT/'runtime/link/context_contract.c',
                        ROOT/'runtime/link/entry_bpf.c',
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
    target = getattr(lib, 'rt_component_version_add_target', None)
    if target is not None:
        target.argtypes = [pointer, C.c_char_p, C.c_char_p]
        target.restype = C.c_int
    sharing = getattr(lib, 'rt_component_version_reuse_side_fields', None)
    if sharing is not None:
        sharing.argtypes = [pointer, pointer]
        sharing.restype = C.c_int
    lib.rt_component_version_load.argtypes = [pointer, C.c_char_p, C.c_char_p]
    lib.rt_component_version_load.restype = C.c_int
    for name in ('pin', 'unpin'):
        function = getattr(lib, 'rt_component_version_'+name)
        function.argtypes = [pointer, C.c_char_p]
        function.restype = C.c_int
    lib.rt_component_version_add_table.argtypes = [pointer, C.c_char_p, u32, names, C.c_size_t]
    lib.rt_component_version_add_table.restype = C.c_int
    fields = getattr(lib, 'rt_component_version_add_table_fields', None)
    if fields is not None:
        fields.argtypes = [pointer, C.c_char_p, names, names, C.c_size_t]
        fields.restype = C.c_int
    storage = getattr(lib, 'rt_component_version_add_table_storage', None)
    if storage is not None:
        storage.argtypes = [pointer, C.c_char_p, C.c_char_p, C.c_char_p, C.c_uint64, names, names, C.c_size_t]
        storage.restype = C.c_int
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
    for name in ('member_kind', 'member_entry'):
        function = getattr(lib, 'rt_component_version_'+name, None)
        if function is not None:
            function.argtypes = [pointer, C.c_size_t]
            function.restype = C.c_int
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
        'rt_component_rule_update': [C.c_int, C.c_int, C.c_int],
        'rt_component_rule_info': [C.c_int, C.POINTER(C.c_uint64), u32, u32, u32],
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


def _admit_context(versions, contract):
    if contract is None:
        return
    if any(program['fd'] < 0 for version in versions for program in version.programs()):
        raise OSError(errno.EBADF, 'load programs before context admission')
    from runtime.link.context_contract import admit
    admit(versions[0].lib, contract)


class ComponentVersion:
    """Own the program fds of one component version, opened through a skeleton.

    The catalog supplies the entire member/entry set. Linux source compilation,
    differential/shared-type checks and final inline-unit preparation precede
    publication. The kernel checks BTF/ABI, context and program permissions at
    create/update; the BPF verifier runs when this object is loaded.
    """

    @classmethod
    def build(cls, component, ir, *, work, out, codegen_flags=()):
        """Package compiler-produced BPF IR; preserve bodies and argument tags."""
        work, out = Path(work).resolve(), Path(out).resolve()
        work.mkdir(parents=True, exist_ok=True)
        catalog = work/'component.json'
        catalog.write_text(json.dumps(component)+'\n')
        tool = work/'component-packager'
        subprocess.run(['python3', ROOT/'tools/compiler.py', 'component-link',
                        'build-native-component', tool], check=True)
        subprocess.run([tool, '--ir', catalog, Path(ir).resolve(), work/'component.bc'], check=True)
        from .pipeline import emit, codegen_flags as target_flags
        emit(work, work/'component.bc', out, codegen='llc-18',
             flags=[*target_flags('v3'), *codegen_flags])
        return out

    @classmethod
    def prepare_layout_update(cls, versions, *, work, tools=None, epoch=None, migration_tool=None):
        """Try field preparation before a supplied complete owned epoch.

        A version without a types map discovers changed named struct layouts
        from its old/new source BTF. Migration reports supply explicit renames;
        unmatched names refuse automatic mode. Source scope must be complete.
        epoch.meaning_changes requests conversion even with an unchanged layout.
        object_fields on a version supplies cached owner-slot descriptors for
        the cached record types in that scope, before the supplied owned epoch.
        Returns compiler IR for the ordinary versions and optional generated
        epoch callback objects. The caller compiles that IR in its selected tier
        and publishes the complete source-user plan through one ComponentEpoch.
        """
        from runtime.link.layout_update import prepare
        return prepare(versions,work=work,tools=tools,epoch=epoch,migration_tool=migration_tool)

    @classmethod
    def prepare_object_fields(cls, original_ir, new_ir, *, owner, data_field,
                              state, initializer, defaults, work, tool=None):
        """Lower cached opaque-slot accesses, without choosing a code version.

        The Native owner supplies first use/free, exclusion, complete users and
        a live original allocation. Ordinary methods access retained fields in
        that allocation and additions in the cached side payload. The compiler
        emits the constructor; this wrapper only invokes it and returns IR.
        For offset-only changes the slot keeps the original pointer, side_bytes
        is zero and initializer is None: no owner setup or first-use hook runs.
        No pointer trust, ownership proof or general dynamic policy is inferred.
        """
        work = Path(work).resolve()
        work.mkdir(parents=True, exist_ok=True)
        if tool is None:
            tool = work/'object-fields'
            subprocess.run(['python3', ROOT/'tools/compiler.py', 'migrate',
                            'build-object-fields', tool], check=True)
        output, report = work/'object-fields.bc', work/'object-fields.json'
        subprocess.run([Path(tool).resolve(), Path(original_ir).resolve(),
                        Path(new_ir).resolve(), output, report, owner, data_field,
                        state, initializer,
                        *(f'{name}={value}' for name, value in sorted(defaults.items()))],
                       check=True)
        return dict(json.loads(report.read_text()), ir=str(output))

    @classmethod
    def build_layout(cls, component, original_ir, new_ir, *, image, work, out, tools=None):
        """Try static/argument field CO-RE, then additions, before native binding.

        Unsupported representation changes stop preparation. The existing epoch
        API needs its complete ownership/population contract; this helper does
        not invent one from a pair of layouts.
        """
        work = Path(work).resolve()
        work.mkdir(parents=True, exist_ok=True)
        if tools is None:
            tools = work/'layout-tools'
            subprocess.run(['python3', ROOT/'tools/compiler.py', 'migrate',
                            'build-layout-fields', tools], check=True)
        tools = Path(tools).resolve()
        current = Path(new_ir).resolve()
        reference = Path(original_ir).resolve()
        for name in ('core-fields', 'side-fields'):
            output = work/(name+'.bc')
            subprocess.run([tools/name, reference, current, output,
                            work/(name+'.json')], check=True)
            current = output
        bound = work/'native-bound.bc'
        subprocess.run([tools/'typed-kernel-globals', current, Path(image).resolve(),
                        bound, '--require-bound'], check=True)
        return cls.build(component, bound, work=work/'package', out=out)

    @classmethod
    def build_migration(cls, component, callback_ir, conversion_ir, *, symbol, work, out, tool=None):
        """Inline a BTF-generated conversion into its BPF epoch callback.

        The callback supplies the population protocol and bounded temporary
        storage. This compiles the conversion body; it does not infer ownership
        or authorize a layout change from a pair of BTF descriptions alone.
        """
        work = Path(work).resolve()
        work.mkdir(parents=True, exist_ok=True)
        if tool is None:
            tool = work/'link-migration'
            subprocess.run(['python3', ROOT/'tools/compiler.py', 'migrate',
                            'build-link-migration', tool], check=True)
        linked = work/'migration.bc'
        subprocess.run([Path(tool).resolve(), Path(callback_ir).resolve(),
                        Path(conversion_ir).resolve(), symbol, linked,
                        work/'migration.json'], check=True)
        # Keep the population's bounded element index. LSR's byte-counter
        # equality loop loses that bound at non-power-of-two record strides.
        return cls.build(component, linked, work=work/'package', out=out,
                         codegen_flags=('-disable-lsr',))

    @classmethod
    def build_population_migration(cls, conversion_ir, layout, *, entry, max_objects,
                                   helpers, reverse=False, work, out, tool=None, _group=False):
        """Compile a live-count population callback with BTF-derived record sizes.

        Native adapters implement epoch_population.h for a source-owned live
        population. Enumeration, object lifetime and complete users remain
        caller obligations; the callback checks its temporary-storage bound.
        """
        work = Path(work).resolve()
        work.mkdir(parents=True, exist_ok=True)
        if isinstance(layout, (str, os.PathLike)):
            layout = json.loads(Path(layout).read_text())
        source, target = (layout['new_size'], layout['old_size']) if reverse else (layout['old_size'], layout['new_size'])
        if any(not isinstance(n, int) or isinstance(n, bool) or n <= 0 for n in (max_objects, source, target)):
            raise ValueError('positive population capacity and record sizes required')
        symbol = 'gm_migrate_reverse_generated' if reverse else 'gm_migrate_generated'
        definitions = dict(RT_EPOCH_ENTRY=entry, RT_EPOCH_CONVERT=symbol,
                           RT_EPOCH_CAPACITY=max_objects, RT_EPOCH_SOURCE_BYTES=source,
                           RT_EPOCH_TARGET_BYTES=target, RT_EPOCH_REVERSE=int(reverse),
                           RT_EPOCH_PREPARE=helpers['prepare'], RT_EPOCH_COMMIT=helpers['commit'],
                           RT_EPOCH_RESTORE=helpers['restore'])
        if _group:
            definitions['RT_EPOCH_GROUP'] = 1
        if helpers.get('collect'):
            definitions['RT_EPOCH_COLLECT'] = helpers['collect']
        callback = work/'population.bc'
        subprocess.run(['clang-18', '-target', 'bpf', '-O2', '-g', '-emit-llvm',
                        *('-D'+name+'='+str(value) for name, value in definitions.items()),
                        '-c', ROOT/'runtime/link/epoch_population.bpf.c', '-o', callback], check=True)
        if _group:
            if tool is None:
                raise ValueError('group member requires the migration linker')
            subprocess.run([Path(tool).resolve(), callback, Path(conversion_ir).resolve(),
                            symbol, Path(out).resolve(), work/'migration.json'], check=True)
            return Path(out).resolve()
        return cls.build_migration(dict(members=[entry], entry_points=[entry]), callback,
                                   conversion_ir, symbol=symbol, tool=tool,
                                   work=work/'conversion', out=out)

    @classmethod
    def build_population_epoch(cls, populations, *, entry, reverse=False, work, out, tool=None):
        """Prepare all supplied populations before committing any of them.

        Source adapters must be disjoint, collectively cover the changed types,
        and restore every partially committed value. This composes their stopped
        transaction; it does not discover owners or authorize incomplete users.
        """
        if not populations:
            raise ValueError('at least one population required')
        collecting=[bool(p['helpers'].get('collect'))for p in populations]
        if any(collecting)and not all(collecting):
            raise ValueError('every population must collect before grouped capture')
        work = Path(work).resolve()
        work.mkdir(parents=True, exist_ok=True)
        if tool is None:
            tool = work/'link-migration'
            subprocess.run(['python3', ROOT/'tools/compiler.py', 'migrate',
                            'build-link-migration', tool], check=True)
        members = []
        for index, population in enumerate(populations):
            name = entry+'_population_'+str(index)
            path = cls.build_population_migration(population['conversion_ir'], population['layout'],
                entry=name, max_objects=population['max_objects'], helpers=population['helpers'],
                reverse=reverse, work=work/str(index), out=work/(str(index)+'.bc'),
                tool=tool, _group=True)
            members.append(dict(entry=name, ir=str(path)))
        plan = work/'group.json'
        plan.write_text(json.dumps(dict(entry=entry, populations=members, collect=all(collecting)))+'\n')
        linked = work/'epoch.bc'
        subprocess.run([Path(tool).resolve(), '--group', plan, linked, work/'epoch.json'], check=True)
        return cls.build(dict(members=[entry]+[m['entry'] for m in members], entry_points=[entry]),
                         linked, work=work/'package', out=out, codegen_flags=('-disable-lsr',))

    @classmethod
    def build_owned_epoch(cls, plan, populations, *, forward, reverse, work, out, tool=None):
        """Build epoch callbacks for a prepared original-source ownership plan.

        Every changed type needs a supplied disjoint, complete live population.
        Ownership and the running BTF layout are checked here; enumeration,
        lifetime, conversion meaning and version compatibility remain caller
        contracts. This explicit epoch API does not replace earlier CO-RE or
        side-field preparation.
        """
        if isinstance(plan,(str,os.PathLike)):
            plan=json.loads(Path(plan).read_text())
        owned=plan.get('owned_types',[])
        if plan.get('status')!='prepared' or not owned:
            raise ValueError('prepared owned-type publication required')
        types={record['name']:record for record in owned}
        if len(types)!=len(owned) or set(types)!=set(plan['types']):
            raise ValueError('one original-source ownership record per changed type required')
        prepared=[];covered=set()
        for population in populations:
            name=population['type'];record=types.get(name)
            if record is None:
                raise ValueError('population has no selected type owner: '+name)
            layout=population['layout']
            if isinstance(layout,(str,os.PathLike)):
                layout=json.loads(Path(layout).read_text())
            if layout['from']!=record['version'] or layout['old_size']!=record['bytes']:
                raise ValueError('population migration differs from running owned type: '+name)
            prepared.append(dict(population,layout=layout));covered.add(name)
        if covered!=set(types):
            raise ValueError('live populations required for every changed type')
        work=Path(work).resolve();out=Path(out).resolve();out.mkdir(parents=True,exist_ok=True)
        if tool is None:
            work.mkdir(parents=True,exist_ok=True);tool=work/'link-migration'
            subprocess.run(['python3',ROOT/'tools/compiler.py','migrate',
                            'build-link-migration',tool],check=True)
        result={}
        for name,entry,undo in [('forward',forward,False),('reverse',reverse,True)]:
            selected=[dict(population,conversion_ir=population[
                'reverse_ir' if undo else 'conversion_ir'])for population in prepared]
            result[name]=cls.build_population_epoch(selected,entry=entry,reverse=undo,
                work=work/name,out=out/(name+'.o'),tool=tool)
        return result

    def __init__(self, component, path, *, library=None, pinned=False):
        self.component = component
        self.lib = _library(library)
        self.handle = C.c_void_p()
        entries = sorted(set(component['entry_points']))
        members = sorted(set(component['members']) | set(entries))
        if members != entries and not hasattr(self.lib, 'rt_component_version_member_kind'):
            raise OSError(errno.EOPNOTSUPP, 'component library lacks entry-only object support')
        names = (C.c_char_p * len(members))(*[m.encode() for m in members])
        roots = (C.c_char_p * len(entries))(*[m.encode() for m in entries])
        function = self.lib.rt_component_version_reopen if pinned else self.lib.rt_component_version_open
        _check(function(_text(path), names, len(members), roots, len(entries), C.byref(self.handle)))
        try:
            for binding in component.get('entry_bindings', []):
                target = getattr(self.lib, 'rt_component_version_add_target', None)
                if target is None:
                    raise OSError(errno.EOPNOTSUPP, 'component library lacks native target bindings')
                _check(target(self.handle, _text(binding['function']), _text(binding['target'])))
            if 'entry_bindings' in component:
                bound_entries = {b['function'] for b in component['entry_bindings']}
                for member in entries:
                    if member not in bound_entries:
                        _check(self.lib.rt_component_version_add_target(self.handle, _text(member), None))
            for table in sorted(component.get('operations_tables', []), key=lambda t: t['symbol']):
                if table.get('path'):
                    raise OSError(errno.EOPNOTSUPP, 'nested operations tables require native BTF support')
                bindings = [b for b in component['bindings'] if b.get('marker', b['table']) == table.get('marker', table['symbol'])]
                bound = (C.c_char_p * len(bindings))(*[b['function'].encode() for b in bindings])
                if 'native_section' in table:
                    slots = (C.c_char_p * len(bindings))(*[str(b['slot']).encode() for b in bindings])
                    _check(self.lib.rt_component_version_add_table_storage(self.handle,
                        _text(table.get('marker', table['symbol'])), _text(table['symbol']),
                        _text(table['native_section']), table['native_offset'], slots, bound, len(bindings)))
                    continue
                if any(not str(b['slot']).isdigit() for b in bindings):
                    function = getattr(self.lib, 'rt_component_version_add_table_fields', None)
                    if function is None:
                        raise OSError(errno.EOPNOTSUPP, 'component library lacks BTF field-name binding')
                    slots = (C.c_char_p * len(bindings))(*[str(b['slot']).encode() for b in bindings])
                else:
                    function = self.lib.rt_component_version_add_table
                    slots = (C.c_uint32 * len(bindings))(*[int(b['slot']) for b in bindings])
                _check(function(self.handle, _text(table['symbol']), slots, bound, len(bindings)))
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

    def load(self, *, logs=None, module=None, previous=None):
        if previous is not None:
            sharing = getattr(self.lib, 'rt_component_version_reuse_side_fields', None)
            if sharing is None:
                raise OSError(errno.EOPNOTSUPP, 'component library lacks side-field sharing')
            _check(sharing(self._open(), previous._open()))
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
            name = self.lib.rt_component_version_member(self.handle, index).decode()
            if name not in self.component['entry_points']:
                continue
            fd = self.lib.rt_component_version_program(self.handle, index)
            row = dict(member=name, fd=fd)
            if fd >= 0:
                identity, kind = C.c_uint32(), C.c_uint32()
                _check(self.lib.rt_component_program_info(fd, C.byref(identity), C.byref(kind)))
                row.update(id=identity.value, type=kind.value)
                row['type_name'] = self.lib.rt_component_program_type(kind.value).decode()
                row['staged'] = row['type_name'] == 'native'
            result.append(row)
        return result

    def members(self):
        """Report actual BTF linkage; native members remain unverified."""
        function = getattr(self.lib, 'rt_component_version_member_kind', None)
        legacy = {p['member']: p for p in self.programs()} if function is None else {}
        result = []
        for index in range(self.lib.rt_component_version_count(self._open())):
            name = self.lib.rt_component_version_member(self.handle, index).decode()
            kind = function(self.handle, index) if function else 0
            if legacy.get(name, {}).get('staged'):
                kind = 3
            result.append(dict(member=name, entry=name in self.component['entry_points'],
                               kind={1:'global', 2:'static', 3:'native'}.get(kind, 'unknown')))
        return result

    def verification(self):
        members = self.members()
        return dict(members=len(members), entry_programs=len(self.programs()),
                    global_members=sum(m['kind']=='global' for m in members),
                    static_members=sum(m['kind']=='static' for m in members),
                    native_members=sum(m['kind']=='native' for m in members),
                    unknown_members=sum(m['kind']=='unknown' for m in members),
                    cross_program_verifier_cache=False)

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

    def link(self, *, module=None, epoch=False, context_contract=None):
        _admit_context([self], context_contract)
        function = (_epoch_function(self.lib, 'rt_component_version_link_epoch')
                    if epoch else self.lib.rt_component_version_link)
        return ComponentLink(_check(function(self._open(), _text(module))), self.lib)

    def bind(self, *, scope='global', module=None, cgroup=None, epoch=False, state_families=(), context_contract=None):
        _admit_context([self], context_contract)
        if state_families:
            if any(program['fd'] < 0 for program in self.programs()):
                raise OSError(errno.EBADF, 'load programs before shared-state admission')
            from runtime.link.state_contract import admit
            admit(self.lib, state_families)
        if epoch and scope != 'global':
            raise OSError(errno.EOPNOTSUPP, 'layout epochs require global binding')
        if scope == 'object':
            if module is not None:
                raise ValueError('object binding resolves modules when the version is loaded')
            link_type = ComponentRuleLink if cgroup is not None else ComponentLink
            return link_type(_check(self.lib.rt_component_version_bind_objects(self._open(), _text(cgroup))), self.lib)
        if scope == 'cgroup':
            if cgroup is None or module is not None:
                raise ValueError('cgroup binding requires a cgroup path and vmlinux targets')
            return ComponentRuleLink(_check(self.lib.rt_component_version_bind_cgroup(self._open(), _text(cgroup))), self.lib)
        if scope != 'global':
            raise OSError(errno.EOPNOTSUPP, 'unsupported component binding scope: '+scope)
        if cgroup is not None:
            raise ValueError('a cgroup path requires cgroup scope')
        return self.link(module=module, epoch=epoch)

    @property
    def libbpf_version(self):
        return self.lib.rt_component_libbpf_version().decode()


class ComponentEpoch:
    """One source-user publication spanning distinct component BPF objects."""
    def __init__(self, plan, versions):
        if plan['status'] != 'prepared' or set(versions) != set(plan['components']):
            raise ValueError('every layout-user component must be supplied')
        self.plan, self.versions = plan, dict(versions)
        self.lib = next(iter(versions.values())).lib
        targets = []
        for name, version in versions.items():
            if version.component['id'] != name or version.lib._handle != self.lib._handle:
                raise ValueError('component identity or library differs')
            bindings = version.component.get('entry_bindings')
            targets.extend(b['target'] for b in bindings) if bindings is not None else targets.extend(version.component['entry_points'])
        if len(targets) != len(set(targets)) or set(targets) != set(plan['targets']):
            raise ValueError('component entries do not cover the layout users')

    def _handles(self):
        return (C.c_void_p * len(self.versions))(*[version._open().value for version in self.versions.values()])

    def link(self, *, module, context_contract=None):
        _admit_context(list(self.versions.values()), context_contract)
        function = _epoch_function(self.lib, 'rt_component_versions_link_epoch')
        function.argtypes = [C.POINTER(C.c_void_p), C.c_size_t, C.c_char_p]
        function.restype = C.c_int
        return ComponentLink(_check(function(self._handles(), len(self.versions), _text(module))), self.lib)

    def update(self, link, *, expected=None, migration, reverse, context_contract=None):
        _admit_context(list(self.versions.values()), context_contract)
        if expected and expected.plan['targets'] != self.plan['targets']:
            raise ValueError('expected epoch has different layout users')
        function = _epoch_function(self.lib, 'rt_component_versions_update_epoch')
        function.argtypes = [C.POINTER(C.c_void_p), C.c_size_t, C.c_int,
                             C.POINTER(C.c_void_p), C.c_size_t, C.c_int, C.c_int]
        function.restype = C.c_int
        _check(function(self._handles(), len(self.versions), link.fd,
                        expected._handles() if expected else None,
                        len(expected.versions) if expected else 0, migration, reverse))
        return link


class ComponentLink:
    def __init__(self, fd, library):
        self.fd, self.lib = fd, library

    @classmethod
    def open(cls, pin, *, library=None):
        lib = _library(library)
        fd = _check(lib.rt_component_link_open(_text(pin)))
        query = getattr(lib, 'rt_component_rule_info', None)
        if query is not None:
            epoch, versions, detached, program = C.c_uint64(), C.c_uint32(), C.c_uint32(), C.c_uint32()
            if query(fd, C.byref(epoch), C.byref(versions), C.byref(detached), C.byref(program)) == 0:
                return ComponentRuleLink(fd, lib)
        return cls(fd, lib)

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

    def update(self, version, *, expected=None, migration=None, reverse=None, state_families=(), context_contract=None):
        _admit_context([version], context_contract)
        if state_families:
            if any(program['fd'] < 0 for program in version.programs()):
                raise OSError(errno.EBADF, 'load programs before shared-state admission')
            from runtime.link.state_contract import admit
            admit(self.lib, state_families)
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


class ComponentRuleLink(ComponentLink):
    """A verified selection rule; update takes a policy program descriptor."""

    def update(self, program, *, expected=None):
        _check(self.lib.rt_component_rule_update(self.fd, program, expected if expected is not None else -1))
        return self

    def info(self):
        epoch, versions, detached, program = C.c_uint64(), C.c_uint32(), C.c_uint32(), C.c_uint32()
        _check(self.lib.rt_component_rule_info(self.fd, C.byref(epoch), C.byref(versions),
                                             C.byref(detached), C.byref(program)))
        return dict(type='kernel_rule', epoch=epoch.value, versions=versions.value,
                    detached=bool(detached.value), program_id=program.value)
