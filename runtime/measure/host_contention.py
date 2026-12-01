"""Shared guest-window host contention observations; no argv or environments."""
import gzip
import json
import os
from pathlib import Path
import re
import subprocess
import threading
import time

def append_trace_definition(path, definition):
    """Append tracefs definitions without FileIO's unsupported SEEK_END."""
    descriptor=os.open(path,os.O_WRONLY|os.O_APPEND)
    try:return os.write(descriptor,definition.encode())
    finally:os.close(descriptor)

def trace_lossless(statistics):
    from runtime.measure.native_trace import trace_lossless as retained_trace_lossless
    return retained_trace_lossless(statistics)


def loader_map_capture_jobs(bpftool, programs, map_inventory):
    """Read operations' sole key too, including maps absent from prog.map_ids.

    Their value is the kernel's method-program ID representation, not native
    callback addresses. Use one lookup rather than next-key enumeration.
    """
    operations={row['id'] for row in map_inventory if row.get('type')=='operations'}
    referenced={identity for row in programs for identity in row.get('map_ids',[])}
    return ([dict(name='operations/'+str(identity)+'.json',
                  argv=[bpftool,'-j','map','lookup','id',identity,'key','hex','00','00','00','00'])
             for identity in sorted(operations)]+
            [dict(name='maps/'+str(identity)+'.json',
                  argv=[bpftool,'-j','map','dump','id',identity])
             for identity in sorted(referenced-operations)])


