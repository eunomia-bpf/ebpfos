"""Guest-only policy cycling, using the frozen library's existing kernel-rule API.

A/B are loaded once by image-link in two disjoint staging cgroups. This
controller reopens their existing IDs and cycles one two-version scoped rule.
No C compilation, program rewriting or product loader changes occur here.
"""
import argparse
import ctypes as C
import csv
import gzip
import json
import os
import signal
import shutil
import subprocess
import sys
from pathlib import Path
import time


class Function(C.Structure):
    _fields_=[('btf_obj_fd',C.c_uint32),('btf_id',C.c_uint32),('prog_fd',C.c_uint32)]


class Version(C.Structure):
    _fields_=[('operations_count',C.c_uint32),('reserved',C.c_uint32),('operations_fds',C.c_uint64),
        ('function_count',C.c_uint32),('function_flags',C.c_uint32),
        ('function_btf_ids',C.c_uint64),('function_prog_fds',C.c_uint64)]


def loaded(path):
    result={}
    for line in path.read_text().splitlines():
        fields=line.split('\t')
        if fields[0]=='loaded' and len(fields)>=5:result[fields[1]]=dict(tier=fields[2],id=int(fields[3]))
    return result


def checked(value,what):
    if value<0:raise OSError(C.get_errno(),what)
    return value


def stored_address_programs(sites_path, image_path):
    """Objects that carry a stored-address site, joined to their plan rows.

    The site inventory names the containing object of each store, and the
    plan names the one program each object loads. Selecting by object keeps
    the join out of short program names, which 31 definitions in the ext4
    plan share. An object that the plan loads more than once is refused:
    then the object alone no longer identifies one program.
    """
    with sites_path.open(newline='') as stream:
        sites = list(csv.DictReader(stream))
    rows = [line.split('\t') for line in image_path.read_text().splitlines() if line]
    by_object = {}
    for row in rows:
        by_object.setdefault(Path(row[0]).name, []).append(row[1])
    objects = sorted({Path(name).name for site in sites
                      for name in site.get('objects', '').split(';') if name.strip()})
    ambiguous = [name for name in objects if len(by_object.get(name, [])) != 1]
    if ambiguous:
        raise ValueError('plan loads these site objects other than once: '+', '.join(ambiguous[:5]))
    return dict(objects=objects, programs=sorted({by_object[name][0] for name in objects}),
                sites=len(sites))


def holder_selection(args):
    """The stored-address program set, or None for the whole loaded version."""
    if not (getattr(args, 'stored_site_inventory', None) and
            getattr(args, 'stored_image_plan', None)):
        return None
    return stored_address_programs(args.stored_site_inventory, args.stored_image_plan)


def retained_version_plan(programs, loader_pid, version, stored=None):
    """Keep the loaded programs whose code a stored address can reach.

    ID, rather than root spelling, distinguishes code graphs. Report the kernel's
    charged/JIT fields separately; their sum is not total resident memory.
    """
    selected = {p['id']: p for p in programs
                if any(owner['pid'] == loader_pid for owner in p.get('pids', []))}
    if stored is not None:
        wanted = set(stored['programs'])
        absent = sorted(wanted - {p.get('name') for p in selected.values()})
        if absent:
            raise ValueError('stored-address programs absent from this load: '+', '.join(absent[:5]))
        kept = {k: p for k, p in selected.items() if p.get('name') in wanted}
    else:
        kept = selected
    return dict(version=version,
        policy=('stored-address set only; every other loaded program released'
                if stored is not None else 'whole loaded version; stored-address census incomplete'),
        programs=[dict(program_id=identity, program=p.get('name'),
            bytes_jited=p.get('bytes_jited'), bytes_memlock=p.get('bytes_memlock'),
            map_ids=p.get('map_ids', [])) for identity, p in sorted(kept.items())],
        bytes_jited=sum(p.get('bytes_jited', 0) for p in kept.values()),
        bytes_memlock=sum(p.get('bytes_memlock', 0) for p in kept.values()),
        memory_complete=all('bytes_jited' in p and 'bytes_memlock' in p for p in kept.values()),
        released_programs=len(selected) - len(kept),
        stored_address_selection=(dict(sites=stored['sites'], objects=len(stored['objects']),
            programs=len(stored['programs'])) if stored is not None else None),
        memory_boundary='reported per-program fields; shared maps/BTF, allocator overhead and holder RSS are separate')


def bind_retained_sites(plan, sites, transaction):
    """Join actual transaction object/ID pairs, never truncated program names."""
    wanted = {row['program_id'] for row in plan['programs']}
    bindings = {(Path(load['object']).name, load['program_id'])
                for function in transaction.get('functions', []) for copy in function.get('copies', [])
                if (load := copy.get('load')) and load.get('program_id') in wanted}
    site_rows = []
    for index, site in enumerate(sites, 1):
        objects = {Path(name).name for name in site.get('objects', '').split(';')}
        selected = [(name, identity) for name, identity in sorted(bindings) if name in objects]
        site_rows.append(dict(id='stored-address-'+str(index), version=plan['version'],
            callback=site['callback'], storing_function=site['storing_function'],
            object_field=site['object_field'], providers=['bpf_prog:'+str(identity) for _,identity in selected],
            unmapped_objects=sorted(objects-{name for name,_ in selected})))
    plan.update(program_bindings=[dict(object=name,provider='bpf_prog:'+str(identity),program_id=identity)
                                 for name,identity in sorted(bindings)],
                stored_address_sites=site_rows, stored_address_sites_complete=False)
    return plan


def hold_program_fds(handoff, path):
    """Keep the acquired descriptors without the staging controller's heap."""
    record=json.loads(handoff.read_text())
    plan=record['plan'];version=plan['version'];refs=[]
    for identity,fd in record['opened']:
        info=Path('/proc/self/fdinfo/'+str(fd)).read_text()
        observed=next((int(line.split(':',1)[1])for line in info.splitlines()
                       if line.startswith('prog_id:')),None)
        if observed!=identity:
            raise ValueError('held fdinfo differs from acquired program ID')
        refs.append(dict(provider='bpf_prog:'+str(identity),version=version,
            kind='program_fd',program_id=identity,fdinfo_program_id=observed,
            holder_pid=os.getpid(),fd=fd,fd_open=True,holder_alive=True,
            acquired_before_retirement=True))
    plan.update(holder_pid=os.getpid(),held_program_refs=refs,
        acquired_ns=time.monotonic_ns(),release='guest shutdown; no object teardown claimed')
    plan['holder_rss_bytes']=int(Path('/proc/self/statm').read_text().split()[1])*os.sysconf('SC_PAGE_SIZE')
    pending=path.with_name(path.name+'.pending-'+str(os.getpid()))
    pending.write_text(json.dumps(plan,indent=2)+'\n');pending.rename(path)
    while True:signal.pause()


