"""Replay prepared census BPF_PROG_LOAD inputs with ctypes and verbose logs.

The unchanged exporter prepares relocations, maps and BTF. At syscall entry
its buffers are read while stopped; pidfd_getfd retains the same kernel
objects. A separate Python child calls bpf(2) with that input. Neither the
exporter's memory/registers nor its own normal load is changed. No program
is attached or executed by this measurement.
"""
import argparse
import ctypes as C
import errno
import json
import os
from pathlib import Path
import re
import resource
import signal
import struct

# FIXED=8, KERNEL=16. LEVEL2 also prevents successful logs being popped.
VERBOSE_FIXED_STATS = 1 | 2 | 4 | 8


class Load(C.Structure):
    _fields_ = [('prog_type',C.c_uint32),('insn_cnt',C.c_uint32),
        ('insns',C.c_uint64),('license',C.c_uint64),('log_level',C.c_uint32),
        ('log_size',C.c_uint32),('log_buf',C.c_uint64),('kern_version',C.c_uint32),
        ('prog_flags',C.c_uint32),('prog_name',C.c_char*16),('prog_ifindex',C.c_uint32),
        ('expected_attach_type',C.c_uint32),('prog_btf_fd',C.c_uint32),
        ('func_info_rec_size',C.c_uint32),('func_info',C.c_uint64),
        ('func_info_cnt',C.c_uint32),('line_info_rec_size',C.c_uint32),
        ('line_info',C.c_uint64),('line_info_cnt',C.c_uint32),('attach_btf_id',C.c_uint32),
        ('attach_btf_obj_fd',C.c_uint32),('core_relo_cnt',C.c_uint32),
        ('fd_array',C.c_uint64),('core_relos',C.c_uint64),('core_relo_rec_size',C.c_uint32),
        ('log_true_size',C.c_uint32),('prog_token_fd',C.c_int32),('fd_array_cnt',C.c_uint32),
        ('signature',C.c_uint64),('signature_size',C.c_uint32),('keyring_id',C.c_int32),
        ('ebpfos_field_accesses',C.c_uint64),('ebpfos_field_access_cnt',C.c_uint32),
        ('trusted_stack_sizes',C.c_uint64),('trusted_stack_size_cnt',C.c_uint32),
        ('native_seqs',C.c_uint64),('native_seqs_size',C.c_uint32)]


class IOVec(C.Structure):
    _fields_ = [('base',C.c_void_p),('size',C.c_size_t)]


def library():
    lib = C.CDLL(None, use_errno=True)
    lib.syscall.restype = lib.ptrace.restype = lib.process_vm_readv.restype = C.c_long
    return lib


def remote_read(lib, pid, address, size):
    if not size:
        return b''
    data = C.create_string_buffer(size)
    local, remote = IOVec(C.addressof(data),size), IOVec(address,size)
    result = lib.process_vm_readv(pid,C.byref(local),1,C.byref(remote),1,0)
    if result < 0:
        # Small retained kernels may omit CROSS_MEMORY_ATTACH. proc mem is
        # another read of these explicit syscall buffers under the same trace.
        descriptor = os.open('/proc/%d/mem' % pid,os.O_RDONLY)
        try:
            copied = os.pread(descriptor,size,address)
        finally:
            os.close(descriptor)
        if len(copied) != size:
            raise OSError(errno.EIO,'short proc syscall-input read')
        return copied
    if result != size:
        raise OSError(errno.EIO,'short syscall-input read: %d/%d' % (result,size))
    return data.raw


def remote_string(lib, pid, address):
    data = bytearray()
    while True:
        # Never cross a page boundary merely to read a short license/path.
        length = min(4096-(address % 4096),256)
        block = remote_read(lib,pid,address,length)
        end = block.find(b'\0')
        data.extend(block if end < 0 else block[:end])
        if end >= 0:
            return bytes(data)
        address += length