def guest_loader_capture(output, moment, bpftool, transaction=None, *,
                         jit_programs=(), release_trace_offset=None, callback_offsets=None,
                         work_functions=()):
    """Read the frozen guest interfaces; missing inventories remain partial."""
    import csv,shutil
    from concurrent.futures import ThreadPoolExecutor
    root=output/moment;root.mkdir(parents=True,exist_ok=True)
    if moment=='before':
        package=output/'package';package.mkdir(exist_ok=True)
        for name in ('files.json','entries.json','image.tsv','functions.tsv','operations.tsv','catalog.json','catalog.json.gz'):
            source=Path('/switch')/name
            if source.is_file() and not (package/name).exists():os.link(source,package/name)
        for name in ('publish-package.json','unlink-package.json'):
            source=Path('/switch')/name
            if source.is_file() and not (output/name).exists():os.link(source,output/name)
    records=[]
    index=output/'capture-index.csv';index_lock=threading.Lock()
    def command(name, argv=None, source=None, value=None, stat_source=None, link_source=None):
        path=root/name;path.parent.mkdir(parents=True,exist_ok=True)
        if source is not None:path=path.with_name(path.name+'.gz')
        begin=time.monotonic_ns();rc=0;error=b''
        try:
            if argv is not None:
                done=subprocess.run(list(map(str,argv)),capture_output=True)
                data,error,rc=done.stdout,done.stderr,done.returncode
            elif source is not None:
                # A live load receipt can exceed90MB. Stream its exact bytes
                # to the retained gzip rather than duplicating it in Python
                # memory and in the guest's unreclaimable output filesystem.
                with Path(source).open('rb') as incoming,gzip.open(path,'wb',compresslevel=1) as retained:
                    shutil.copyfileobj(incoming,retained,length=1<<20)
                data=None
            elif stat_source is not None:data=str(Path(stat_source).stat().st_ino).encode()
            elif link_source is not None:data=os.readlink(link_source).encode()
            else:data=value
        except OSError as failure:
            data=b'';error=str(failure).encode();rc=failure.errno or 1
        end=time.monotonic_ns()
        if data is not None:
            if source is not None:
                with gzip.open(path,'wb',compresslevel=1) as retained:retained.write(data)
            else:path.write_bytes(data)
        path.with_name(path.name+'.stderr').write_bytes(error)
        record=dict(moment=moment,capture_pid=os.getpid(),file=str(path.relative_to(output)),
            command=json.dumps(list(map(str,argv))) if argv is not None else
                'read '+str(source) if source else 'stat '+str(stat_source) if stat_source else
                'readlink '+str(link_source) if link_source else 'observed value',
            rc=rc,read_begin_ns=begin,read_end_ns=end,missing_reason=error.decode(errors='replace') if rc else '')
        # Preserve completed reads even if a later command or the process
        # itself stops before the whole phase finishes.
        with index_lock,index.open('a',newline='') as stream:
            writer=csv.DictWriter(stream,fieldnames=list(record))
            if stream.tell()==0:writer.writeheader()
            writer.writerow(record)
        return record
    def batch(jobs):
        with ThreadPoolExecutor(max_workers=os.cpu_count() or 1) as pool:
            records.extend(pool.map(lambda job:command(**job),jobs))
    records.append(command('links.begin.json',[bpftool,'-j','link','show']))
    batch([dict(name='programs.json',argv=[bpftool,'-j','prog','show']),
           dict(name='maps.json',argv=[bpftool,'-j','map','show']),
           dict(name='modules.txt',source='/proc/modules'),dict(name='kallsyms.txt',source='/proc/kallsyms')])
    def parsed(name):
        try:
            data=json.loads((root/name).read_text())
            return data if isinstance(data,list) else [data]
        except (OSError,ValueError):return []
    programs=parsed('programs.json');links=parsed('links.begin.json')
    if moment == 'live' and release_trace_offset is not None:
        # Diagnostic tracing uses the frozen kernel's existing kprobe events.
        # Stream to the console so a later panic cannot erase the only copy.
        trace=Path('/sys/kernel/tracing')
        probes=[('entry_release','entry_release_work','argument=%di:x64'),
                ('entry_free','entry_free','argument=%di:x64'),
                ('code_put','bpf_entry_code_put','argument=%di:x64'),
                ('prog_free','bpf_prog_free',
                 f'argument=%di:x64 function_candidate=+{release_trace_offset}(%di):x64'),
                ('jit_free','bpf_jit_free',
                 f'argument=%di:x64 function_candidate=+{release_trace_offset}(%di):x64')]
        observations=[]
        # A location-only control separates address registration from fetch
        # argument parsing. Both are observations, never admission conditions.
        definitions=[(event+'_control',symbol,'') for event,symbol,_ in probes]+probes
        for event,symbol,arguments in definitions:
            definition=f'p:usecase_release/{event} {symbol} {arguments}\n'
            stage='open'
            try:
                # FileIO append mode seeks to SEEK_END before writing;
                # tracefs seq files do not support that seek. Append with
                # the kernel fd flags directly, preserving earlier events.
                stage='register'
                written=append_trace_definition(trace/'kprobe_events',definition)
                stage='enable'
                (trace/'events/usecase_release'/event/'enable').write_text('1\n')
                observations.append(dict(definition=definition,stage='enabled',written=written,error=None))
            except OSError as error:
                observation=dict(definition=definition,stage=stage,error=str(error))
                try:observation['trace_error_log']=(trace/'error_log').read_text()
                except OSError as diagnostic:observation['trace_error_log_error']=str(diagnostic)
                observations.append(observation)
        batch([dict(name='release-'+name.replace('/','-'),source=trace/name)
               for name in ('kprobe_events','error_log','available_events','tracing_on')])
        records.append(command('release-dmesg.txt',['/bin/busybox','dmesg']))
        try:
            (trace/'tracing_on').write_text('1\n')
            with Path('/dev/console').open('wb',buffering=0) as console:
                reader=subprocess.Popen(['/bin/busybox','cat',str(trace/'trace_pipe')],stdout=console)
            observations.append(dict(trace_reader_pid=reader.pid))
        except OSError as error:observations.append(dict(trace_reader_error=str(error)))
        records.append(command('release-trace.json',value=json.dumps(observations).encode()))
        print('LOADER_RELEASE_TRACE\t'+json.dumps(observations),flush=True)
    exported_functions=[]
    if jit_programs:
        try:
            with gzip.open(root/'kallsyms.txt.gz','rt') as stream:
                jit_symbols={int(fields[0],16):fields[2] for line in stream
                             if len(fields:=line.split())>=3 and int(fields[0],16)}
        except (OSError,ValueError) as error:
            jit_symbols={}
            records.append(command('jit-symbols-error.json',value=json.dumps(dict(error=str(error))).encode()))
        # bpftool may print the full BTF name while older program-info
        # interfaces expose only the fixed-size name prefix. Keep both forms.
        wanted={spelling for name in jit_programs for spelling in (name,name[:15],name[:16])}
        def jit_program(row):
            import struct
            snapshot=guest_program_snapshot(row['id'],jit_details=True)
            records.append(command('jit/'+str(row['id'])+'.json.gz',
                                   value=gzip.compress(json.dumps(snapshot).encode(),compresslevel=1)))
            exports=[];errors=list(snapshot['errors'])
            for program in snapshot['programs']:
                try:
                    done=subprocess.run([str(bpftool),'-j','btf','dump','id',str(program['btf_id'])],capture_output=True)
                    records.append(command('jit/'+str(row['id'])+'-btf.json',value=done.stdout))
                    if done.returncode:
                        errors.append(dict(operation='btf_dump',returncode=done.returncode,
                                           stderr=done.stderr.decode(errors='replace')))
                        continue
                    types={item['id']:item for item in json.loads(done.stdout)['types']}
                    info=bytes.fromhex(program.get('func_info',''))
                    for index,(address,length) in enumerate(zip(program.get('jited_ksyms',()),program.get('jited_func_lens',()))):
                        _,type_id=struct.unpack_from('<II',info,index*program['func_info_record_size'])
                        exports.append(dict(program_id=program['id'],btf_id=program['btf_id'],
                            type_id=type_id,function=types.get(type_id,{}).get('name'),
                            address=address,length=length,kernel_symbol=jit_symbols.get(address)))
                except (OSError,ValueError,KeyError,struct.error) as error:
                    errors.append(dict(operation='jit_export_names',error=str(error)))
            result=dict(moment=moment,program_id=row['id'],program_name=row.get('name'),
                        functions=exports,errors=errors)
            exported_functions.extend(exports)
            records.append(command('jit/'+str(row['id'])+'-functions.json',value=json.dumps(result).encode()))
            print('LOADER_JIT_FUNCTIONS\t'+json.dumps(result),flush=True)
        with ThreadPoolExecutor(max_workers=os.cpu_count() or 1) as pool:
            list(pool.map(jit_program,[row for row in programs if row.get('name') in wanted]))
    if moment=='live' and callback_offsets:
        trace=Path('/sys/kernel/tracing');observations=[]
        callbacks=sorted({row['address'] for row in exported_functions
                          if row['function']=='ext4_end_io_rsv_work'})
        work_metadata=[row for row in exported_functions if row['function'] in work_functions]
        stock_callbacks=sorted(set(callbacks)|{row['address'] for row in work_metadata})
        for name in work_functions:
            if not any(row['function']==name for row in work_metadata):
                observations.append(dict(function=name,error='no same-boot JIT function address exported'))
        for row in exported_functions:
            if row['function']!='ext4_alloc_inode':continue
            event='inode_'+str(row['program_id'])+'_'+str(row['address'])
            displacement=callback_offsets['function']
            definition=(f'r:usecase_callback/{event} 0x{row["address"]:x} '
                        f'inode=$retval:x64 callback={displacement:+d}($retval):x64\n')
            try:
                append_trace_definition(trace/'kprobe_events',definition)
                (trace/'events/usecase_callback'/event/'enable').write_text('1\n')
                observations.append(dict(definition=definition,error=None))
            except OSError as error:observations.append(dict(definition=definition,error=str(error)))
        member=callback_offsets['function']-callback_offsets['work']
        for event,symbol,argument,kind in [('queue','__queue_work',3,'p'),
                ('queue_return','__queue_work',3,'r'),('execute','process_one_work',2,'p')]:
            definition=(f'{kind}:usecase_callback/{event} {symbol} work=$arg{argument}:x64 '
                        f'callback=+{member}($arg{argument}):x64\n')
            if 'inode_number'in callback_offsets:
                definition=(definition.rstrip()+
                    f' inode_number={callback_offsets["inode_number"]:+d}($arg{argument}):u64'+
                    f' device=+{callback_offsets["superblock_device"]}'
                    f'({callback_offsets["inode_superblock"]:+d}($arg{argument})):u32\n')
            try:
                append_trace_definition(trace/'kprobe_events',definition)
                location=trace/'events/usecase_callback'/event
                if callbacks:
                    (location/'filter').write_text(' || '.join('callback == '+str(value) for value in callbacks)+'\n')
                    (location/'enable').write_text('1\n')
                observations.append(dict(definition=definition,error=None,enabled=bool(callbacks)))
            except OSError as error:observations.append(dict(definition=definition,error=str(error)))
        # Stock workqueue %p tokens cannot recover raw work/journal addresses.
        # Keep private worker observations separate from the inode layout above.
        journals=callback_offsets.get('worker_journals',{})
        if callback_offsets.get('worker_journal_error'):
            observations.append(dict(worker_journal_error=callback_offsets['worker_journal_error']))
        for row in work_metadata:
            layout=journals.get(row['function'])
            if layout is None:
                observations.append(dict(function=row['function'],worker_journal_layout=None))
                continue
            role='release' if row['function']=='retained_entry_release_work' else 'retire'
            for kind,suffix in [('p',''),('r','_return')]:
                event='journal_'+role+suffix
                definition=(f'{kind}:usecase_callback/{event} __queue_work work=$arg3:x64 '
                            f'callback=+{member}($arg3):x64')
                if kind=='p':
                    for field,offset in layout['fields'].items():
                        width='u8'if field=='published'else'x64'if field in ('programs','code_programs')else'u32'
                        definition+=f' journal_{field}={offset-layout["work_offset"]:+d}($arg3):{width}'
                definition+='\n'
                try:
                    append_trace_definition(trace/'kprobe_events',definition)
                    location=trace/'events/usecase_callback'/event
                    (location/'filter').write_text('callback == '+str(row['address'])+'\n')
                    (location/'enable').write_text('1\n')
                    observations.append(dict(definition=definition,error=None,enabled=True,
                        worker_function=row['function'],journal_layout=layout))
                except OSError as error:
                    observations.append(dict(definition=definition,error=str(error),
                        worker_function=row['function'],journal_layout=layout))
        for event in ('workqueue_queue_work','workqueue_execute_start','workqueue_execute_end'):
            try:
                location=trace/'events/workqueue'/event
                # Observe the known rsv callbacks and explicitly requested
                # worker functions through stock events, without probing JIT text.
                if not stock_callbacks:
                    observations.append(dict(event=event,error='no requested callback address exported'));continue
                (location/'filter').write_text(' || '.join('function == '+str(value) for value in stock_callbacks)+'\n')
                (location/'enable').write_text('1\n')
                observations.append(dict(event=event,addresses=stock_callbacks,error=None))
                records.append(command('callback-trace/'+event+'.format',source=location/'format'))
            except OSError as error:observations.append(dict(event=event,error=str(error)))
        try:(trace/'options/sym-addr').write_text('1\n')
        except OSError as error:observations.append(dict(option='sym-addr',error=str(error)))
        result=dict(offsets=callback_offsets,observations=observations,callbacks=callbacks,
                    stock_callbacks=stock_callbacks,work_functions=work_metadata,
                    scope='trace observations only; failed registration or absent constructor join stays open')
        records.append(command('callback-trace.json',value=json.dumps(result).encode()))
        print('LOADER_CALLBACK_TRACE\t'+json.dumps(result),flush=True)
    policies={row.get('prog_id') for row in links if row.get('type')=='kernel_rule'}
    map_jobs=loader_map_capture_jobs(bpftool,programs,parsed('maps.json'))
    # Finish the targeted single-key reads before the bulk program-map dumps.
    # Return codes are recorded; they do not decide whether capture continues.
    batch([job for job in map_jobs if job['argv'][3]=='lookup'])
    batch([dict(name='policy-'+str(identity)+'.json',argv=[bpftool,'-j','prog','dump','xlated','id',identity])
           for identity in policies if identity is not None]+
          [job for job in map_jobs if job['argv'][3]!='lookup'])
    jobs=[]
    # A global experiment need not mount cgroupfs. Program-owner inventories
    # still expose independent holders after the original publisher exits.
    pids={owner['pid']for program in programs for owner in program.get('pids',[])
          if isinstance(owner.get('pid'),int)}
    scope=Path('/sys/fs/cgroup')
    for group in [scope,*scope.glob('*')]:
        if not group.is_dir():continue
        relative=str(group.relative_to(scope))
        for name in ('cgroup.procs','cgroup.threads'):
            jobs.append(dict(name='scope/'+relative+'/'+name,source=group/name))
        jobs.append(dict(name='scope/'+relative+'/inode.txt',stat_source=group))
        try:pids.update(map(int,(group/'cgroup.procs').read_text().split()))
        except (OSError,ValueError):pass
    for process in Path('/proc').glob('[0-9]*'):
        try:
            if (process/'comm').read_text().strip()=='image-link':
                pids.add(int(process.name))
                jobs.append(dict(name='publisher-command-'+process.name+'.txt',source=process/'cmdline'))
        except OSError:pass
    for pid in sorted(pids):
        process=Path('/proc')/str(pid)
        jobs.append(dict(name='scope/process-'+str(pid)+'.cgroup',source=process/'cgroup'))
        for name in ('comm','stat','statm'):
            jobs.append(dict(name='processes/'+str(pid)+'/'+name,source=process/name))
        for task in (process/'task').glob('[0-9]*'):
            for name in ('stack','status','wchan'):
                jobs.append(dict(name='tasks/'+str(pid)+'/'+task.name+'/'+name,source=task/name))
        for fd in (process/'fd').glob('*'):
            try:target=os.readlink(fd)
            except OSError:continue
            if 'bpf' in target:
                jobs.append(dict(name='fdinfo/'+str(pid)+'/'+fd.name,source=process/'fdinfo'/fd.name))
                jobs.append(dict(name='fdinfo/'+str(pid)+'/'+fd.name+'.link',link_source=fd))
    for module in Path('/sys/module').glob('*'):
        if (module/'refcnt').exists():jobs.append(dict(name='module-refcnt/'+module.name,source=module/'refcnt'))
    if moment=='before':
        for source in Path('/sys/kernel/btf').glob('*'):
            jobs.append(dict(name='../btf/'+source.name,source=source))
    trace=Path('/sys/kernel/tracing')
    if (trace/'tracing_on').exists():
        jobs.append(dict(name='trace/trace',source=trace/'trace'))
        for stats in trace.glob('per_cpu/cpu*/stats'):
            jobs.append(dict(name='trace/'+str(stats.relative_to(trace)),source=stats))
    if transaction:jobs.append(dict(name='transaction.json',source=transaction))
    batch(jobs)
    records.append(command('links.end.json',[bpftool,'-j','link','show']))
    state=dict(providers=[dict(id='bpf_prog:'+str(row['id']),resident=True,program_id=row['id'],observed=row)
                          for row in programs if 'id'in row],
        observation_limit='Partial exposed interfaces only; no complete runnable/dependency/reference/journal inventory or coherent snapshot is asserted',
        observations=dict(moment=moment,links_begin=moment+'/links.begin.json',links_end=moment+'/links.end.json',
                          begin_ns=records[0]['read_begin_ns'],end_ns=records[-1]['read_end_ns']))
    if moment in ('before','live'):
        (output/('publish-state.json' if moment=='before' else 'unlink-state.json')).write_text(json.dumps(state,indent=2)+'\n')
    return dict(moment=moment,reads=len(records),errors=sum(row['rc']!=0 for row in records),report_only=True)


