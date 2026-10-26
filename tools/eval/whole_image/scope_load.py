#!/usr/bin/env python3
"""Load scope variants with the existing census loader in a shared KVM guest.

An optional ordinary module supplies C's generated typed native interfaces.
Verifier verdicts are read by the existing census result reader.
"""
from concurrent.futures import ThreadPoolExecutor, as_completed
import gzip
from pathlib import Path
import sys
import shutil

CODE=Path(__file__).resolve().parent
ROOT=CODE.parents[2]
sys.path.insert(0,str(CODE));sys.path.insert(0,str(ROOT))
import run as runner
from linked_authority import table as authority
from tools.kvm_guest import guest


def load(build,run,indices,number,work,module=None):
    folder=work/str(number);folder.mkdir(parents=True,exist_ok=True)
    files={'loader':build/'loader'}
    for index in indices:
        obj=folder/(str(index)+'.o')
        obj.write_bytes(gzip.decompress((run/'load-objects'/(str(index)+'.o.gz')).read_bytes()))
        files[obj.name]=obj
        fields=authority(run,index)
        if fields:
            path=folder/(str(index)+'.fields.gz')
            path.write_bytes(gzip.compress(fields,compresslevel=1,mtime=0));files[path.name]=path
    ids=folder/'ids';ids.write_text('\n'.join(map(str,indices))+'\n');files['ids']=ids
    one=folder/'one';one.write_text('''#!/bin/busybox sh
fields=""
if [ -f /$1.fields.gz ]; then
 fields=/output/$1.fields
 /bin/busybox gzip -dc /$1.fields.gz > "$fields" || exit 1
fi
/loader /$1.o /output/$1 $fields > /output/$1.libbpf 2>&1
result=$?
if [ -n "$fields" ]; then /bin/busybox rm -f "$fields"; fi
exit "$result"
''');files['one']=one
    launch=''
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
    contents={path.name[:-3]:gzip.decompress(path.read_bytes())for path in output.glob('*.gz')}
    results=runner.completed_load_records(contents,indices)
    shutil.rmtree(folder)
    return results


def verify(build,run,indices,rows,work,module=None,jobs=2,batch_size=32):
    (run/'kvm').mkdir(exist_ok=True)
    pending=list(indices)
    for attempt in range(2):
        size=batch_size if not attempt else 1
        batches=[pending[n:n+size]for n in range(0,len(pending),size)]
        done=set()
        with ThreadPoolExecutor(max_workers=jobs)as pool:
            futures=[pool.submit(load,build,run,batch,f'{attempt}-{n}',work,module)
                     for n,batch in enumerate(batches)]
            for future in as_completed(futures):
                for index,measured in future.result().items():
                    raw=measured.pop('verifier_log');libbpf=measured.pop('libbpf_log')
                    runner.apply_verdict(rows[index],measured,raw,libbpf);done.add(index)
                print('scope KVM loads completed',len(done),'/',len(pending),flush=True)
        pending=[index for index in pending if index not in done]
        if not pending:return
    raise RuntimeError('loaders lack complete records: '+str(pending))