def copy_load(raw, read, duplicate):
    """Copy UAPI buffers and rebind FDs to the same objects, without ELF lowering."""
    storage = bytearray(raw.ljust(max(len(raw),C.sizeof(Load)),b'\0'))
    attr = Load.from_buffer(storage)
    keep = []
    def buffer(data):
        value = C.create_string_buffer(data,len(data) or 1)
        keep.append(value)
        return C.addressof(value)
    instructions = bytearray(read(attr.insns,attr.insn_cnt*8))
    indices = set(range(attr.fd_array_cnt))
    for index in range(attr.insn_cnt):
        offset = index*8
        opcode, registers, displacement, immediate = struct.unpack_from('<BBhi',instructions,offset)
        source = registers >> 4
        if opcode == 0x18 and source in (1,2):
            struct.pack_into('<i',instructions,offset+4,duplicate(immediate))
        elif opcode == 0x18 and source == 3:
            btf_fd = struct.unpack_from('<i',instructions,offset+12)[0]
            if btf_fd > 0:  # 0=vmlinux; -1=BPF_BTF_SOURCE, both unchanged.
                struct.pack_into('<i',instructions,offset+12,duplicate(btf_fd))
        elif opcode == 0x18 and source in (5,6):
            indices.add(immediate)
        elif opcode == 0x85 and source == 2 and displacement:
            indices.add(displacement & 0xffff)
    attr.insns = buffer(bytes(instructions))
    attr.license = buffer(read(attr.license,None)+b'\0')
    for name, size in [('func_info',attr.func_info_cnt*attr.func_info_rec_size),
        ('line_info',attr.line_info_cnt*attr.line_info_rec_size),
        ('core_relos',attr.core_relo_cnt*attr.core_relo_rec_size),
        ('signature',attr.signature_size),('ebpfos_field_accesses',attr.ebpfos_field_access_cnt*16),
        ('trusted_stack_sizes',attr.trusted_stack_size_cnt*4),('native_seqs',attr.native_seqs_size)]:
        address = getattr(attr,name)
        if address and size:
            setattr(attr,name,buffer(read(address,size)))
    if attr.fd_array and indices:
        values = bytearray(read(attr.fd_array,(max(indices)+1)*4))
        for index in sorted(indices):
            fd = struct.unpack_from('<i',values,index*4)[0]
            if fd > 0:
                struct.pack_into('<i',values,index*4,duplicate(fd))
        attr.fd_array = buffer(bytes(values))
    for name in ('prog_btf_fd','attach_btf_obj_fd','prog_token_fd'):
        fd = getattr(attr,name)
        if fd > 0:
            setattr(attr,name,duplicate(fd))
    return storage,attr,keep


def direct_load(lib, pid, raw, record, destination, level, log_bytes, cpu_seconds):
    descriptors, imported = [], {}
    try:
        process = lib.syscall(434,pid,0)  # pidfd_open
        if process < 0:
            raise OSError(C.get_errno(),'pidfd_open')
        descriptors.append(process)
        def duplicate(fd):
            if fd not in imported:
                copied = lib.syscall(438,process,fd,0)  # pidfd_getfd
                if copied < 0:
                    raise OSError(C.get_errno(),'pidfd_getfd(%d)' % fd)
                descriptors.append(copied)
                imported[fd] = copied
            return imported[fd]
        def read(address,size):
            return remote_string(lib,pid,address) if size is None else remote_read(lib,pid,address,size)
        storage,attr,keep = copy_load(raw,read,duplicate)
        record.update(prog_type=attr.prog_type,expected_attach_type=attr.expected_attach_type,
            attach_btf_id=attr.attach_btf_id,prog_flags=attr.prog_flags,insn_cnt=attr.insn_cnt,
            func_info_cnt=attr.func_info_cnt,fd_imports=[dict(source=a,copied=b) for a,b in imported.items()],
            log_level=level,log_bytes=log_bytes,syscall_executed=False)
        # Each proof has the same CPU budget as the census. A killed proof
        # supplies no verdict; keep the original exporter load independent.
        child = os.fork()
        if not child:
            try:
                if cpu_seconds:
                    resource.setrlimit(resource.RLIMIT_CPU,(cpu_seconds,cpu_seconds+1))
                log = C.create_string_buffer(log_bytes) if log_bytes else None
                attr.log_level,attr.log_size = level,log_bytes
                attr.log_buf = C.addressof(log) if log is not None else 0
                attr.log_true_size = 0
                request = (C.c_ubyte*len(storage)).from_buffer(storage)
                result = lib.syscall(321,5,C.byref(request),len(raw))  # BPF_PROG_LOAD
                error = C.get_errno() if result < 0 else 0
                if result >= 0:
                    os.close(result)
                diagnostic = log.value.decode(errors='replace') if log is not None else ''
                truncated = error == errno.ENOSPC or attr.log_true_size > log_bytes
                record.update(syscall_executed=True,load_error=-error,
                    status='verified' if result >= 0 else 'rejected' if diagnostic and not truncated else 'incomplete',
                    diagnostic=diagnostic,
                    log_true_size=attr.log_true_size,
                    log_truncated=truncated)
                destination.write_text(json.dumps(record)+'\n')
                os._exit(0)
            except BaseException as error:
                record.update(status='load_infrastructure',error=str(error),load_error=None)
                destination.write_text(json.dumps(record)+'\n')
                os._exit(1)
        _,status = os.waitpid(child,0)
        if not destination.exists():
            record.update(status='budget_exceeded' if os.WIFSIGNALED(status) and os.WTERMSIG(status) == signal.SIGXCPU
                          else 'load_infrastructure',load_error=None,child_status=status,syscall_executed=None)
            destination.write_text(json.dumps(record)+'\n')
    except (OSError,ValueError) as error:
        record.update(status='load_infrastructure',load_error=None,error=str(error),syscall_executed=False)
        destination.write_text(json.dumps(record)+'\n')
    finally:
        for fd in reversed(descriptors):
            os.close(fd)