def loader_progress_script(condition,label='CS2_LOADER_STAT'):
    """Retain changed guest loader CPU/state counters during cold publication."""
    return '''(
 previous=''
 while '''+condition+'''; do
  current=''
  for process in /proc/[0-9]*; do
   [ "$(/bin/busybox cat "$process/comm" 2>/dev/null)" = image-link ] || continue
   current="$current
$(/bin/busybox cat "$process/stat" 2>/dev/null)"
  done
  if [ "$current" != "$previous" ]; then
   /bin/busybox printf '''+"'"+label+'''%s\\n' "$current" > /dev/console
   previous=$current
  fi
  /bin/busybox sleep 5
 done
) &
'''


def guest_program_snapshot(program_id=None, jit_details=False):
    """Read upstream BPF program run counters; this neither loads nor executes code."""
    import ctypes as C
    import errno
    import struct
    libc = C.CDLL(None, use_errno=True)
    libc.syscall.restype = C.c_long
    # Prefix of include/uapi/linux/bpf.h bpf_prog_info through run_cnt, x86-64.
    class Info(C.Structure):
        _fields_ = [('type',C.c_uint32),('id',C.c_uint32),('unused_tag',C.c_ubyte*8),
            ('jited_len',C.c_uint32),('xlated_len',C.c_uint32),
            ('jited_insns',C.c_uint64),('xlated_insns',C.c_uint64),('load_time',C.c_uint64),
            ('uid',C.c_uint32),('nr_map_ids',C.c_uint32),('map_ids',C.c_uint64),
            ('name',C.c_char*16),('ifindex',C.c_uint32),('flags',C.c_uint32),
            ('netns_dev',C.c_uint64),('netns_ino',C.c_uint64),
            ('nr_ksyms',C.c_uint32),('nr_func_lens',C.c_uint32),
            ('ksyms',C.c_uint64),('func_lens',C.c_uint64),
            ('btf_id',C.c_uint32),('func_info_rec_size',C.c_uint32),('func_info',C.c_uint64),
            ('nr_func_info',C.c_uint32),('nr_line_info',C.c_uint32),
            ('line_info',C.c_uint64),('jited_line_info',C.c_uint64),
            ('nr_jited_line_info',C.c_uint32),('line_info_rec_size',C.c_uint32),
            ('jited_line_info_rec_size',C.c_uint32),('nr_tags',C.c_uint32),('tags',C.c_uint64),
            ('run_time_ns',C.c_uint64),('run_cnt',C.c_uint64)]
    def call(command, raw):
        return libc.syscall(321, command, C.byref(raw), C.sizeof(raw))
    records, errors, current = [], [], 0
    while True:
        cursor = C.create_string_buffer(struct.pack('III',current,0,0),12)
        if call(11,cursor) < 0:
            if C.get_errno() != errno.ENOENT:
                errors.append(dict(operation='get_next_id',errno=C.get_errno()))
            break
        current = struct.unpack_from('I',cursor.raw,4)[0]
        if program_id is not None and current!=program_id:
            continue
        request = C.create_string_buffer(struct.pack('III',current,0,0),12)
        fd = call(13,request)
        if fd < 0:
            errors.append(dict(operation='get_fd_by_id',id=current,errno=C.get_errno()))
            continue
        try:
            info = Info()
            request = C.create_string_buffer(struct.pack('IIQ',fd,C.sizeof(info),C.addressof(info)),16)
            if call(15,request) < 0:
                errors.append(dict(operation='get_info',id=current,errno=C.get_errno()))
            else:
                row=dict(id=info.id,name=info.name.decode(errors='replace'),
                    type=info.type,btf_id=info.btf_id,run_cnt=info.run_cnt,run_time_ns=info.run_time_ns)
                if jit_details:
                    addresses=(C.c_uint64*info.nr_ksyms)()
                    lengths=(C.c_uint32*info.nr_func_lens)()
                    functions=C.create_string_buffer(info.nr_func_info*info.func_info_rec_size)
                    info.ksyms=C.addressof(addresses);info.func_lens=C.addressof(lengths)
                    info.func_info=C.addressof(functions)
                    # Size discovery returns counts for unrelated optional
                    # arrays too. Request only the three buffers supplied.
                    info.jited_len=info.xlated_len=info.nr_map_ids=0
                    info.nr_line_info=info.nr_jited_line_info=info.nr_tags=0
                    if call(15,request)<0:
                        row['jit_info_error']=C.get_errno()
                    else:
                        row.update(jited_ksyms=list(addresses),jited_func_lens=list(lengths),
                            func_info=functions.raw.hex(),func_info_record_size=info.func_info_rec_size,
                            func_info_count=info.nr_func_info)
                    if info.btf_id:
                        btf_request=C.create_string_buffer(struct.pack('III',info.btf_id,0,0),12)
                        btf_fd=call(19,btf_request)
                        if btf_fd<0:row['btf_info_error']=C.get_errno()
                        else:
                            try:
                                class BTFInfo(C.Structure):
                                    _fields_=[('data',C.c_uint64),('size',C.c_uint32),('id',C.c_uint32),
                                              ('name',C.c_uint64),('name_len',C.c_uint32),('kernel',C.c_uint32)]
                                btf=BTFInfo()
                                query=C.create_string_buffer(struct.pack('IIQ',btf_fd,C.sizeof(btf),C.addressof(btf)),16)
                                if call(15,query)<0:row['btf_info_error']=C.get_errno()
                                else:
                                    data=C.create_string_buffer(btf.size);btf.data=C.addressof(data)
                                    if call(15,query)<0:row['btf_info_error']=C.get_errno()
                                    else:row['btf']=data.raw[:btf.size].hex()
                            finally:os.close(btf_fd)
                records.append(row)
        finally:
            os.close(fd)
    return dict(monotonic_ns=time.monotonic_ns(),programs=records,errors=errors,
                scope='upstream registered BPF program counters; static AOT bodies or direct calls can be absent or uncounted')