def retain_version(lib, inventory, loader_pid, version, path, stored=None):
    """Exec the experiment's FD holder before any bootstrap detach.

    The child keeps program FDs only, never an attached link/policy. Long-lived
    slots have no observed teardown here, so this holder lives until guest
    shutdown. No time-based or controller-exit release is implemented.
    """
    plan = retained_version_plan(inventory, loader_pid, version, stored)
    opened = {}
    try:
        if path.exists():
            raise ValueError('retention output already exists; use this run\'s new output path')
        if not plan['programs']:
            raise ValueError('no version programs observed for loader PID')
        for row in plan['programs']:
            identity = row['program_id']
            opened[identity] = checked(lib.bpf_prog_get_fd_by_id(identity), 'retained version program')
        handoff=path.with_name(path.name+'.acquired.json')
        handoff.write_text(json.dumps(dict(plan=plan,opened=list(opened.items())))+'\n')
        child = os.fork()
        if child == 0:
            try:
                os.setsid()
                keep = set(opened.values()) | {0, 1, 2}
                for name in os.listdir('/proc/self/fd'):
                    fd = int(name)
                    if fd not in keep:
                        try: os.close(fd)
                        except OSError: pass
                for fd in opened.values():os.set_inheritable(fd,True)
                os.execv(sys.executable,[sys.executable,str(Path(__file__).resolve()),
                    '--hold-program-fds',str(handoff),'--retention-result',str(path)])
            except BaseException:
                os._exit(1)
        # The ready file is written only after the child checks every inherited FD.
        while not path.exists():
            ended, status = os.waitpid(child, os.WNOHANG)
            if ended:
                raise RuntimeError('version holder exited before acquiring its references: '+str(status))
            time.sleep(.01)
        report = json.loads(path.read_text())
        if report.get('holder_pid') != child:
            raise ValueError('retention output belongs to a different holder')
        return opened, report
    except BaseException:
        for fd in opened.values(): os.close(fd)
        raise


def retained_command(args):
    """Acquire the existing holder before execing an image-link child workload."""
    lib=C.CDLL(str(args.library),use_errno=True)
    lib.bpf_prog_get_fd_by_id.argtypes=[C.c_uint32]
    lib.bpf_prog_get_fd_by_id.restype=C.c_int
    inventory=json.loads(subprocess.check_output([str(args.bpftool),'-j','prog','show']))
    opened,_=retain_version(lib,inventory,os.getppid(),args.retained_version,args.retention_result,
                            holder_selection(args))
    for fd in opened.values():os.close(fd)
    os.execvp(args.retained_command[0],args.retained_command)


def switch_marker(args,marker,event,index,variant):
    if getattr(args,'switch_markers',False):
        marker.write(f'CS2_SWITCH {event} {index} {variant} {time.monotonic_ns()} {time.time_ns()}\n')


def segment_windows(args,result,marker,*,lib=None,link=-1,policies=(),functions=(),maps=(),retained=None):
    """Share the exact workload windows between policy updates and image controls."""
    retained=retained or {}
    def emit(event,index,variant):
        marker.write(f'CS2_SEGMENT {event} {index} {variant} {time.monotonic_ns()} {time.time_ns()}\n')
    def memory(event,index,variant):
        if not getattr(args,'record_update_memory',False):return
        values={}
        for line in Path('/proc/meminfo').read_text().splitlines():
            key,value=line.split(':',1);fields=value.split()
            if len(fields)==2 and fields[1]=='kB':values[key]=int(fields[0])
        row=dict(event=event,index=index,variant=variant,monotonic_ns=time.monotonic_ns(),
            meminfo_kib=values,held_programs=len(retained),entry_members=len(functions))
        with args.result.with_name('update-memory.jsonl').open('a')as stream:
            stream.write(json.dumps(row)+'\n')
        marker.write(f"CS2_UPDATE_MEMORY {event} {index} {variant} {row['monotonic_ns']} MemAvailable_kib {values.get('MemAvailable')}\n")
    if args.ready_file:args.ready_file.write_text('ready\n')
    if args.go_file:
        while not args.go_file.exists():time.sleep(.01)
    transitions=[];selections=[];current=0
    callback_child=None
    for index in range(args.switches+1):
        sequence=getattr(args,'global_then_cgroup',False)
        selected=(0,1,2,0)[index] if sequence and lib is not None else index%2 if lib is not None else 0
        variant=('image','global','scoped','image')[index]if sequence else'upstream'if selected else'image'
        memory(('before-update'if lib is not None else'before-control-boundary')if index else'initial',index,variant)
        if index:
            if lib is not None:
                switch_marker(args,marker,'update_begin',index,variant)
                begin=time.monotonic_ns();rc=lib.rt_kernel_rule_update(link,policies[selected],policies[current])
                transitions.append(dict(index=index,selection=selected,begin_ns=begin,end_ns=time.monotonic_ns(),returncode=rc,errno=C.get_errno()if rc<0 else 0))
                switch_marker(args,marker,'update_end',index,variant)
            args.result.write_text(json.dumps(dict(functions=len(functions),operations=len(maps),transitions=transitions),indent=2)+'\n')
            if lib is not None:checked(rc,'global policy update');current=selected
            memory('after-update'if lib is not None else'after-control-boundary',index,variant)
        if lib is not None:
            epoch=C.c_uint64();count=C.c_uint32();detached=C.c_uint32();policy=C.c_uint32()
            rc=lib.rt_component_rule_info(link,C.byref(epoch),C.byref(count),C.byref(detached),C.byref(policy))
            selections.append(dict(segment=index,variant=variant,returncode=rc,epoch=epoch.value,versions=count.value,detached=detached.value,policy_program_id=policy.value))
        else:selections.append(dict(segment=index,variant=variant,image_only_control=True))
        if args.callback_witness and (selected or(lib is None and index==1)) and callback_child is None:
            # Keep the same files and post-controller write workload in the
            # image control; its constructor is the unchanged image's.
            callback_child=subprocess.Popen([sys.executable,str(Path(__file__).resolve()),
                '--callback-workload','--callback-root',str(args.callback_root),
                '--callback-output',str(args.callback_output)],close_fds=True)
            ready=args.callback_output/'ready.json'
            while not ready.exists():
                if callback_child.poll() is not None:
                    raise RuntimeError('callback workload exited before keeping its inodes')
                time.sleep(.01)
            result['callback_workload']=json.loads(ready.read_text())
        emit('begin',index,variant)
        time.sleep(args.segment_seconds)
        emit('end',index,variant)
        memory('segment-end',index,variant)
    result.update(functions=len(functions),operations=len(maps),transitions=transitions,selections=selections,
                component_loads=int(lib is not None),policy_loads=len(policies) if lib is not None else 0,
                image_only_control=lib is None,segments=args.switches+1)
    return result


