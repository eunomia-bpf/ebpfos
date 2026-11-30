"""Finite request-selection witness beside the unchanged real applications.

Uses the existing request-rule ABI, existing component producer, retained
libcomponent and installed liburing FFI. These are correctness observations;
there is no request timing loop or performance score.
"""
import argparse
import ctypes as C
import json
import os
from pathlib import Path
import struct
import sys
import http.client
import threading
import time
from concurrent.futures import ThreadPoolExecutor


def move_task(pid,path):
    before=time.monotonic_ns();fd=os.open(path,os.O_WRONLY)
    try:
        writing=time.monotonic_ns();os.write(fd,(str(pid)+'\n').encode());written=time.monotonic_ns()
    finally:os.close(fd)
    return time.monotonic_ns()-before,written-writing


def move_group(source,destination,out):
    """Activate a prepared binding for the current processes and descendants."""
    started=time.monotonic_ns();rows=[]
    try:
        while True:
            pids=Path(source,'cgroup.procs').read_text().split()
            if not pids:break
            for pid in pids:
                try:
                    elapsed,write=move_task(int(pid),str(Path(destination,'cgroup.procs')))
                    rows.append(dict(pid=int(pid),wall_ns=elapsed,write_ns=write))
                except ProcessLookupError:
                    rows.append(dict(pid=int(pid),exited=True))
    finally:
        Path(out).write_text(json.dumps(dict(source=source,destination=destination,
            wall_ns=time.monotonic_ns()-started,moves=rows))+'\n')


def http_requests(phase, seconds=30, move=False, only=None, count=None):
    """Real nginx requests; lease each serving worker across its request."""
    selected=Path('/tmp/nginx/html/selected.dat').read_bytes()
    other=Path('/tmp/nginx/html/other.dat').read_bytes()
    locks={};guard=threading.Lock();write_lock=threading.Lock()
    started=time.monotonic_ns();deadline=started+int(seconds*1e9)
    destination=Path('/output/request-'+phase+'.jsonl')
    stream=destination.open('a');failures=[]
    def move_thread(pid,group):
        return move_task(pid,'/sys/fs/cgroup/requests/'+group+'/cgroup.threads')
    def worker(index):
        connections=[http.client.HTTPConnection('127.0.0.1',8080,timeout=20) for _ in range(8)]
        pids={};serial=0;rows=[]
        try:
            while (serial<(count or 0)) if count is not None else time.monotonic_ns()<deadline:
                slot=serial%len(connections);connection=connections[slot]
                if connection.sock is None:
                    connection.request('GET','/identity')
                    response=connection.getresponse();response.read()
                    pids[slot]=int(response.getheader('X-Worker'))
                pid=pids[slot]
                with guard:lock=locks.setdefault(pid,threading.Lock())
                chosen=(serial+index)%2==0 if only is None else only=='selected'
                path='/selected.dat' if chosen else '/other.dat'
                before=time.monotonic_ns();incoming=outgoing=(0,0)
                with lock:
                    acquired=time.monotonic_ns()
                    try:
                        if move and chosen:incoming=move_thread(pid,'selected')
                        begin=time.monotonic_ns();connection.request('GET',path)
                        response=connection.getresponse();body=response.read();finished=time.monotonic_ns()
                        actual=int(response.getheader('X-Worker'))
                        okay=response.status==200 and body==(selected if chosen else other) and actual==pid
                    finally:
                        if move and chosen:outgoing=move_thread(pid,'base')
                row=dict(phase=phase,client=index,serial=serial,worker=pid,selected=chosen,
                    bytes=len(body),byte_match=okay,http_ns=finished-begin,
                    request_ns=time.monotonic_ns()-before,queue_ns=acquired-before,
                    move_in_ns=incoming[0],move_out_ns=outgoing[0],
                    move_write_ns=incoming[1]+outgoing[1])
                with write_lock:stream.write(json.dumps(row)+'\n')
                if not okay:failures.append(row)
                serial+=1
        finally:
            for connection in connections:connection.close()
    try:
        with ThreadPoolExecutor(max_workers=4) as pool:list(pool.map(worker,range(4)))
    finally:stream.close()
    result=dict(phase=phase,seconds=(time.monotonic_ns()-started)/1e9,
        workers=sorted(locks),errors=len(failures),request_log=str(destination))
    Path('/output/request-'+phase+'.json').write_text(json.dumps(result)+'\n')
    if failures:raise RuntimeError('HTTP worker/byte mismatch')
    print(json.dumps(result))


