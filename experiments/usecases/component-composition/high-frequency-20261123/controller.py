"""Guest-only policy cycling, using the frozen library's existing kernel-rule API.

A/B are loaded once by image-link in two disjoint staging cgroups. This
controller reopens their existing IDs and cycles one two-version scoped rule.
No C compilation, program rewriting or product loader changes occur here.
"""
import argparse
import ctypes as C
import json
import os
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


def run(args):
    lib=C.CDLL(str(args.library),use_errno=True)
    lib.btf__load_vmlinux_btf.restype=C.c_void_p
    lib.libbpf_get_error.argtypes=[C.c_void_p];lib.libbpf_get_error.restype=C.c_long
    lib.btf__find_by_name_kind.argtypes=[C.c_void_p,C.c_char_p,C.c_uint32]
    lib.btf__free.argtypes=[C.c_void_p]
    lib.bpf_prog_get_fd_by_id.argtypes=[C.c_uint32]
    lib.rt_cgroup_rule_program.argtypes=[C.c_int,C.c_uint32,C.c_void_p,C.c_uint32]
    lib.rt_kernel_rule_link.argtypes=[C.c_int,C.POINTER(Version),C.c_uint32,C.c_int]
    lib.rt_kernel_rule_update.argtypes=[C.c_int,C.c_int,C.c_int]
    lib.rt_component_link_detach.argtypes=[C.c_int]
    types=lib.btf__load_vmlinux_btf()
    checked(lib.libbpf_get_error(types),'target BTF')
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
        parser.add_argument('--'+name,type=Path,required=True)
    parser.add_argument('--marker',type=Path,default=Path('/sys/kernel/tracing/trace_marker'))
    parser.add_argument('--cycles',type=int,default=2000)
    parser.add_argument('--hold-ms',type=float,default=20)
    parser.add_argument('--fixed-seconds',type=float,default=80)
    parser.add_argument('--dry-run',action='store_true')
    args=parser.parse_args()
    if args.cycles<0 or args.hold_ms<0 or args.fixed_seconds<0:parser.error('nonnegative cycles/hold/control duration required')
    if args.dry_run:
        print(json.dumps(dict(cycles=args.cycles,transitions=2*args.cycles,version_record_bytes=C.sizeof(Version),
            function_record_bytes=C.sizeof(Function),build=False,guest_syscalls=False)))
    else:print(json.dumps(run(args)))


if __name__=='__main__':main()