def image_segments(args):
    """Run the same windows without loading or publishing an ext4 graph."""
    result={}
    with args.marker.open('w',buffering=1)as marker:
        try:return segment_windows(args,result,marker)
        finally:args.result.write_text(json.dumps(result,indent=2)+'\n')


def receipt_loads(receipt):
    """Read both full-copy and shared-entry transaction evidence."""
    if 'entry_loads'in receipt:return receipt['entry_loads']
    return [copy['load']for function in receipt.get('functions',[])
            for copy in function.get('copies',[])if copy.get('load')]


def stream_receipt_summary(path):
    """Decode the full receipt in a short-lived process, retaining it raw."""
    full=json.loads(path.read_text())
    summary={key:full.get(key)for key in ('returncode','publication_error','restoration_error',
        'loaded_programs','linked_entries','restored_entries','refused','operations_tables')}
    summary['operations_tables']=full.get('operations_tables',[])
    keys=('object','program','program_id','load_error','execution_tier')
    loads={}
    for load in receipt_loads(full):
        row={key:load.get(key)for key in keys}
        for key in ('load_rejection','native_rejection','rejection'):
            if load.get(key):row[key]=load[key].split('\n',1)[0]
        loads[tuple(load.get(key)for key in keys)]=row
    summary['functions']=[dict(copies=[dict(load=load)for load in loads.values()])]
    return summary


def read_stream_receipt(path):
    return json.loads(subprocess.check_output([sys.executable,str(Path(__file__).resolve()),
        '--stream-receipt-summary',str(path)]))


def loaded_members(receipt,plan,types,lib):
    """Recover the existing producer's text targets from a scoped receipt."""
    loads={copy['load']['program']:copy['load'] for function in receipt.get('functions',[])
           for copy in function.get('copies',[]) if copy.get('load')}
    for line in plan.read_text().splitlines():
        if not line:continue
        entry=line.split('\t');load=loads.get(entry[1],{})
        yield dict(target=entry[2],program=entry[1],program_id=load.get('program_id'),
                   target_btf_id=lib.btf__find_by_name_kind(types,entry[2].encode(),12),
                   table_only=len(entry)>6 and entry[6]=='table',
                   load_error=load.get('load_error'),execution_tier=load.get('execution_tier'))


def retain_stream_evidence(paths):
    """Keep each closed evidence file losslessly compressed on guest RAMFS."""
    retained=[]
    for path in paths:
        if not path.is_file():continue
        status=path.stat();pending=path.with_name(path.name+'.compressing')
        with path.open('rb')as source,pending.open('wb')as raw:
            with gzip.GzipFile(filename='',mode='wb',fileobj=raw,compresslevel=1,mtime=0)as target:
                shutil.copyfileobj(source,target,1024*1024)
        os.replace(pending,path);target=path.with_name(path.name+'.gz');path.rename(target)
        os.utime(target,ns=(status.st_atime_ns,status.st_mtime_ns))
        retained.append(dict(path=str(target),original_bytes=status.st_size,retained_bytes=target.stat().st_size))
    return retained


def stream_progress(result,step=None):
    """Retain observed outcomes before a later guest fault can lose export."""
    fields=('transitions','selections','operations','functions','segments','component_loads',
            'policy_loads','rollback_returncode','detach_returncode','detach_errno','scope')
    record=dict(controller={key:result[key]for key in fields if key in result})
    if step is not None:
        fields=('index','stage','commit','applied','staged','functions','operations','errors',
                'loader_returncode','receipt','load_failures','staging_ns','cumulative_bound_functions',
                'cumulative_operations','bound_entries','selection_returncode','selection_errno','operations_applied')
        record['step']={key:step[key]for key in fields if key in step}
    return record


def native_btf(lib):
    """Use the same Native BTF ownership and ctypes declarations everywhere."""
    lib.btf__load_vmlinux_btf.restype=C.c_void_p
    lib.libbpf_get_error.argtypes=[C.c_void_p];lib.libbpf_get_error.restype=C.c_long
    lib.btf__find_by_name_kind.argtypes=[C.c_void_p,C.c_char_p,C.c_uint32]
    lib.btf__free.argtypes=[C.c_void_p]
    types=lib.btf__load_vmlinux_btf()
    checked(lib.libbpf_get_error(types),'native BTF')
    return types


def native_btf_exit_probe(args):
    """Isolate Native BTF lookup/free and interpreter exit; no BPF publication."""
    import faulthandler
    faulthandler.enable()
    lib=C.CDLL(str(args.library),use_errno=True)
    types=native_btf(lib)
    names=[line.split('\t')[2]for line in args.a_plan.read_text().splitlines()if line]
    targets={}
    try:
        for _ in range(args.cycles):
            for name in names:targets[name]=lib.btf__find_by_name_kind(types,name.encode(),12)
    finally:lib.btf__free(types)
    print(json.dumps(dict(native_btf_freed=True,cycles=args.cycles,targets=targets,
        scope='Native BTF lifecycle and Python exit only;no program load,policy,application or timing claim')),flush=True)