def prepare(tree, out):
    root = Path(__file__).resolve().parents[3]
    sys.path.insert(0, str(root))
    from importlib import import_module
    from runtime.link.source_proposal import original_facts, prepare as proposal
    from tools.aot.bind_koperations import TargetBindings, prepare as bind
    from tools.aot.tasks import struct_members
    scan = import_module('experiments.usecases.component-composition.alternate').scan
    out.mkdir(parents=True, exist_ok=True)
    path = 'fs/overlayfs/file.c'
    original = (tree/'kernel'/path).read_text()
    _, begin, end = next(span for span in scan(original) if span[0] == 'ovl_fsync')
    brace = original.index('{', begin, end)
    source = out/'source'/path
    source.parent.mkdir(parents=True, exist_ok=True)
    source.write_text(original[:brace]+'{ return -EAGAIN; }'+original[end:])
    baseline = next(e for e in json.loads((tree/'inputs/prepared/entries.json').read_text())
                    if e.get('target') == 'ovl_fsync')
    codegen = tree/'compiler/bpf-codegen'
    facts = original_facts([baseline], codegen, out/'baseline-facts')
    entries = proposal(tree, Path('fs/overlayfs/.file.o.cmd'), ['ovl_fsync'], out/'component',
        source=source, codegen_options=('--source-invariants-from='+str(facts),))
    for image in ('native', 'aot'):
        folder = out/image
        resolver = TargetBindings(tree/('inputs/'+image+'.vmlinux'),
            census=tree/'compiler/census-unit', ids=tree/'compiler/koperation-ids')
        bind(entries, resolver, folder, codegen=codegen, original_entries=[baseline], bind_pools=True)
        entry = json.loads((folder/'entries.json').read_text())[0]
        layout = folder/'request-layout.json'
        layout.write_text(json.dumps(dict(program=entry['program'], target='ovl_fsync',
            offsets=struct_members(tree/('inputs/'+image+'.vmlinux'),
                {'bpf_kernel_rule_ctx':['process','file_descriptor','binding']})))+'\n')
        (folder/'request-files.json').write_text(json.dumps({
            'request-component.o':entry['object'], 'request-layout.json':str(layout),
            'request-choices.py':str(Path(__file__).resolve())}, indent=2)+'\n')
    print(json.dumps(dict(component='historical return-EAGAIN correctness witness',
        image_build=False, output=str(out))))