def positive_program_definitions(programs, names):
    by_name = {}
    for row in names:
        by_name.setdefault(row['program'][:15],set()).add(row['function'])
    observed, ambiguous = set(), []
    for program in programs:
        if program['run_cnt']:
            candidates = by_name.get(program['name'],set())
            if len(candidates) == 1:
                observed.update(candidates)
            else:
                ambiguous.append(dict(id=program['id'],name=program['name'],candidates=sorted(candidates)))
    return observed, ambiguous


def sample_guest_programs(definitions, stop_file, interval, output=None):
    """Keep positive named definitions as observations, never total AOT coverage."""
    names = json.loads(definitions.read_text())
    observed = set()
    import sys
    from contextlib import nullcontext
    with (gzip.open(output,'wt',compresslevel=1)if output else nullcontext(sys.stdout))as stream:
        while True:
            sample = guest_program_snapshot()
            current, ambiguous = positive_program_definitions(sample['programs'],names)
            observed.update(current)
            sample.update(positive_named_definitions_observed=sorted(observed),
                          ambiguous_positive_programs=ambiguous,total_executed_definitions=None)
            print(json.dumps(sample),file=stream,flush=True)
            if stop_file.exists():
                break
            time.sleep(interval)


def cohort_table(cohorts, output):
    """Export retained arm observations without changing timings or filtering arms."""
    from tools.common import write_csv_stream
    from concurrent.futures import ThreadPoolExecutor

    def one(item):
        cohort, path = item
        arm = path.parent
        metrics = json.loads(path.read_text())
        samples = [json.loads(line) for line in
                   (arm/'host-contention.jsonl').read_text().splitlines()]
        guest = metrics.get('guest_cpu_counters') or {}
        aggregate = guest.get('cpu') or {}
        inputs = json.loads((arm/'inputs.json').read_text())
        queues = sorted({json.dumps(row['running_queue_jobs'], sort_keys=True)
                         for row in samples if 'running_queue_jobs' in row})
        return dict(cohort=str(cohort), arm=str(arm.relative_to(cohort)),
            host_samples=metrics.get('host_samples'),
            host_window_seconds=metrics.get('host_window_seconds'),
            host_load1_max=metrics.get('host_load1_max'),
            host_vcpu_runqueue_wait_ms=metrics.get('host_vcpu_runqueue_wait_ms'),
            guest_steal_ticks=aggregate.get('steal_ticks'),
            guest_steal_fraction=aggregate.get('steal_fraction'),
            guest_cpu_counters=json.dumps(guest, sort_keys=True),
            pinning=(arm/'pinning.json').read_text().strip(),
            host_vcpu_scheduler_deltas=json.dumps(metrics.get('host_vcpu_scheduler_deltas')),
            running_queue_observations=json.dumps(queues),
            visible_process_samples=sum('visible_processes' in row for row in samples),
            input_artifacts=json.dumps(inputs['artifacts']), raw=str(arm))

    paths = [(cohort, path) for cohort in cohorts
             for path in sorted(cohort.rglob('contention.json'))]
    with ThreadPoolExecutor(max_workers=os.cpu_count()) as workers:
        rows = list(workers.map(one, paths))
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open('w', newline='') as stream:
        write_csv_stream(stream, rows, list(rows[0]) if rows else ['cohort', 'arm', 'raw'])
    return len(rows)


def host_snapshot(pinned, include_processes=False):
    """Observe visible host scheduling without reading argv or environments."""
    result = dict(wall_ns=time.time_ns(), monotonic_ns=time.monotonic_ns(),
                  loadavg=Path('/proc/loadavg').read_text().strip(),
                  cpu_stat=[line for line in Path('/proc/stat').read_text().splitlines()
                            if line.split()[0].startswith('cpu')], vcpus=[])
    try:
        result['cpu_pressure'] = Path('/proc/pressure/cpu').read_text()
    except OSError as error:
        result['cpu_pressure_error'] = str(error)
    for pin in tuple(pinned):
        row = dict(pin)
        try:
            row['schedstat'] = list(map(int, (Path('/proc')/str(pin['tid'])/'schedstat').read_text().split()))
            row['actual_host_cpus'] = sorted(os.sched_getaffinity(pin['tid']))
        except OSError as error:
            row['observation_error'] = str(error)
        result['vcpus'].append(row)
    if include_processes:
        # Only process IDs, command names and CPU use. The process namespace
        # may hide host Kata/CI guests; absence here cannot prove exclusivity.
        for key, command in (
            ('visible_processes', ['ps', '-e', '-o', 'pid,ppid,stat,comm,psr,pcpu']),
            ('running_queue_jobs', ['pueue', '-c', '/workspaces/store/queue/pueue.yml',
                                    'status', 'columns=id,status,label,start', 'status=running'])):
            try:
                observed = subprocess.run(command, capture_output=True, text=True, timeout=2)
                result[key] = dict(returncode=observed.returncode, stdout=observed.stdout,
                                   stderr=observed.stderr)
            except (OSError, subprocess.TimeoutExpired) as error:
                result[key] = dict(observation_error=str(error))
    return result


def cpu_counters(text):
    return {row[0]: list(map(int, row[1:])) for line in text.splitlines()
            if (row := line.split()) and (row[0] == 'cpu' or row[0][3:].isdigit())}