def stream_segments(args):
    """Select retained cumulative versions with the existing rule API.

    Staging loaders target empty cgroups. Their children only hold a ready
    file; applications never enter those groups. Program references survive
    through the existing experiment holder, including final withdrawal.
    """
    import faulthandler
    faulthandler.enable()
    manifest=json.loads(args.update_stream.read_text())
    lib=C.CDLL(str(args.library),use_errno=True)
    lib.bpf_link_get_fd_by_id.argtypes=[C.c_uint32]
    lib.bpf_map_get_fd_by_id.argtypes=[C.c_uint32]
    lib.rt_kernel_rule_query_program.argtypes=[C.c_char_p,C.c_uint64,C.c_uint32,C.c_void_p,C.c_uint32]
    lib.rt_kernel_rule_link.argtypes=[C.c_int,C.POINTER(Version),C.c_uint32,C.c_int]
    lib.rt_kernel_rule_update.argtypes=[C.c_int,C.c_int,C.c_int]
    lib.rt_component_link_detach.argtypes=[C.c_int]
    types=native_btf(lib)
    result=dict(steps=[],transitions=[],selections=[],staging=[],operations=0,
                scope='cumulative loaded entry and operations versions; table-only bodies are not text bindings; '
                      'program holders survive to guest shutdown, no physical reclamation claim')
    opened=[];versions=[];arrays=[];policies=[];current={};current_operations={};link=-1
    marker=args.marker.open('w',buffering=1)
    def save(step=None):
        args.result.write_text(json.dumps(result,indent=2)+'\n')
        marker.write('CS2_STREAM_STATE '+json.dumps(stream_progress(result,step),separators=(',',':'))+'\n')
    def window(index,variant):
        for phase in ('begin','end'):
            marker.write(f'CS2_SEGMENT {phase} {index} {variant} {time.monotonic_ns()} {time.time_ns()}\n')
            if phase=='begin':time.sleep(args.segment_seconds)
    try:
        # A single rule holds every cumulative snapshot; only policy changes
        # occur between live windows, without restoring the image in between.
        for index,row in enumerate(manifest['records']):
            step=dict(row,index=index+1,applied=False,staged=False,functions=[],operations=[],errors=[])
            result['steps'].append(step)
            if row.get('package'):
                folder=args.result.parent/('stream-'+str(index));folder.mkdir(exist_ok=True)
                group=Path('/sys/fs/cgroup/update-stream-'+str(index));group.mkdir(exist_ok=True)
                ready=folder/'ready';release=folder/'release';receipt=folder/'publication.json'
                shell=f'/bin/busybox touch {ready}; while [ ! -e {release} ]; do /bin/busybox sleep .05; done'
                command=['/image-link','--result',str(receipt),'--compact-receipt','--jit-metadata','--cgroup',str(group),
                    '/stream/'+str(index)+'/image.tsv','--','/bin/busybox','sh','-c',shell]
                begin=time.monotonic_ns()
                with (folder/'loader.log').open('wb')as log:
                    loader=subprocess.Popen(command,stdout=log,stderr=subprocess.STDOUT)
                    try:
                        while not ready.exists()and loader.poll()is None:time.sleep(.02)
                        if ready.exists():
                            inventory=json.loads(subprocess.check_output([str(args.bpftool),'-j','prog','show']))
                            retained,held=retain_version(lib,inventory,loader.pid,row['commit'],folder/'retained.json')
                            opened.extend(retained.values());step['retained_version']=held
                            staged_receipt=read_stream_receipt(receipt)
                            for table in staged_receipt.get('operations_tables',[]):
                                if not table['populated']:continue
                                fd=checked(lib.bpf_map_get_fd_by_id(table['map_id']),'stream operations map')
                                opened.append(fd);current_operations[table['target_id']]=fd
                                step['operations'].append(table)
                            for member in loaded_members(staged_receipt,Path('/stream/'+str(index)+'/image.tsv'),types,lib):
                                identity=member['program_id'];btf=member['target_btf_id'];table_only=member['table_only']
                                step['functions'].append(member)
                                if identity in retained and btf>0 and not table_only:
                                    current[btf]=Function(0,btf,retained[identity])
                                elif not table_only:
                                    step['errors'].append(member['target']+': load_error='+str(member['load_error'])+' native_btf='+str(btf))
                            links=json.loads(subprocess.check_output([str(args.bpftool),'-j','link','show']))
                            stage_link=next(p for p in links if p.get('type')=='kernel_rule' and
                                            any(owner['pid']==loader.pid for owner in p.get('pids',[])))
                            fd=checked(lib.bpf_link_get_fd_by_id(stage_link['id']),'staging link')
                            try:checked(lib.rt_component_link_detach(fd),'detach staging scope')
                            finally:os.close(fd)
                            step.update(staged=True,staging_link_id=stage_link['id'])
                    except Exception as error:step['errors'].append(repr(error))
                    finally:
                        release.write_text('release\n')
                        step['loader_returncode']=loader.wait()
                if receipt.exists():
                    full=read_stream_receipt(receipt)
                    step['receipt']={k:full.get(k)for k in ('returncode','publication_error','restoration_error',
                        'loaded_programs','linked_entries','restored_entries','refused')}
                    step['load_failures']=[dict(program=load.get('program'),load_error=load.get('load_error'),
                        cause=(load.get('load_rejection')or load.get('native_rejection')or load.get('rejection')or'').split('\n',1)[0])
                        for load in receipt_loads(full)if load.get('load_error')not in(None,0)]
                    # Keep full diagnostics in the receipt file, never dump verifier states.
                else:step['errors'].append('loader produced no receipt')
                step['evidence_retention']=retain_stream_evidence([receipt,folder/'loader.log',
                    folder/'retained.json',folder/'retained.json.acquired.json'])
                step['staging_ns']=time.monotonic_ns()-begin
            else:step['errors'].append(row.get('cause','no produced package'))
            array=(Function*len(current))(*current.values());arrays.append(array)
            operations=(C.c_int*len(current_operations))(*current_operations.values());arrays.append(operations)
            versions.append(Version(len(operations),0,C.addressof(operations),len(current),0,C.addressof(array),0))
            step['cumulative_bound_functions']=len(current)
            step['cumulative_operations']=len(current_operations)
            save(step)
        for selection in range(len(versions)+1):
            fd=checked(lib.rt_kernel_rule_query_program(None,0,selection,None,0),'stream selection')
            opened.append(fd);policies.append(fd)
        versions_array=(Version*len(versions))(*versions)
        switch_marker(args,marker,'prepared_graph_begin',0,'image')
        link=checked(lib.rt_kernel_rule_link(policies[0],versions_array,len(versions),0),'stream version graph')
        switch_marker(args,marker,'prepared_graph_end',0,'image')
        if args.ready_file:args.ready_file.write_text('ready\n')
        if args.go_file:
            while not args.go_file.exists():time.sleep(.01)
        window(0,'image');selected=0
        for index,step in enumerate(result['steps'],1):
            variant=step.get('stage',step['commit'][:12])
            switch_marker(args,marker,'update_begin',index,variant)
            begin=time.monotonic_ns();rc=lib.rt_kernel_rule_update(link,policies[index],policies[selected])
            end=time.monotonic_ns();error=C.get_errno()if rc<0 else 0
            switch_marker(args,marker,'update_end',index,variant)
            result['transitions'].append(dict(index=index,begin_ns=begin,end_ns=end,returncode=rc,errno=error))
            if rc==0:selected=index
            changed=[f for f in step['functions']if f['program_id'] and f['target_btf_id']>0 and not f['table_only']]
            step.update(applied=rc==0 and step['staged']and bool(changed),bound_entries=len(changed),
                        operations_applied=rc==0 and step['staged']and bool(step['operations']),
                        selection_returncode=rc,selection_errno=error)
            if rc:step['errors'].append('policy update errno '+str(error))
            result['selections'].append(dict(segment=index,variant=variant,selected_version=selected))
            save(step);window(index,variant)
        switch_marker(args,marker,'update_begin',len(versions)+1,'image')
        begin=time.monotonic_ns();rc=lib.rt_kernel_rule_update(link,policies[0],policies[selected])
        result['transitions'].append(dict(index=len(versions)+1,begin_ns=begin,end_ns=time.monotonic_ns(),returncode=rc,errno=C.get_errno()if rc<0 else 0))
        switch_marker(args,marker,'update_end',len(versions)+1,'image')
        result['rollback_returncode']=rc;save();window(len(versions)+1,'image')
        result.update(segments=len(versions)+2,functions=len(current),operations=len(current_operations),
                      component_loads=sum(s['staged']for s in result['steps']),policy_loads=len(policies))
        return result
    finally:
        if link>=0:
            switch_marker(args,marker,'detach_begin',len(versions)+2,'image')
            result['detach_returncode']=lib.rt_component_link_detach(link)
            result['detach_errno']=C.get_errno()if result['detach_returncode']<0 else 0
            switch_marker(args,marker,'detach_end',len(versions)+2,'image');os.close(link)
        for fd in reversed(opened):os.close(fd)
        if types:lib.btf__free(types)
        save();marker.close()