def observe():
    lib = C.CDLL('/usr/local/lib/libcomponent.so', use_errno=True)
    uring = C.CDLL('/usr/lib/x86_64-linux-gnu/liburing-ffi.so.2', use_errno=True)
    pointer = C.c_void_p
    def api(library, name, result, args):
        function = getattr(library, name)
        function.restype, function.argtypes = result, args
        return function
    def check(value, operation):
        if value < 0:
            raise OSError(C.get_errno() if value == -1 else -value, operation)
        return value
    open_version = api(lib,'rt_component_version_open',C.c_int,
        [C.c_char_p,C.POINTER(C.c_char_p),C.c_size_t,C.POINTER(C.c_char_p),C.c_size_t,C.POINTER(pointer)])
    load_version = api(lib,'rt_component_version_load',C.c_int,[pointer,C.c_char_p,C.c_char_p])
    version_program = api(lib,'rt_component_version_program',C.c_int,[pointer,C.c_size_t])
    close_version = api(lib,'rt_component_version_close',None,[pointer])
    rule_load = api(lib,'rt_kernel_rule_load',C.c_int,[pointer,C.c_uint32,pointer,C.c_uint32,C.c_char_p])
    rule_link = api(lib,'rt_kernel_rule_link',C.c_int,[C.c_int,pointer,C.c_uint32,C.c_int])
    rule_update = api(lib,'rt_kernel_rule_update',C.c_int,[C.c_int,C.c_int,C.c_int])
    detach = api(lib,'bpf_link_detach',C.c_int,[C.c_int])
    btf_load = api(lib,'btf__load_vmlinux_btf',pointer,[])
    btf_find = api(lib,'btf__find_by_name_kind',C.c_int,[pointer,C.c_char_p,C.c_uint32])
    queue_init = api(uring,'io_uring_queue_init',C.c_int,[C.c_uint,pointer,C.c_uint])
    queue_exit = api(uring,'io_uring_queue_exit',None,[pointer])
    get_sqe = api(uring,'io_uring_get_sqe',pointer,[pointer])
    prep_fsync = api(uring,'io_uring_prep_fsync',None,[pointer,C.c_int,C.c_uint])
    submit = api(uring,'io_uring_submit',C.c_int,[pointer])
    wait_cqe = api(uring,'io_uring_wait_cqe',C.c_int,[pointer,C.POINTER(pointer)])
    seen = api(uring,'io_uring_cqe_seen',None,[pointer,pointer])
    layout = json.loads(Path('/request-layout.json').read_text())
    names = (C.c_char_p*1)(layout['program'].encode())
    handle = pointer()
    check(open_version(b'/request-component.o',names,1,names,1,C.byref(handle)), 'component open')
    check(load_version(handle,b'/output/request-body',None), 'component load')
    body = check(version_program(handle,0),'component program')
    types = btf_load()
    target = check(btf_find(types,b'ovl_fsync',12),'target BTF')
    class Function(C.Structure):
        _fields_=[('btf_obj_fd',C.c_uint32),('btf_id',C.c_uint32),('prog_fd',C.c_uint32)]
    class Version(C.Structure):
        _fields_=[('operations_count',C.c_uint32),('reserved',C.c_uint32),('operations_fds',C.c_uint64),
            ('function_count',C.c_uint32),('function_flags',C.c_uint32),
            ('function_btf_ids',C.c_uint64),('function_prog_fds',C.c_uint64)]
    fn = Function(0,target,body)
    version = Version(0,0,0,1,0,C.addressof(fn),0)
    first = os.open('/tmp/request/merged/shared',os.O_RDONLY)
    second = os.open('/tmp/request/merged/shared',os.O_RDONLY)
    offsets = layout['offsets']
    def instruction(code,dst=0,src=0,off=0,imm=0):
        return struct.pack('<BBhi',code,dst|(src<<4),off,imm)
    def rule(selection):
        insns=b''.join([instruction(0xb7),
            instruction(0x79,2,1,offsets['bpf_kernel_rule_ctx.process']),
            instruction(0x55,2,off=8,imm=os.getpid()),
            instruction(0x79,2,1,offsets['bpf_kernel_rule_ctx.file_descriptor']),
            instruction(0x18,3,imm=first),instruction(0),
            instruction(0x5d,2,3,4),
            instruction(0x79,2,1,offsets['bpf_kernel_rule_ctx.binding']),
            instruction(0x57,2,imm=1),instruction(0x15,2,off=1),
            instruction(0xb7,imm=selection),instruction(0x95)])
        buffer=C.create_string_buffer(insns); log=C.create_string_buffer(65536)
        fd=rule_load(buffer,len(insns)//8,log,len(log),b'file_request')
        Path('/output/request-rule-'+str(selection)+'.log').write_bytes(log.value)
        return check(fd,'request rule load')
    chosen, empty = rule(1), rule(0)
    rows=[]
    def requests(label,fd,selected,async_work=False):
        ring=C.create_string_buffer(8192)
        check(queue_init(8,ring,0),'ring init')
        try:
            for key in range(8):
                sqe=get_sqe(ring)
                if not sqe: raise RuntimeError('SQE unavailable')
                prep_fsync(sqe,fd,0)
                C.c_uint64.from_address(sqe+32).value=key
                if async_work: C.c_uint8.from_address(sqe+1).value |= 16
            if check(submit(ring),'submit') != 8: raise RuntimeError('partial submit')
            results=[]
            for _ in range(8):
                cqe=pointer();check(wait_cqe(ring,C.byref(cqe)),'wait completion')
                key,result,flags=struct.unpack('<QiI',C.string_at(cqe,16))
                results.append(key)
                expected=-11 if selected and key&1 else 0
                rows.append(dict(phase=label,process=os.getpid(),fd=fd,request=key,
                    async_work=async_work,result=result,expected=expected,match=result==expected,flags=flags))
                seen(ring,cqe)
            if sorted(results)!=list(range(8)): raise RuntimeError('completion identity mismatch')
        finally: queue_exit(ring)
    link=None
    try:
        requests('before',first,False)
        link=check(rule_link(chosen,C.byref(version),1,0),'request link')
        requests('selected',first,True)
        requests('other-fd',second,False)
        requests('forced-async',first,True,True)
        child=os.fork()
        if child==0:
            rows.clear()
            try:
                requests('other-process-inherited',first,False)
                Path('/output/request-child.json').write_text(json.dumps(rows)+'\n')
                os._exit(0)
            except BaseException: os._exit(1)
        if os.waitpid(child,0)[1] != 0: raise RuntimeError('child witness failed')
        rows.extend(json.loads(Path('/output/request-child.json').read_text()))
        check(rule_update(link,empty,chosen),'rollback')
        requests('rollback',first,False)
        check(rule_update(link,chosen,empty),'reselect')
        requests('reselected',first,True)
        check(detach(link),'detach')
        requests('detached',first,False)
    finally:
        Path('/output/request-choices.json').write_text(json.dumps(rows,indent=2)+'\n')
        if link is not None: os.close(link)
        os.close(chosen);os.close(empty);os.close(first);os.close(second);close_version(handle)
    if any(not row['match'] for row in rows): raise RuntimeError('request selection differs')
    print(json.dumps(dict(requests=len(rows),mismatches=0,selected=sum(r['result']==-11 for r in rows))))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tree',type=Path)
    parser.add_argument('--out',type=Path)
    parser.add_argument('--dry-run',action='store_true')
    parser.add_argument('--http',action='store_true')
    parser.add_argument('--phase',default='baseline')
    parser.add_argument('--seconds',type=int,default=30)
    parser.add_argument('--move',action='store_true')
    parser.add_argument('--only',choices=('selected','other'))
    parser.add_argument('--count',type=int)
    parser.add_argument('--move-group',nargs=2,metavar=('SOURCE','DESTINATION'))
    args=parser.parse_args()
    if args.dry_run: print(json.dumps(dict(guest=False,image_build=False,component_compile=True)))
    elif args.move_group:move_group(*args.move_group,args.out)
    elif args.http:http_requests(args.phase,args.seconds,args.move,args.only,args.count)
    elif args.tree: prepare(args.tree,args.out)
    else: observe()
