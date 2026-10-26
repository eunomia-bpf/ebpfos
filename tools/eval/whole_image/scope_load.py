#!/usr/bin/env python3
"""Load scope variants with the existing census loader in a shared KVM guest.

An optional ordinary module supplies C's generated typed native interfaces.
Verifier verdicts are read by the existing census result reader.
"""
from concurrent.futures import ThreadPoolExecutor, as_completed
import fcntl
import gzip
import json
from pathlib import Path
import sys
import shutil
import uuid
import tarfile

CODE=Path(__file__).resolve().parent
ROOT=CODE.parents[2]
sys.path.insert(0,str(CODE));sys.path.insert(0,str(ROOT))
import run as runner
from scope_fields import FieldTables,PREPARE,ONE
from tools.kvm_guest import guest
from cache import Cache, read_verdict, verdict_key, write_packed_records
from verdict_protocol import VerdictProtocols
from retention import load_records


def load(build,run,indices,number,work,module=None,cache=None,context=None,protocols=None,compact_fields=True,packed_logs=False,packed_records=True):
    folder=work/str(number);folder.mkdir(parents=True,exist_ok=True)
    files={'loader':build/'loader'}
    keys={}
    for index in indices:
        obj=folder/(str(index)+'.o')
        obj.write_bytes(gzip.decompress((run/'load-objects'/(str(index)+'.o.gz')).read_bytes()))
        files[obj.name]=obj
        if cache is not None:
            keys[index]=verdict_key(obj.read_bytes(),*context,protocols.for_object(obj.read_bytes(),index))
    if compact_fields:
        if protocols is None:protocols=VerdictProtocols(run,{})
        files.update(FieldTables(run).stage(folder,indices,{i:files[str(i)+'.o']for i in indices},protocols))
    else:files.update(FieldTables(run).stage(folder,indices))
    ids=folder/'ids';ids.write_text('\n'.join(map(str,indices))+'\n');files['ids']=ids
    one=folder/'one';one.write_text(ONE);files['one']=one
    launch=PREPARE
    if packed_records:launch+='export EBPFOS_PACK_RECORDS=1\n'
    if module:
        files['scope_fields.ko']=module
        launch+='/bin/busybox insmod /scope_fields.ko > /output/module.log 2>&1\n'
        launch+='module_result=$?\n/bin/busybox echo "$module_result" > /output/module.rc\n'
        launch+='[ "$module_result" -eq 0 ] || exit "$module_result"\n'
    launch+='/bin/busybox xargs -P 4 -n 1 /one < /ids\n'
    if module:
        launch+='/bin/busybox rmmod scope_fields > /output/unload.log 2>&1\n'
        launch+='/bin/busybox echo "$?" > /output/unload.rc\n'
    label='batch-'+str(number)
    guest(folder,run/'kvm',runner.image_binary(),files,launch,label,
          memory_mib=runner.GUEST_MEMORY_MB,timeout_seconds=1800,retire_staging=True)
    output=run/'kvm'/label
    if module and int(gzip.decompress((output/'module.rc.gz').read_bytes())):
        raise RuntimeError('C interface module did not load; '+str(output))
    results={};wanted=set(indices);saved={}
    try:
        for index,payload in load_records(run/'kvm'/(label+'-output.tar.gz')):
            if index not in wanted:continue
            decoded=runner.completed_load_records({f'{index}.{kind}':data for kind,data in payload.items()},[index])
            if index not in decoded:continue
            result=decoded[index]
            if packed_logs or cache is not None:
                verifier=gzip.compress(payload['verifier'],compresslevel=1);libbpf=gzip.compress(payload['libbpf'],compresslevel=1)
                if cache is not None:saved[index]=(payload['json'],verifier,libbpf)
                if packed_logs:
                    result.pop('verifier_log');result.pop('libbpf_log')
                    result.update(verifier_log_gz=verifier,libbpf_log_gz=libbpf)
            results[index]=result
    except(OSError,EOFError,tarfile.TarError)as error:
        raise RuntimeError('invalid guest record archive; raw retained: '+str(error))from error
    # Commit cache evidence only after the outer archive/footer also decoded.
    if cache is not None:
        for index,(data,verifier,libbpf)in saved.items():
            cache.save_verdict(keys[index],dict(json=data,verifier=gzip.decompress(verifier),libbpf=gzip.decompress(libbpf)),
                dict(run=str(run),archive=label+'-output.tar.gz',load_id=index))
    shutil.rmtree(folder)
    return results