def entry_segments(args):
    """Reuse a complete loaded graph; alternate global default/upstream policies."""
    lib=C.CDLL(str(args.library),use_errno=True)
    for name in ('bpf_link_get_fd_by_id','bpf_prog_get_fd_by_id','bpf_map_get_fd_by_id'):
        getattr(lib,name).argtypes=[C.c_uint32]
    lib.rt_kernel_rule_query_program.argtypes=[C.c_char_p,C.c_uint64,C.c_uint32,C.c_void_p,C.c_uint32]
    lib.rt_kernel_rule_link.argtypes=[C.c_int,C.POINTER(Version),C.c_uint32,C.c_int]
    lib.rt_kernel_rule_update.argtypes=[C.c_int,C.c_int,C.c_int]
    lib.rt_component_link_detach.argtypes=[C.c_int]
    lib.rt_component_rule_info.argtypes=[C.c_int,C.POINTER(C.c_uint64),C.POINTER(C.c_uint32),C.POINTER(C.c_uint32),C.POINTER(C.c_uint32)]
    sequence=getattr(args,'global_then_cgroup',False)
    inventory=json.loads(subprocess.check_output([str(args.bpftool),'-j','link','show']))
    original=next(row for row in inventory if (row.get('type')in('entry','kernel_rule')if sequence else row.get('type')==('kernel_rule'if args.selection_cgroup else'entry'))and
        any(p['pid']==os.getppid() for p in row.get('pids',[])))
    if args.selection_cgroup:
        types=native_btf(lib)
        try:
            receipt=read_stream_receipt(args.bootstrap_receipt)
            original['members']=[dict(target_btf_id=row['target_btf_id'],prog_id=row['program_id'])
                for row in loaded_members(receipt,args.bootstrap_plan,types,lib)
                if row['program_id']is not None and row['target_btf_id']>0 and not row['table_only']]
            original['operations_ids']=[row['map_id']for row in receipt.get('operations_tables',[])if row['populated']]
        finally:lib.btf__free(types)
    args.result.with_name('segment-bootstrap-link.json').write_text(json.dumps(original,indent=2)+'\n')
    opened=[];link=-1;result={};retained={};scope=0
    marker=args.marker.open('w',buffering=1)
    try:
        if args.retain_stored_addresses:
            programs=json.loads(subprocess.check_output([str(args.bpftool),'-j','prog','show']))
            retained,record=retain_version(lib,programs,os.getppid(),args.retained_version,args.retention_result,
                                            holder_selection(args))
            opened.extend(retained.values());result['retained_version']=record
        functions=[]
        for row in original['members']:
            fd=retained.get(row['prog_id'])
            if fd is None:
                fd=checked(lib.bpf_prog_get_fd_by_id(row['prog_id']),'retained program');opened.append(fd)
            functions.append(Function(0,row['target_btf_id'],fd))
        maps=[]
        for identity in original['operations_ids']:
            fd=checked(lib.bpf_map_get_fd_by_id(identity),'retained operations map');opened.append(fd);maps.append(fd)
        array=(Function*len(functions))(*functions);operations=(C.c_int*len(maps))(*maps)
        version=Version(len(maps),0,C.addressof(operations),len(functions),0,C.addressof(array),0)
        bootstrap=checked(lib.bpf_link_get_fd_by_id(original['id']),'bootstrap link');opened.append(bootstrap)
        switch_marker(args,marker,'bootstrap_restore_begin',0,'image')
        checked(lib.rt_component_link_detach(bootstrap),'restore image before segment zero')
        switch_marker(args,marker,'bootstrap_restore_end',0,'image')
        policies=[]
        if args.selection_cgroup:
            scope=os.open(args.selection_cgroup,os.O_RDONLY|os.O_DIRECTORY|os.O_CLOEXEC);opened.append(scope)
            lib.rt_cgroup_rule_program.argtypes=[C.c_int,C.c_uint32,C.c_void_p,C.c_uint32]
            result['selection_scope']=dict(cgroup=str(args.selection_cgroup),cgroup_id=os.fstat(scope).st_ino)
        else:result['selection_scope']=dict(cgroup=None,cgroup_id=None)
        choices=(('global',0),('global',1),('cgroup',1))if sequence else tuple(('cgroup'if scope else'global',selection)for selection in(0,1))
        for kind,selection in choices:
            fd=checked(lib.rt_cgroup_rule_program(scope,selection,None,0)if kind=='cgroup'else lib.rt_kernel_rule_query_program(None,0,selection,None,0),'selection policy')
            opened.append(fd);policies.append(fd)
        if sequence:result['selection_scope']=dict(cgroup=None,cgroup_id=None,scoped_predicate_cgroup=str(args.selection_cgroup),scoped_predicate_cgroup_id=os.fstat(scope).st_ino,policy_sequence=['image','global','scoped','image'])
        switch_marker(args,marker,'prepared_graph_begin',0,'image')
        link=checked(lib.rt_kernel_rule_link(policies[0],C.byref(version),1,0 if sequence else scope),'prepared graph')
        switch_marker(args,marker,'prepared_graph_end',0,'image')
        result['resident_during_baseline']=dict(ownership='outer publisher plus retained graph/program and operations FDs',function_program_ids=[row['prog_id']for row in original['members']],operations_map_ids=original['operations_ids'],reclamation_claim=False)
        return segment_windows(args,result,marker,lib=lib,link=link,policies=policies,
                               functions=functions,maps=maps,retained=retained)
    finally:
        if link>=0:
            switch_marker(args,marker,'detach_begin',args.switches+1,'image')
            result['detach_returncode']=lib.rt_component_link_detach(link)
            switch_marker(args,marker,'detach_end',args.switches+1,'image')
            result['detach_errno']=C.get_errno()if result['detach_returncode']<0 else 0
            os.close(link)
        for fd in reversed(opened):os.close(fd)
        args.result.write_text(json.dumps(result,indent=2)+'\n')
        marker.close()