def trace_loads(command, plan, out, *, level=VERBOSE_FIXED_STATS, log_bytes=16<<20, cpu_seconds=60):
    # BPF_PROG_LOAD requires both log_size and log_buf to be zero at level zero.
    if level == 0:
        log_bytes = 0
    lib = library()
    def ptrace(request,pid,address=0,data=0):
        result = lib.ptrace(request,pid,C.c_void_p(address),C.c_void_p(data))
        if result < 0:
            raise OSError(C.get_errno(),'ptrace(%d)' % request)
        return result
    rows = [line.split('\t') for line in plan.read_text().splitlines()]
    names,objects = {},{os.path.normpath('/'+row[0].lstrip('/')):row[0] for row in rows}
    for index,row in enumerate(rows):
        for name in {row[1][:15],re.sub('[^a-zA-Z0-9_]','_',row[1])[:15]}:
            names.setdefault((row[0],name),[]).append(dict(entry=index,object=row[0],program=row[1],function=row[2]))
    out.mkdir(parents=True,exist_ok=True)
    root = os.fork()
    if not root:
        ptrace(0,0)  # TRACEME; the unchanged exporter owns all preparation.
        os.kill(os.getpid(),signal.SIGSTOP)
        os.execv(command[0],command)
    tracked,context,pending,seen = {root},{},{},set()
    result = 1
    try:
        os.waitpid(root,0)
        ptrace(0x4200,root,0,1|2|4|8|0x100000)  # syscall stops, fork/vfork/clone, exit-kill
        ptrace(24,root)  # SYSCALL
        while tracked:
            pid,status = os.waitpid(-1,0x40000000)  # __WALL, including traced fork descendants
            if os.WIFEXITED(status) or os.WIFSIGNALED(status):
                tracked.discard(pid)
                if pid == root:
                    result = os.waitstatus_to_exitcode(status)
                continue
            event,stop = status >> 16,os.WSTOPSIG(status)
            if event in (1,2,3):
                new = C.c_ulong()
                ptrace(0x4201,pid,0,C.addressof(new))  # GETEVENTMSG
                tracked.add(new.value)
                context[new.value] = context.get(pid)
            elif stop == (signal.SIGTRAP|0x80):
                info = C.create_string_buffer(88)
                ptrace(0x420e,pid,88,C.addressof(info))  # GET_SYSCALL_INFO
                if info.raw[0] == 1:
                    number,*arguments = struct.unpack_from('<7Q',info.raw,24)
                    if number in (2,257):
                        address = arguments[0] if number == 2 else arguments[1]
                        try:
                            path = remote_string(lib,pid,address).decode()
                            if not os.path.isabs(path):
                                base = '/proc/%d/cwd' % pid
                                descriptor=C.c_int(arguments[0]).value
                                if number == 257 and descriptor != -100:
                                    base = '/proc/%d/fd/%d' % (pid,descriptor)
                                path = os.path.join(os.readlink(base),path)
                            name = objects.get(os.path.normpath(path))
                            if name is not None:
                                context[pid] = name
                        except OSError:
                            pass  # The exporter's own open still decides its result.
                    elif number == 321 and arguments[0] == 5:
                        raw = remote_read(lib,pid,arguments[1],arguments[2])
                        name = raw[48:64].split(b'\0',1)[0].decode(errors='replace')
                        key = context.get(pid),name
                        with (out/'prepared-loads.jsonl').open('a') as observed:
                            observed.write(json.dumps(dict(preparer_pid=pid,object=key[0],
                                program_name=name,prog_type=struct.unpack_from('<I',raw)[0],
                                prog_flags=struct.unpack_from('<I',raw,44)[0],
                                attach_btf_id=struct.unpack_from('<I',raw,108)[0]))+'\n')
                        candidates = names.get(key,[])
                        if candidates and key not in seen:
                            seen.add(key)
                            path = out/('attempt-%06d.json' % len(seen))
                            record = dict(candidates=candidates,preparer_pid=pid,
                                original_log_level=struct.unpack_from('<I',raw,24)[0],
                                scope='direct normal BPF_PROG_LOAD; prepared buffers read from unchanged exporter; same BTF/map objects via pidfd_getfd')
                            direct_load(lib,pid,raw,record,path,level,log_bytes,cpu_seconds)
                            pending[pid] = (path, raw)
                            print('verbose normal load %d/%d %s' % (len(seen),len(rows),key[0]),flush=True)
                elif info.raw[0] == 2 and pid in pending:
                    path, raw = pending.pop(pid)
                    control = dict(exporter_syscall_result=struct.unpack_from('<q',info.raw,24)[0])
                    # The exporter is stopped at this load's syscall exit.
                    # Observe its own existing log before parallel stderr
                    # interleaves it with another load. Never change the
                    # buffer, log level, load inputs or syscall result.
                    exporter_level, size, address = struct.unpack_from('<IIQ',raw,24)
                    control.update(log_level=exporter_level,log_bytes=size)
                    if address and size:
                        try:
                            control['diagnostic'] = remote_read(lib,pid,address,size).split(b'\0',1)[0].decode(errors='replace')
                        except OSError as error:
                            control['log_read_error'] = str(error)
                    (out/(path.stem+'-control.json')).write_text(json.dumps(control)+'\n')
            delivered = stop if not event and stop not in (signal.SIGTRAP,signal.SIGTRAP|0x80,signal.SIGSTOP) else 0
            ptrace(24,pid,0,delivered)
    finally:
        for pid in tracked:
            try:
                os.kill(pid,signal.SIGKILL)
            except ProcessLookupError:
                pass
        while tracked:
            try:
                pid,status = os.waitpid(-1,0x40000000)
                if os.WIFEXITED(status) or os.WIFSIGNALED(status):
                    tracked.discard(pid)
            except ChildProcessError:
                break
    (out/'summary.json').write_text(json.dumps(dict(planned_entries=len(rows),captured_loads=len(seen),
        exporter_returncode=result,log_level=level,log_bytes=log_bytes))+'\n')
    return result if result >= 0 else 128-result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plan',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--level',type=int,default=VERBOSE_FIXED_STATS)
    parser.add_argument('--log-bytes',type=int,default=16<<20)
    parser.add_argument('--cpu-seconds',type=int,default=60)
    parser.add_argument('command',nargs=argparse.REMAINDER)
    args = parser.parse_args()
    command = args.command[1:] if args.command[:1] == ['--'] else args.command
    return trace_loads(command,args.plan,args.out,level=args.level,log_bytes=args.log_bytes,cpu_seconds=args.cpu_seconds)


if __name__ == '__main__':
    raise SystemExit(main())