def verify(build,run,indices,rows,work,module=None,jobs=2,batch_size=32):
    # Preparation and a ready-object reader may overlap. Serialize only the
    # guest/cache phase so the final join can reuse finished loads.
    with (run/'scope-load.lock').open('a')as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        return verify_locked(build,run,indices,rows,work,module,jobs,batch_size)


def verify_locked(build,run,indices,rows,work,module,jobs,batch_size):
    (run/'kvm').mkdir(exist_ok=True)
    session=uuid.uuid4().hex
    identity=json.load(gzip.open(run/'identity.json.gz','rt'))
    context=(identity['image']['image.bzImage'],identity['image']['vmlinux.btf'],runner.digest(build/'loader'))
    protocol=runner.load_protocol(run,memory_mb=runner.GUEST_MEMORY_MB)
    if module:protocol['native_module_sha256']=runner.digest(module)
    protocols=VerdictProtocols(run,protocol)
    with CacheSession(run)as cache:
        reused={}
        for index in indices:
            obj=gzip.decompress((run/'load-objects'/f'{index}.o.gz').read_bytes())
            key,saved=read_verdict(cache,obj,*context,protocols.for_object(obj,index))
            if saved:
                record,payload,packed=saved;reused[index]=packed
                runner.apply_verdict(rows[index],json.loads(payload['json']),
                    payload['verifier'].decode(errors='replace'),payload['libbpf'].decode(errors='replace'))
                rows[index].update(verdict_cached=True,verdict_cache_key=key,verdict_cache_origin=record['origin'])
        if reused:write_packed_records(run/'kvm'/('cached-'+session+'.tar.gz'),reused)
        pending=[index for index in indices if index not in reused]
        print('scope verdicts:',len(reused),'reused;',len(pending),'need KVM',flush=True)
        fresh=verify_pending(build,run,pending,rows,work,module,jobs,batch_size,session,cache,context,protocols)
        summary=dict(inputs=len(indices),reused=len(reused),fresh_verdicts=fresh)
        (run/'kvm'/('verification-'+session+'.json.gz')).write_bytes(gzip.compress(json.dumps(summary).encode(),mtime=0))
        return summary


class CacheSession:
    def __init__(self,run):self.cache=Cache(ROOT/'results/wk-cache',run)
    def __enter__(self):return self.cache
    def __exit__(self,*exception):self.cache.close(not any(exception))


def verify_pending(build,run,indices,rows,work,module,jobs,batch_size,session,cache,context,protocols):
    pending=list(indices)
    completed=set()
    for attempt in range(2):
        size=batch_size if not attempt else 1
        batches=[pending[n:n+size]for n in range(0,len(pending),size)]
        done=set()
        with ThreadPoolExecutor(max_workers=jobs)as pool:
            futures=[pool.submit(load,build,run,batch,f'{session}-{attempt}-{n}',work,module,cache,context,protocols,packed_logs=True)
                     for n,batch in enumerate(batches)]
            for future in as_completed(futures):
                try:results=future.result()
                except RuntimeError as error:
                    print('scope guest incomplete; raw output retained:',error,flush=True);continue
                for index,measured in results.items():
                    if 'verifier_log_gz'in measured:
                        raw=gzip.decompress(measured.pop('verifier_log_gz')).decode(errors='replace')
                        libbpf=gzip.decompress(measured.pop('libbpf_log_gz')).decode(errors='replace')
                    else:raw=measured.pop('verifier_log');libbpf=measured.pop('libbpf_log')
                    runner.apply_verdict(rows[index],measured,raw,libbpf);done.add(index);completed.add(index)
                    rows[index]['verdict_cached']=False
                print('scope KVM loads completed',len(done),'/',len(pending),flush=True)
        pending=[index for index in pending if index not in done]
        if not pending:return len(completed)
    raise RuntimeError('loaders lack complete records: '+str(pending))