def callback_workload(args):
    """Keep upstream-created files, then write only after the loader has exited.

    File I/O is a trigger, not evidence that rsv work actually ran. The existing
    trace/JIT observations supply that evidence or leave the witness open.
    """
    args.callback_output.mkdir(parents=True,exist_ok=True)
    args.callback_root.mkdir(parents=True,exist_ok=True)
    fds=[];rows=[]
    try:
        for index in range(10):
            path=args.callback_root/('kept-'+str(index))
            fd=os.open(path,os.O_CREAT|os.O_EXCL|os.O_RDWR,0o600);fds.append(fd)
            os.posix_fallocate(fd,0,1024*1024)
            info=os.fstat(fd)
            rows.append(dict(path=str(path),fd=fd,inode=info.st_ino,device=info.st_dev))
        ready=dict(pid=os.getpid(),created_ns=time.monotonic_ns(),files=rows,
            lifetime='FDs remain open through all post-loader writes; no callback execution inferred')
        pending=args.callback_output/'ready.pending'
        pending.write_text(json.dumps(ready,indent=2)+'\n');pending.rename(args.callback_output/'ready.json')
        while not (args.callback_output/'go').exists():time.sleep(.01)
        with (args.callback_output/'writes.jsonl').open('w') as log:
            for round_ in range(args.callback_rounds):
                for row,fd in zip(rows,fds):
                    begin=time.monotonic_ns()
                    size=os.pwrite(fd,bytes([65+round_])*4096,round_*4096)
                    os.fdatasync(fd)
                    log.write(json.dumps(dict(round=round_,inode=row['inode'],device=row['device'],
                        begin_ns=begin,end_ns=time.monotonic_ns(),bytes=size))+'\n');log.flush()
        (args.callback_output/'done.json').write_text(json.dumps(dict(
            pid=os.getpid(),completed_ns=time.monotonic_ns(),writes=10*args.callback_rounds,
            scope='file writes only; qualifying callback count comes only from trace joins'))+'\n')
    finally:
        for fd in fds:os.close(fd)


def libmicro_folio_probe(args):
    """One untimed native write observes the actual folio at write_begin."""
    import re
    root=Path('/sys/kernel/tracing');event=root/'events/kprobes/uc_libmicro_folio'
    subprocess.run(['/bin/busybox','mkdir','-p',str(root)],check=True)
    if not(root/'tracing_on').exists():subprocess.run(['/bin/busybox','mount','-t','tracefs','tracefs',str(root)],check=True)
    observation=dict(method='native-kprobe',order=None);stage='trace-reset'
    try:
        (root/'tracing_on').write_text('0');(root/'trace').write_text('')
        stage='define'
        with(root/'kprobe_events').open('a')as out:
            out.write('p:uc_libmicro_folio ext4_block_write_begin flags=+0(%si):x64 flags1=+'+str(args.folio_page_bytes)+'(%si):x64\n')
        stage='enable';(event/'enable').write_text('1');(root/'tracing_on').write_text('1')
        stage='native-write'
        command=['/usr/local/bin/libmicro-pwrite','-C','1','-D','1','-N','folio_probe','-s','1k','-f','/data/libmicro-vfile']
        with Path('/output/libmicro-folio-probe.stdout').open('w')as out,Path('/output/libmicro-folio-probe.stderr').open('w')as err:
            rc=subprocess.run(command,stdout=out,stderr=err).returncode
        (root/'tracing_on').write_text('0');trace=(root/'trace').read_text();Path('/output/libmicro-folio.trace').write_text(trace)
        match=re.search(r'flags=(0x[0-9a-f]+) flags1=(0x[0-9a-f]+)',trace)
        if not match:return dict(method='native-kprobe',returncode=rc,error='no write_begin event observed',order=None)
        flags,flags1=[int(x,16)for x in match.groups()]
        return dict(method='native-kprobe',returncode=rc,flags=flags,flags1=flags1,order=flags1&255 if flags&64 else 0,
                    page_bytes=args.folio_page_bytes,scope=Path('/proc/self/cgroup').read_text())
    except Exception as error:
        observation.update(error=repr(error),stage=stage)
        if(root/'error_log').exists():observation['tracefs_error_log']=(root/'error_log').read_text()
        return observation
    finally:
        try:
            (root/'tracing_on').write_text('0')
            if(event/'enable').exists():
                (event/'enable').write_text('0')
                with(root/'kprobe_events').open('a')as out:out.write('-:uc_libmicro_folio\n')
        except Exception as error:observation['cleanup_error']=repr(error)


