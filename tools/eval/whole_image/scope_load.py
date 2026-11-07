#!/usr/bin/env python3
"""Load scope variants with the existing census loader in a shared KVM guest.

Verifier verdicts are read by the existing census result reader.
"""
import gzip
import json
from pathlib import Path
import sys
import shutil
import uuid
import tarfile
from tools.common import file_lock, thread_map

CODE=Path(__file__).resolve().parent
ROOT=CODE.parents[2]
sys.path.insert(0,str(CODE));sys.path.insert(0,str(ROOT))
import run as runner
from scope_fields import FieldTables,PREPARE,ONE
from tools.kvm_guest import guest
from verdict_protocol import VerdictProtocols
from retention import load_records


def load(build,run,indices,number,work,protocols=None,compact_fields=True,packed_logs=False,packed_records=True):
    folder=work/str(number);folder.mkdir(parents=True,exist_ok=True)
    files={'loader':build/'loader'}
    for index in indices:
        obj=folder/(str(index)+'.o')
        obj.write_bytes(gzip.decompress((run/'load-objects'/(str(index)+'.o.gz')).read_bytes()))
        files[obj.name]=obj
    if compact_fields:
        if protocols is None:protocols=VerdictProtocols(run,{})
        files.update(FieldTables(run).stage(folder,indices,{i:files[str(i)+'.o']for i in indices},protocols))
    else:files.update(FieldTables(run).stage(folder,indices))
    ids=folder/'ids';ids.write_text('\n'.join(map(str,indices))+'\n');files['ids']=ids
    one=folder/'one';one.write_text(ONE.replace('packed_records=${2:-0}',f'packed_records={int(bool(packed_records))}'));files['one']=one
    launch=PREPARE
    launch+='/bin/busybox xargs -P 4 -n 1 /one < /ids\n'
    label='batch-'+str(number)
    guest(folder,run/'kvm',runner.image_binary(),files,launch,label,
          memory_mib=runner.GUEST_MEMORY_MB,timeout_seconds=1800,retire_staging=True)
    output=run/'kvm'/label
    results={};wanted=set(indices)
    try:
        for index,payload in load_records(run/'kvm'/(label+'-output.tar.gz')):
            if index not in wanted:continue
            decoded=runner.completed_load_records({f'{index}.{kind}':data for kind,data in payload.items()},[index])
            if index not in decoded:continue
            result=decoded[index]
            if packed_logs:
                verifier=gzip.compress(payload['verifier'],compresslevel=1);libbpf=gzip.compress(payload['libbpf'],compresslevel=1)
                if packed_logs:
                    result.pop('verifier_log');result.pop('libbpf_log')
                    result.update(verifier_log_gz=verifier,libbpf_log_gz=libbpf)
            results[index]=result
    except(OSError,EOFError,tarfile.TarError)as error:
        raise RuntimeError('invalid guest record archive; raw retained: '+str(error))from error
    shutil.rmtree(folder)
    return results


def verify(build,run,indices,rows,work,jobs=2,batch_size=32):
    # Preparation and a ready-object reader may overlap. Serialize only the
    # guest/cache phase so the final join can reuse finished loads.
    with file_lock(run/'scope-load.lock'):
        return verify_locked(build,run,indices,rows,work,jobs,batch_size)


def verify_locked(build,run,indices,rows,work,jobs,batch_size):
    (run/'kvm').mkdir(exist_ok=True)
    session=uuid.uuid4().hex
    protocols=VerdictProtocols(run,runner.load_protocol(run,memory_mb=runner.GUEST_MEMORY_MB))
    fresh=verify_pending(build,run,indices,rows,work,jobs,batch_size,session,protocols)
    summary=dict(inputs=len(indices),fresh_verdicts=fresh)
    (run/'kvm'/('verification-'+session+'.json.gz')).write_bytes(gzip.compress(json.dumps(summary).encode(),mtime=0))
    return summary


def verify_pending(build,run,indices,rows,work,jobs,batch_size,session,protocols):
    pending=list(indices)
    completed=set()
    for attempt in range(2):
        size=batch_size if not attempt else 1
        batches=[pending[n:n+size]for n in range(0,len(pending),size)]
        done=set()
        with thread_map(lambda item: load(build,run,item[1],f'{session}-{attempt}-{item[0]}',
                                         work,protocols=protocols,packed_logs=True),
                        enumerate(batches), jobs=jobs, futures=True) as completed_batches:
            for future in completed_batches:
                try:results=future.result()
                except RuntimeError as error:
                    print('scope guest incomplete; raw output retained:',error,flush=True);continue
                for index,measured in results.items():
                    if 'verifier_log_gz'in measured:
                        raw=gzip.decompress(measured.pop('verifier_log_gz')).decode(errors='replace')
                        libbpf=gzip.decompress(measured.pop('libbpf_log_gz')).decode(errors='replace')
                    else:raw=measured.pop('verifier_log');libbpf=measured.pop('libbpf_log')
                    runner.apply_verdict(rows[index],measured,raw,libbpf);done.add(index);completed.add(index)
                print('scope KVM loads completed',len(done),'/',len(pending),flush=True)
        pending=[index for index in pending if index not in done]
        if not pending:return len(completed)
    raise RuntimeError('loaders lack complete records: '+str(pending))