def contention_metrics(output, *, run=None):
    """Keep steal counters and vCPU runqueue delay separate from kernel time."""
    result = dict(scope='guest marker window; visible host process namespace; no outlier exclusion')
    run = output/'run' if run is None else run
    if all((run/(name+'.gz')).is_file() for name in ('contention-start.stat', 'contention-end.stat')):
        start, end = (cpu_counters(gzip.decompress((run/(name+'.gz')).read_bytes()).decode()) for name in
                      ('contention-start.stat', 'contention-end.stat'))
        rows = {}
        for cpu in start.keys() & end.keys():
            # guest/guest_nice are already included in user/nice. Linux's
            # first eight fields include steal and count each tick once.
            delta = [b-a for a, b in zip(start[cpu][:8], end[cpu][:8])]
            total = sum(delta)
            rows[cpu] = dict(delta_ticks=delta, steal_ticks=delta[7] if len(delta) > 7 else None,
                             steal_fraction=delta[7]/total if len(delta) > 7 and total > 0 else None)
        result['guest_cpu_counters'] = rows
    else:
        result['guest_cpu_counters'] = None
    path = output/'host-contention.jsonl'
    samples = [json.loads(line) for line in path.read_text().splitlines()] if path.is_file() else []
    observed = [row for row in samples if 'loadavg' in row]
    result['host_samples'] = len(observed)
    result['host_load1_max'] = max((float(row['loadavg'].split()[0]) for row in observed), default=None)
    delays = []
    if len(observed) >= 2:
        first, last = observed[0], observed[-1]
        result['host_window_seconds'] = (last['monotonic_ns']-first['monotonic_ns'])/1e9
        tids = {pin['tid'] for row in observed for pin in row['vcpus']}
        for tid in sorted(tids):
            # QEMU can exit before the final serial marker is delivered to
            # the host. Retain each thread's last readable sample and state
            # its exact covered span instead of discarding all earlier data.
            available = [(row, pin) for row in observed for pin in row['vcpus']
                         if pin['tid'] == tid and 'schedstat' in pin]
            if len(available) < 2:
                continue
            (begin, pin), (finish, final) = available[0], available[-1]
            deltas = [b-a for a, b in zip(pin['schedstat'], final['schedstat'])]
            delays.append(dict(vcpu=pin['vcpu'], tid=tid, runtime_ns=deltas[0],
                               runqueue_wait_ns=deltas[1], timeslices=deltas[2],
                               sampled_span_seconds=(finish['monotonic_ns']-begin['monotonic_ns'])/1e9,
                               first_sample_offset_seconds=(begin['monotonic_ns']-first['monotonic_ns'])/1e9,
                               last_sample_offset_seconds=(finish['monotonic_ns']-first['monotonic_ns'])/1e9,
                               final_window_sample_readable=finish is last))
    result['host_vcpu_scheduler_deltas'] = delays
    result['host_vcpu_runqueue_wait_ms'] = sum(row['runqueue_wait_ns'] for row in delays)/1e6 if delays else None
    scheduler = output/'host-scheduler.json'
    if scheduler.is_file():
        trace = json.loads(scheduler.read_text())
        result['host_scheduler_trace'] = dict(pins=trace['pins'], markers=trace['markers'],
            trace_statistics=trace['trace_statistics'], complete_intervals=len(trace['intervals']),
            clock_brackets=trace.get('clock_brackets'),
            max_off_cpu_us=max((row['off_cpu_us'] for row in trace['intervals']), default=None),
            max_runnable_wait_us=max((row['runnable_wait_us'] for row in trace['intervals']
                                     if row['runnable_wait_us'] is not None), default=None))
    return result


def observe_host(output, pinned, started, stop):
    while not started.wait(.1):
        if stop.is_set():
            return
    with (output/'host-contention.jsonl').open('w') as stream:
        index = 0
        while True:
            try:
                row = host_snapshot(pinned, include_processes=index % 5 == 0 or stop.is_set())
            except Exception as error:
                row = dict(wall_ns=time.time_ns(), observation_error=str(error))
            stream.write(json.dumps(row)+'\n');stream.flush()
            if stop.is_set():
                break
            stop.wait(1)
            index += 1


class HostSchedulingTrace:
    """Optional host event diagnostic, in one independent tracefs instance.

    Fork ancestry and KVM entry IDs identify the guest's vCPU threads even
    when tracefs and QMP expose different PID namespaces. No host root tracer
    setting, task name, affinity or scheduling policy is changed.
    """
    def __init__(self, output, cpus):
        self.output, self.cpus = Path(output), tuple(cpus)
        self.root = Path('/sys/kernel/tracing/instances/ebpfos-usecase')
        self.stop = threading.Event()
        self.error = None
        self.readers, self.fds, self.reader_errors = [], [], {}

    def _write(self, name, text):
        (self.root/name).write_text(str(text)+'\n')

    def mark(self, text):
        self._write('trace_marker', text)

    @staticmethod
    def _copy_available(fd, stream):
        while True:
            try:
                data = os.read(fd, 65536)
            except BlockingIOError:
                return
            if not data:
                return
            stream.write(data)

    def _read(self, fd, destination):
        try:
            with gzip.open(destination, 'wb', compresslevel=1) as stream:
                while True:
                    self._copy_available(fd, stream)
                    if self.stop.wait(.05):
                        self._copy_available(fd, stream)
                        return
        except Exception as error:
            self.error = repr(error)
            self.reader_errors[destination.name] = repr(error)

    def __enter__(self):
        from tools.common import file_lock
        self.lock = file_lock(Path(__file__).resolve().parents[2]/'.build/host-trace.lock')
        self.lock.__enter__()
        try:
            self.root.mkdir(exist_ok=True)
            self._write('tracing_on', 0)
            # An interrupted previous diagnostic may leave unread events.
            # Retain them before changing this instance's clock or buffer.
            previous = os.open(self.root/'trace_pipe', os.O_RDONLY | os.O_NONBLOCK)
            try:
                with gzip.open(self.output/'host-scheduler-preexisting.trace.gz', 'wb') as stream:
                    self._copy_available(previous, stream)
            finally:
                os.close(previous)
            self._write('events/enable', 0)
            self._write('current_tracer', 'nop')
            self._write('trace_options', 'context-info')
            self._write('trace_clock', 'mono')
            self._write('buffer_size_kb', 16384)
            for event, field in (('sched/sched_switch', 'common_cpu'),
                                 ('sched/sched_wakeup', 'target_cpu'),
                                 ('kvm/kvm_entry', 'common_cpu'),
                                 ('kvm/kvm_exit', 'common_cpu')):
                self._write('events/'+event+'/filter',
                            ' || '.join(f'{field} == {cpu}' for cpu in self.cpus))
            for event in ('sched/sched_switch', 'sched/sched_wakeup',
                          'sched/sched_process_fork', 'kvm/kvm_entry', 'kvm/kvm_exit'):
                self._write('events/'+event+'/enable', 1)
            self._write('events/kvm/kvm_pio/filter',
                        'port == 1016 && rw == 1 && size == 1 && count == 1')
            self._write('events/kvm/kvm_pio/enable', 1)
            parts = []
            for cpu in sorted((self.root/'per_cpu').glob('cpu*')):
                fd = os.open(cpu/'trace_pipe', os.O_RDONLY | os.O_NONBLOCK)
                self.fds.append(fd)
                destination = self.output/('host-scheduler.'+cpu.name+'.trace.gz')
                parts.append(destination.name)
                reader = threading.Thread(target=self._read, args=(fd, destination))
                self.readers.append(reader)
                reader.start()
            with gzip.open(self.output/'host-scheduler.trace-parts.json.gz', 'wt') as stream:
                json.dump(dict(paths=parts), stream)
            self._write('tracing_on', 1)
            self.mark('ebpfos_host_root')
            return self
        except Exception:
            self.__exit__(None, None, None)
            raise

    def pins(self, pinned):
        rows = [dict(pin, comm=(Path('/proc')/str(pin['tid'])/'comm').read_text().strip())
                for pin in pinned]
        (self.output/'host-scheduler-pins.json').write_text(json.dumps(rows, indent=2)+'\n')
        self.mark('ebpfos_host_pins')

    def workload_start(self):
        # Scheduler state alone misses time spent handling a VM exit while
        # the vCPU host thread remains running. Retain both sides of that
        # host phase in this optional, explicitly instrumented diagnostic.
        self.mark('ebpfos_guest_START')

    def __exit__(self, *_):
        try:
            if self.root.exists():
                self._write('tracing_on', 0)
            self.stop.set()
            for reader in self.readers:
                reader.join()
            for fd in self.fds:
                os.close(fd)
            if self.root.exists():
                with gzip.open(self.output/'host-scheduler.trace-stats.gz', 'wt') as stream:
                    for stats in sorted((self.root/'per_cpu').glob('cpu*/stats')):
                        stream.write(str(stats)+'\n'+stats.read_text())
                self._write('events/enable', 0)
            (self.output/'host-scheduler-capture.json').write_text(json.dumps(dict(
                instance=str(self.root), cpus=self.cpus, reader_error=self.error,
                reader_errors=self.reader_errors, per_cpu_buffer_kb=16384,
                scope='optional host scheduling and KVM exit/entry diagnostic; event capture adds observation overhead'),
                indent=2)+'\n')
        finally:
            self.lock.__exit__(None, None, None)