def libmicro_loop(args):
    """Repeat an official benchmark across existing publication windows."""
    target=Path('/data/libmicro-vfile')
    name='udp-hash4'if args.udp_hash4_loop else'libmicro'
    observation=dict(scope=Path('/proc/self/cgroup').read_text())
    try:
        if name=='libmicro':observation.update(libmicro_folio_probe(args))
    except Exception as error:
        observation.update(order=None,error=repr(error))
        diagnostic=Path('/sys/kernel/tracing/error_log')
        if diagnostic.exists():observation['tracefs_error_log']=diagnostic.read_text()
    Path('/output/'+name+('-folio.json'if name=='libmicro'else'-context.json')).write_text(json.dumps(observation)+'\n')
    Path('/output/segment-workloads-ready').touch()
    iteration=0
    with Path('/output/segment-'+name+'.jsonl').open('w',buffering=1)as log:
        while not Path('/output/segment-workloads-stop').exists():
            command=['/usr/local/bin/libmicro-pwrite','-E','-C','200','-L','-S','-N','pwrite_u1k','-s','1k','-f',str(target)]
            if name=='udp-hash4':command=['/usr/local/bin/udp-hash4-bench','buggy','500','200000']
            begin=time.monotonic_ns()
            with Path('/output/'+name+'-'+str(iteration)+'.txt').open('w')as out,Path('/output/'+name+'-'+str(iteration)+'.stderr').open('w')as err:
                rc=subprocess.run(command,stdout=out,stderr=err).returncode
            log.write(json.dumps(dict(iteration=iteration,begin_ns=begin,end_ns=time.monotonic_ns(),returncode=rc,command=command))+'\n')
            iteration+=1
            if rc:return rc
    return 0


def build_loop(args):
    from importlib import import_module
    workload=import_module('compile-workload')
    iteration=0
    with Path('/output/segment-builds.jsonl').open('w',buffering=1)as log:
        while not Path('/output/segment-workloads-stop').exists():
            begin=time.monotonic_ns();rc=workload.guest_build(force=True)
            metrics=json.loads(Path('/output/build-metrics.json').read_text())
            log.write(json.dumps(dict(iteration=iteration,begin_ns=begin,end_ns=time.monotonic_ns(),metrics=metrics))+'\n')
            Path('/output/build-metrics.json').rename('/output/build-metrics-'+str(iteration)+'.json')
            for name in ('build-elf.txt','build.done'):
                source=Path('/output')/name
                if source.exists():source.rename('/output/'+name+'-'+str(iteration))
            iteration+=1
            if rc:return rc
    return 0


def run(args):
    lib=C.CDLL(str(args.library),use_errno=True)
    lib.bpf_prog_get_fd_by_id.argtypes=[C.c_uint32]
    lib.rt_cgroup_rule_program.argtypes=[C.c_int,C.c_uint32,C.c_void_p,C.c_uint32]
    lib.rt_kernel_rule_link.argtypes=[C.c_int,C.POINTER(Version),C.c_uint32,C.c_int]
    lib.rt_kernel_rule_update.argtypes=[C.c_int,C.c_int,C.c_int]
    lib.rt_component_link_detach.argtypes=[C.c_int]
    types=native_btf(lib)
    opened=[];link=-1
    marker=args.marker.open('w',buffering=1)
    def emit(event,**fields):
        marker.write('M10V1 event='+event+' '+ ' '.join(str(k)+'='+str(v) for k,v in fields.items())+'\n')
    try:
        arrays=[]
        for plan,log in ((args.a_plan,args.a_log),(args.b_plan,args.b_log)):
            programs=loaded(log)
            rows=[line.split() for line in plan.read_text().splitlines() if line.strip() and not line.startswith('#')]
            functions=[];targets=set()
            for row in rows:
                target=row[2]
                if target not in ('filemap_splice_read','splice_folio_into_pipe'):continue
                if target in targets:raise ValueError('duplicate target in producer plan: '+target)
                targets.add(target)
                identity=programs[target]['id']
                fd=checked(lib.bpf_prog_get_fd_by_id(identity),'retained program '+target);opened.append(fd)
                btf=checked(lib.btf__find_by_name_kind(types,target.encode(),12),'native target '+target)
                functions.append(Function(0,btf,fd))
            if len(functions)!=2:raise ValueError('two distinct loaded pair targets are required')
            arrays.append((Function*2)(*functions))
        cgroup=os.open(args.cgroup,os.O_RDONLY|os.O_DIRECTORY);opened.append(cgroup)
        policies=[]
        for selection in (1,2):
            fd=checked(lib.rt_cgroup_rule_program(cgroup,selection,None,0),'selection policy');opened.append(fd);policies.append(fd)
        versions=(Version*2)(*(Version(0,0,0,2,0,C.addressof(array),0) for array in arrays))
        link=checked(lib.rt_kernel_rule_link(policies[0],versions,2,cgroup),'two-version scope rule')
        emit('window_begin')
        current=0
        if args.cycles==0:time.sleep(args.fixed_seconds)
        for cycle in range(args.cycles):
            for selected in (1,0):
                emit('transition_begin',cycle=cycle,selection=selected+1)
                rc=lib.rt_kernel_rule_update(link,policies[selected],policies[current])
                emit('transition_end',cycle=cycle,selection=selected+1,rc=rc)
                checked(rc,'policy update');current=selected
                if args.hold_ms:time.sleep(args.hold_ms/1000)
        emit('window_end')
        return dict(cycles=args.cycles,transitions=args.cycles*2,policy_loads=2,component_loads='held by staging loaders')
    finally:
        if link>=0:
            lib.rt_component_link_detach(link);os.close(link)
        for fd in reversed(opened):os.close(fd)
        if types:lib.btf__free(types)
        marker.close()