def host_scheduler_metrics(output, destination=None):
    """Retain individual off-CPU intervals, without subtracting them from latency."""
    from runtime.measure.native_trace import captured_path, events, trace_statistics
    output = Path(output)
    path = captured_path(output, 'host-scheduler')
    pins = json.loads((output/'host-scheduler-pins.json').read_text())
    root, edges, vcpu_tasks, markers, uart = None, [], {}, {}, {}
    for row in events(path, event_names={'sched_process_fork', 'kvm_entry', 'tracing_mark_write', 'print', 'kvm_pio'}):
        detail = row['detail']
        if detail == 'ebpfos_host_root':
            root = row['pid']
        elif detail in ('ebpfos_guest_START', 'ebpfos_guest_END'):
            markers[detail] = row['monotonic_ns']
        elif row['event'] == 'sched_process_fork':
            found = re.search(r'\bpid=(\d+).*\bchild_pid=(\d+)', detail)
            if found:
                edges.append(tuple(map(int, found.groups())))
        elif row['event'] == 'kvm_entry':
            found = re.search(r'\bvcpu (\d+),', detail)
            if found:
                vcpu_tasks.setdefault(int(found[1]), set()).add(row['pid'])
        elif row['event'] == 'kvm_pio':
            found = re.search(r'pio_write at 0x3f8 size 1 count 1 val 0x([0-9a-f]+)', detail)
            if found:
                uart.setdefault(row['pid'], []).append((int(found[1], 16), row))
    family = {root} if root is not None else set()
    children = {}
    for parent, child in edges:
        children.setdefault(parent, []).append(child)
    pending = list(family)
    for parent in pending:
        for child in children.get(parent, ()):
            if child not in family:
                family.add(child); pending.append(child)
    matched = []
    for pin in pins:
        candidates = sorted(vcpu_tasks.get(pin['vcpu'], set()) & family)
        matched.append(dict(pin, host_tids=candidates))
    # IDs belong to this observed launch ancestry and the current flat QEMU
    # topology. Shared names establish no identity. Missing or colliding
    # identities stay unresolved, never another guest's intervals.
    tids = {row['host_tids'][0]: row['vcpu'] for row in matched if len(row['host_tids']) == 1
            and sum(row['host_tids'][0] in other['host_tids'] for other in matched) == 1}
    start, end = (markers.get('ebpfos_guest_'+name) for name in ('START', 'END'))
    statistics = trace_statistics(path)
    brackets = uart_clock_brackets(output, family, uart, statistics)
    windows = [dict(start=start, end=end, inactive={}, intervals=[])]
    observations = {row['label']: row for row in brackets['observations'] if row['established']}
    if all(label in observations for label in ('START', 'END')):
        # START is synchronously drained before cyclictest is launched; END
        # is sent after wait(cyclictest). These host events enclose the loop
        # without using a guest/host clock interpolation or receipt polling.
        first = observations['START']['host_uart_matches'][0]['last']['monotonic_ns']
        last = observations['END']['host_uart_matches'][0]['first']['monotonic_ns']+1000
        windows.append(dict(start=first, end=last, inactive={}, intervals=[]))
    for window in windows:
        window.update(boundary_intervals=[], seen=set(), start_state=None, kvm_exit_to_entry=[])
    last_exit = {}
    kvm_observations = dict(exit_events=0, entry_events=0, unpaired_exits=0, unpaired_entries=0)
    for row in events(path, event_names={'sched_switch', 'sched_wakeup', 'kvm_exit', 'kvm_entry'}):
        now, detail = row['monotonic_ns'], row['detail']
        if row['event'] in ('kvm_exit', 'kvm_entry'):
            tid = row['pid']
            if tid not in tids:
                continue
            if row['event'] == 'kvm_exit':
                kvm_observations['exit_events'] += 1
                kvm_observations['unpaired_exits'] += tid in last_exit
                last_exit[tid] = row
            else:
                kvm_observations['entry_events'] += 1
                previous = last_exit.pop(tid, None)
                if previous is None:
                    kvm_observations['unpaired_entries'] += 1
                    continue
                for window in windows:
                    begin, finish = window['start'], window['end']
                    if begin is None or finish is None or now < begin or previous['monotonic_ns'] > finish:
                        continue
                    first, last = max(begin, previous['monotonic_ns']), min(finish, now)
                    window['kvm_exit_to_entry'].append(dict(host_tid=tid, vcpu=tids[tid],
                        exit=previous, entry=row, exit_to_entry_us=(now-previous['monotonic_ns'])/1000,
                        clipped_start_ns=first, clipped_end_ns=last,
                        window_exit_to_entry_us=(last-first)/1000,
                        crosses_start=previous['monotonic_ns'] < begin, crosses_end=now > finish))
            continue
        for window in windows:
            begin, finish = window['start'], window['end']
            if begin is None or finish is None or now > finish:
                continue
            inactive = window['inactive']
            if now >= begin and window['start_state'] is None:
                window['start_state'] = dict(
                    unobserved_host_tids=sorted(set(tids)-window['seen']),
                    off_cpu_host_tids=sorted(inactive))
            if row['event'] == 'sched_wakeup':
                found = re.search(r'\bpid=(\d+)', detail)
                if found and int(found[1]) in inactive:
                    inactive[int(found[1])].setdefault('runnable_ns', now)
            else:
                found = re.search(r'prev_pid=(\d+).*prev_state=(\S+).*next_comm=(.*?) next_pid=(\d+)', detail)
                if found is None:
                    continue
                previous, state, following_comm, following = found.groups()
                previous, following = int(previous), int(following)
                window['seen'].update(tid for tid in (previous, following) if tid in tids)
                if previous in tids:
                    inactive[previous] = dict(out_ns=now, state=state, cpu=row['cpu'],
                        following_comm=following_comm, following_pid=following)
                    if state.startswith('R'):
                        inactive[previous]['runnable_ns'] = now
                if following in inactive:
                    old = inactive.pop(following)
                    if now < begin:
                        continue
                    if old['out_ns'] < begin:
                        window['boundary_intervals'].append(host_boundary_interval(
                            following, tids[following], old, begin, finish, now, row['cpu']))
                    else:
                        window['intervals'].append(dict(vcpu=tids[following], host_tid=following, **old,
                            in_ns=now, in_cpu=row['cpu'], off_cpu_us=(now-old['out_ns'])/1000,
                            runnable_wait_us=(now-old['runnable_ns'])/1000 if 'runnable_ns' in old else None))
    for window in windows:
        if window['start'] is None or window['end'] is None:
            continue
        for tid, old in window['inactive'].items():
            window['boundary_intervals'].append(host_boundary_interval(
                tid, tids[tid], old, window['start'], window['end']))
        # Preserve the original complete/incomplete episode population.
        # A pre-window switch-out now has its own explicit boundary record.
        window['inactive'] = {tid: old for tid,old in window['inactive'].items()
                              if old['out_ns'] >= window['start']}
    inactive, intervals = windows[0]['inactive'], windows[0]['intervals']
    result = dict(root_host_tid=root, pins=matched, markers=markers,
        trace_statistics=statistics, retained_events_lossless=trace_lossless(statistics), intervals=intervals,
        incomplete_intervals=[dict(host_tid=tid, **row) for tid,row in inactive.items()],
        scope='complete host switch-out/in intervals within host receipt markers; guest epochs are separate; no causal subtraction')
    result['clock_brackets'] = brackets
    result['kvm_observations'] = dict(**kvm_observations, pending_exits=list(last_exit.values()),
        retained_events_lossless=trace_lossless(statistics), capture_present=bool(kvm_observations['exit_events']),
        scope='matched host tracepoint exit-to-next-entry phases; includes host scheduling; loss or absent counters leaves candidates; absent exit capture is not zero delay')
    result['kvm_exit_to_entry'] = windows[0]['kvm_exit_to_entry']
    result['window_boundaries'] = dict(start_state=windows[0]['start_state'],
        intervals=windows[0]['boundary_intervals'],
        scope='observed episodes crossing receipt-window boundaries; durations clipped to the window; unknown starting state stays explicit')
    if len(windows) == 2:
        window = windows[1]
        result['cyclic_window'] = dict(start_ns=window['start'], end_ns=window['end'],
            intervals=window['intervals'],
            start_state=window['start_state'], boundary_intervals=window['boundary_intervals'],
            kvm_exit_to_entry=window['kvm_exit_to_entry'],
            incomplete_intervals=[dict(host_tid=tid, **row) for tid,row in window['inactive'].items()],
            scope='host UART transmissions enclosing cyclictest; includes launch/retirement margins; independent of receipt polling and clock interpolation')
    Path(destination or output/'host-scheduler.json').write_text(json.dumps(result, indent=2)+'\n')
    return result


def host_boundary_interval(tid, vcpu, old, begin, finish, resumed=None, cpu=None):
    """Retain observed off-CPU episodes at a reporting boundary separately."""
    stop = finish if resumed is None else resumed
    start = max(begin, old['out_ns'])
    return dict(host_tid=tid, vcpu=vcpu, **old, in_ns=resumed, in_cpu=cpu,
        clipped_start_ns=start, clipped_end_ns=stop,
        crosses_start=old['out_ns'] < begin, crosses_end=resumed is None,
        window_off_cpu_us=(stop-start)/1000,
        window_runnable_wait_us=max(0, stop-max(start, old['runnable_ns']))/1000
            if 'runnable_ns' in old else None)


def uart_clock_brackets(output, family, uart, statistics):
    """Bound local epoch offsets at observed UART writes, without drift assumptions."""
    rows = []
    lossless = trace_lossless(statistics)
    for label in ('START', 'END'):
        receipt = output/'run'/('clock-'+label+'.txt.gz')
        status = output/'run'/('clock-'+label+'.rc.gz')
        if not receipt.is_file() or not status.is_file():
            continue
        text = gzip.decompress(receipt.read_bytes()).decode()
        rc = gzip.decompress(status.read_bytes()).decode().strip()
        fields = dict(re.findall(r'(\w+)=(-?\d+)', text))
        before, after = (int(fields.get(key, 0)) for key in ('guest_before_ns', 'guest_after_ns'))
        marker = ('EBPFOS_CLOCK_'+label).encode()
        matches = []
        # UART interrupts can finish one write on another vCPU. Keep the
        # launch-family boundary, but merge bytes across all its host TIDs.
        records = sorted((record for tid, items in uart.items() if tid in family
                          for record in items), key=lambda item: item[1]['monotonic_ns'])
        data = bytes(value for value, _ in records)
        cursor = 0
        while (offset := data.find(marker, cursor)) >= 0:
            first, last = records[offset][1], records[offset+len(marker)-1][1]
            matches.append(dict(host_tids=sorted({row['pid'] for _,row in records[offset:offset+len(marker)]}),
                                first=first, last=last))
            cursor = offset+len(marker)
        transmitted = all(fields.get(key) == '0' for key in
                          ('initial_drain', 'write', 'final_drain', 'clock_begin', 'clock_end'))
        established = transmitted and before <= after and before > 0 and lossless and len(matches) == 1
        bracket = dict(label=label, guest_status=rc, guest_before_ns=before,
                       guest_after_ns=after, guest_annotation_status={key: fields.get(key) for key in ('before','after')},
                       host_uart_matches=matches, established=established)
        if established:
            first = matches[0]['first']['monotonic_ns']
            # The host trace prints six decimal digits, truncating within 1us.
            # Only the first byte's local epoch difference is bounded. Do not
            # intersect different bytes or interpolate across the workload.
            bracket.update(host_minus_guest_lower_ns=first-after,
                           host_minus_guest_upper_ns=first+1000-before,
                           uncertainty_ns=after-before+1000)
        rows.append(bracket)
    return dict(observations=rows,
        scope='local host-minus-guest offset at the first UART byte; no constant-offset, drift, interpolation or latency-subtraction claim')