def main():
    parser=argparse.ArgumentParser(description=__doc__.splitlines()[0])
    for name in ('library','a-plan','a-log','b-plan','b-log','cgroup'):
        parser.add_argument('--'+name,type=Path)
    parser.add_argument('--entry-segments',action='store_true')
    parser.add_argument('--global-then-cgroup',action='store_true',help='three existing policies: image, global candidate, cgroup candidate')
    parser.add_argument('--update-stream',type=Path,help='ordered retained packages staged in empty scopes')
    parser.add_argument('--native-btf-exit-probe',action='store_true',help='diagnose Native BTF/Python exit without loading a component or running applications')
    parser.add_argument('--image-only-segments',action='store_true',
        help='same workload windows and callback writes without loading or publishing an experimental graph')
    parser.add_argument('--build-loop',action='store_true')
    parser.add_argument('--libmicro-loop',action='store_true')
    parser.add_argument('--udp-hash4-loop',action='store_true')
    parser.add_argument('--folio-page-bytes',type=int)
    parser.add_argument('--callback-witness',action='store_true')
    parser.add_argument('--callback-workload',action='store_true')
    parser.add_argument('--callback-root',type=Path,default=Path('/tmp/nginx/html/retirement'))
    parser.add_argument('--callback-output',type=Path,default=Path('/output/callback-witness'))
    parser.add_argument('--callback-rounds',type=int,default=10,help='untimed witness write rounds; host control uses one, guest default remains ten')
    parser.add_argument('--bpftool',type=Path,default=Path('/usr/local/bin/bpftool'))
    parser.add_argument('--switches',type=int,default=10)
    parser.add_argument('--bootstrap-receipt',type=Path,help='existing outer loader receipt for a scoped segmented graph')
    parser.add_argument('--bootstrap-plan',type=Path,help='existing producer image.tsv for that scoped graph')
    parser.add_argument('--selection-cgroup',type=Path,help='reuse the existing cgroup rule API for this prepared graph')
    parser.add_argument('--switch-markers',action='store_true',help='record application-observed transition brackets on the existing marker stream')
    parser.add_argument('--segment-seconds',type=float,default=30)
    parser.add_argument('--result',type=Path,default=Path('/output/segment-controller.json'))
    parser.add_argument('--retain-stored-addresses',action='store_true')
    parser.add_argument('--record-update-memory',action='store_true',
        help='observe guest meminfo before/after each policy update; no workload setting change')
    parser.add_argument('--retained-version',default='ext4/upstream-native-2470')
    parser.add_argument('--retention-result',type=Path,default=Path('/output/retained-version.json'))
    parser.add_argument('--hold-program-fds',type=Path,help=argparse.SUPPRESS)
    parser.add_argument('--stream-receipt-summary',type=Path,help=argparse.SUPPRESS)
    parser.add_argument('--retained-command',nargs=argparse.REMAINDER,
        help='hold the parent loader programs until guest shutdown, then exec this workload')
    parser.add_argument('--retention-plan',action='store_true',help='host data only, from retained observations')
    parser.add_argument('--program-inventory',type=Path)
    parser.add_argument('--loader-pid',type=int)
    parser.add_argument('--site-inventory',type=Path)
    parser.add_argument('--stored-site-inventory',type=Path,
        help='stored-address site CSV; selects the holder set instead of the whole version')
    parser.add_argument('--stored-image-plan',type=Path,
        help='the package plan those sites were reviewed against (object to program)')
    parser.add_argument('--transaction',type=Path)
    parser.add_argument('--ready-file',type=Path)
    parser.add_argument('--go-file',type=Path)
    parser.add_argument('--marker',type=Path,default=Path('/sys/kernel/tracing/trace_marker'))
    parser.add_argument('--cycles',type=int,default=2000)
    parser.add_argument('--hold-ms',type=float,default=20)
    parser.add_argument('--fixed-seconds',type=float,default=80)
    parser.add_argument('--dry-run',action='store_true')
    args=parser.parse_args()
    if args.global_then_cgroup:args.switches=2
    if args.cycles<0 or args.hold_ms<0 or args.fixed_seconds<0:parser.error('nonnegative cycles/hold/control duration required')
    if args.dry_run:
        chosen=holder_selection(args)
        print(json.dumps(dict(cycles=args.cycles,transitions=0 if args.image_only_segments else args.switches if args.entry_segments else 2*args.cycles,
            segments=args.switches+1 if args.entry_segments or args.image_only_segments else None,version_record_bytes=C.sizeof(Version),
            function_record_bytes=C.sizeof(Function),retain_stored_addresses=args.retain_stored_addresses,
            stored_selection=chosen and dict(sites=chosen['sites'],objects=len(chosen['objects']),programs=len(chosen['programs'])),
            retention_result=str(args.retention_result),build=False,guest_syscalls=False)))
    elif args.native_btf_exit_probe:native_btf_exit_probe(args)
    elif args.stream_receipt_summary:print(json.dumps(stream_receipt_summary(args.stream_receipt_summary)))
    elif args.hold_program_fds:hold_program_fds(args.hold_program_fds,args.retention_result)
    elif args.retained_command:retained_command(args)
    elif args.retention_plan:
        def read_json(path):
            return json.loads(gzip.decompress(path.read_bytes()) if path.suffix=='.gz' else path.read_bytes())
        result=retained_version_plan(read_json(args.program_inventory),args.loader_pid,args.retained_version,
                                      holder_selection(args))
        if args.site_inventory and args.transaction:
            with args.site_inventory.open(newline='') as stream:
                result=bind_retained_sites(result,list(csv.DictReader(stream)),read_json(args.transaction))
        result.update(planning_only=True,source_inventory=str(args.program_inventory),source_transaction=str(args.transaction))
        args.retention_result.write_text(json.dumps(result,indent=2)+'\n')
        with args.retention_result.with_suffix('.csv').open('w',newline='')as stream:
            writer=csv.DictWriter(stream,['version','program_id','program','bytes_jited','bytes_memlock','map_ids'],lineterminator='\n')
            writer.writeheader()
            for row in result['programs']:writer.writerow(dict(version=args.retained_version,**row))
        print(json.dumps(dict(version=result['version'],programs=len(result['programs']),
            bytes_jited=result['bytes_jited'],bytes_memlock=result['bytes_memlock'],planning_only=True)))
    elif args.callback_workload:callback_workload(args)
    elif args.libmicro_loop or args.udp_hash4_loop:raise SystemExit(libmicro_loop(args))
    elif args.build_loop:raise SystemExit(build_loop(args))
    elif args.image_only_segments:print(json.dumps(image_segments(args)))
    else:
        result=stream_segments(args)if args.update_stream else entry_segments(args)if args.entry_segments else run(args)
        if args.entry_segments or args.update_stream:args.result.write_text(json.dumps(result,indent=2)+'\n')
        print(json.dumps(result))


if __name__=='__main__':main()