class PerfGuestTrace:
    """Optional guest-kernel PMU observer, attached to this guest's vCPU TIDs."""
    def __init__(self,output,perf,library_path=None,mode='cycles'):
        self.output,self.perf=Path(output),Path(perf)
        self.mode=mode
        self.environment=dict(os.environ)
        if library_path:self.environment['LD_LIBRARY_PATH']=str(library_path)
        self.process=None;self.records={};self.streams=[]

    def start(self,pins):
        self.records['start_monotonic_ns']=time.monotonic_ns()
        command=[str(self.perf),'kvm','record','--no-buildid','-e','cycles:Gk','-F','99',
                 '-t',','.join(str(pin['tid']) for pin in pins),'-o',str(self.output/'guest-perf.data')]
        if self.mode=='exits':command[5:8]=['kvm:kvm_exit','-c','100']
        self.records.update(command=command,pins=pins)
        self.streams=[(self.output/('guest-perf.'+name)).open('w') for name in ('stdout','stderr')]
        try:
            self.process=subprocess.Popen(command,stdout=self.streams[0],stderr=self.streams[1],env=self.environment)
        except OSError as error:self.records['error']=str(error)

    def stop(self):
        if 'end_monotonic_ns' in self.records:return
        if not self.records:return
        import signal
        self.records['end_monotonic_ns']=time.monotonic_ns()
        if self.process:
            if self.process.poll() is None:self.process.send_signal(signal.SIGINT)
            try:self.records['returncode']=self.process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                self.process.terminate();self.records['returncode']=self.process.wait()
        for stream in self.streams:stream.close()
        (self.output/'guest-perf-recording.json').write_text(json.dumps(self.records,indent=2)+'\n')

    def report(self,image,kallsyms):
        import bisect
        from collections import Counter
        from tools.aot.elf import ELF
        self.stop()
        record=dict(self.records,frequency_hz=99 if self.mode=='cycles' else None,
            exit_sample_period=100 if self.mode=='exits' else None,image=str(image),
            scope='Observed guest-kernel function definitions are a sampling lower bound; no timing correction')
        data=self.output/'guest-perf.data'
        if data.exists():
            result=subprocess.run([str(self.perf),'script','-i',str(data),'-F','trace' if self.mode=='exits' else 'ip,misc'],
                capture_output=True,text=True,env=self.environment)
            (self.output/'guest-perf-script.stderr').write_text(result.stderr)
            listing=self.output/'guest-perf-ips.txt.gz'
            if listing.exists():listing.rename(listing.with_name('guest-perf-ips-before-'+str(time.time_ns())+'.txt.gz'))
            with gzip.open(listing,'wt') as stream:stream.write(result.stdout)
            record['script_returncode']=result.returncode
            samples=[line.split() for line in result.stdout.splitlines() if len(line.split())==2]
            modes=Counter(fields[0]for fields in samples)
            ips=Counter(int(fields[-1],16) for fields in samples
                        if 'G' in fields[0] and 'g' not in fields[0] and re.fullmatch(r'[0-9a-fA-F]+',fields[-1]))
            if self.mode=='exits':
                ips=Counter(int(value,16)for value in re.findall(r'\brip 0x([0-9a-fA-F]+)',result.stdout))
                modes=Counter(guest_rip_tracepoint=sum(ips.values()))
            record['sample_modes']=dict(modes)
            elf=ELF(image,relocatable=False,load_data=False)
            symbols=[(s[4],s[5],elf.symbol_name(s)) for s in elf.symbols if s[1]&15==2 and s[5]]
            image_start=next((s[4] for s in elf.symbols if elf.symbol_name(s)=='_stext'),None)
            guest_start=None
            for line in (kallsyms or '').splitlines():
                fields=line.split()
                if len(fields)>=3 and fields[2]=='_stext':guest_start=int(fields[0],16);break
            record.update(samples=sum(ips.values()),guest_stext=guest_start,image_stext=image_start)
            if ips and guest_start and image_start and result.returncode==0:
                slide=guest_start-image_start;groups={}
                for address,size,name in symbols:
                    group=groups.setdefault(address,dict(size=size,names=[]));group['names'].append(name)
                    group['size']=max(size,group['size'])
                starts=sorted(groups);counts=Counter();outside=0
                for ip,count in ips.items():
                    address=ip-slide;index=bisect.bisect_right(starts,address)-1
                    if index>=0 and address<starts[index]+groups[starts[index]]['size']:counts[starts[index]]+=count
                    else:outside+=count
                rows=[dict(address=hex(address),bytes=groups[address]['size'],
                      symbols=';'.join(sorted(set(groups[address]['names']))),samples=count)
                      for address,count in sorted(counts.items())]
                from tools.common import write_csv
                write_csv(self.output/'guest-executed-functions.csv',rows,
                          fields=['address','bytes','symbols','samples'])
                record.update(slide=slide,observed_definition_addresses=len(rows),unmapped_samples=outside,
                    alias_policy='one start address per definition; every ELF alias retained in its row')
            else:record['mapping_status']='guest-kernel samples or guest/image _stext correspondence unavailable; definition count unknown'
        (self.output/'guest-perf.json').write_text(json.dumps(record,indent=2)+'\n')
        return record


def perf_kvm_probe(perf,output,library_path=None,*,dry_run=False):
    """Record actual host PMU access before attempting guest-IP sampling."""
    commands=[[str(perf),'--version'],
        [str(perf),'stat','-e','cycles:Gk','--','true'],
        [str(perf),'kvm','record','--no-buildid','-e','cycles:Gk','-F','99',
         '-o',str(output/'probe.data'),'--','true']]
    result=dict(commands=commands,sample_frequency_hz=99,guest=False,
        scope='Host PMU/permission diagnostic only; no guest execution counts')
    if dry_run:return result
    output.mkdir(parents=True,exist_ok=True)
    environment=dict(os.environ)
    if library_path:environment['LD_LIBRARY_PATH']=str(library_path)
    records=[]
    for index,command in enumerate(commands):
        completed=subprocess.run(command,capture_output=True,text=True,env=environment)
        (output/(str(index)+'.stdout')).write_text(completed.stdout)
        (output/(str(index)+'.stderr')).write_text(completed.stderr)
        records.append(dict(command=command,returncode=completed.returncode))
    result['receipts']=records
    (output/'result.json').write_text(json.dumps(result,indent=2)+'\n')
    return result


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description='Export retained per-arm contention observations')
    parser.add_argument('--cohort', type=Path, action='append')
    parser.add_argument('--output', type=Path)
    parser.add_argument('--guest-bpf-stats', action='store_true')
    parser.add_argument('--guest-loader-capture',action='store_true')
    parser.add_argument('--moment',choices=('before','live','rollback'))
    parser.add_argument('--bpftool',type=Path,default=Path('/usr/local/bin/bpftool'))
    parser.add_argument('--transaction',type=Path)
    parser.add_argument('--capture-jit-program',action='append',default=[])
    parser.add_argument('--capture-work-function',action='append',default=[])
    parser.add_argument('--capture-release-trace-offset',type=int)
    parser.add_argument('--capture-callback-work-offset',type=int)
    parser.add_argument('--capture-callback-function-offset',type=int)
    parser.add_argument('--capture-callback-object-offsets',type=json.loads)
    parser.add_argument('--guest-jit-details',action='store_true')
    parser.add_argument('--program-id',type=int)
    parser.add_argument('--function-type-id',type=int)
    parser.add_argument('--jit-name')
    parser.add_argument('--definitions', type=Path)
    parser.add_argument('--stop-file', type=Path)
    parser.add_argument('--interval', type=float, default=1)
    parser.add_argument('--perf-probe',type=Path)
    parser.add_argument('--perf-library-path',type=Path)
    parser.add_argument('--perf-report',action='store_true')
    parser.add_argument('--perf-image',type=Path)
    parser.add_argument('--perf-guest-mode',choices=('cycles','exits'),default='cycles')
    parser.add_argument('--dry-run',action='store_true')
    args = parser.parse_args()
    if args.guest_loader_capture:
        if args.dry_run:print(json.dumps(dict(moment=args.moment,report_only=True,guest_reads=False)))
        else:print(json.dumps(guest_loader_capture(args.output,args.moment,args.bpftool,args.transaction,
            jit_programs=args.capture_jit_program,release_trace_offset=args.capture_release_trace_offset,
            work_functions=args.capture_work_function,
            callback_offsets=dict(work=args.capture_callback_work_offset,function=args.capture_callback_function_offset,
                **(args.capture_callback_object_offsets or {}))
                if args.capture_callback_work_offset is not None else None)))
    elif args.perf_report:
        if args.dry_run:print(json.dumps(dict(report_only=True,guest=False,output=str(args.output))))
        else:
            observer=PerfGuestTrace(args.output,args.perf_probe,args.perf_library_path,args.perf_guest_mode)
            recording=args.output/'guest-perf-recording.json'
            if recording.exists():observer.records=json.loads(recording.read_text())
            kallsyms=args.output/'run/perf-kallsyms.gz'
            print(json.dumps(observer.report(args.perf_image,gzip.decompress(kallsyms.read_bytes()).decode())))
    elif args.perf_probe:
        print(json.dumps(perf_kvm_probe(args.perf_probe,args.output,args.perf_library_path,dry_run=args.dry_run)))
    elif args.guest_jit_details:
        result=guest_program_snapshot(args.program_id,jit_details=True)
        if args.output:args.output.write_text(json.dumps(result)+'\n')
        if args.function_type_id is None:print(json.dumps(result))
        else:
            import struct
            for row in result['programs']:
                info=bytes.fromhex(row.get('func_info',''))
                for index,(address,length) in enumerate(zip(row.get('jited_ksyms',()),row.get('jited_func_lens',()))):
                    _,type_id=struct.unpack_from('<II',info,index*row['func_info_record_size'])
                    if type_id==args.function_type_id:
                        print('jit',args.jit_name,row['id'],format(address,'x'),length,'btf_function',0,sep='\t')
    elif args.guest_bpf_stats:
        sample_guest_programs(args.definitions,args.stop_file,args.interval,args.output)
    else:
        print(json.dumps(dict(rows=cohort_table(args.cohort, args.output),
                              output=str(args.output), scope='retained observations; no timing correction or outlier exclusion')))

