#!/usr/bin/env python3
"""Cold-prepare whole linked sets, retaining known stock load refusals.

The existing C++ audit closes each new refusal over the complete library.
Unknown failures stop preparation with their raw output intact. No source
replacement is executed here, and no single-entry probe or fallback is used.
"""
import argparse,gzip,json,subprocess
from pathlib import Path
from component_run import guest
from entry_build import build,HERE

def read(path):
    data=path.read_bytes()
    return gzip.decompress(data) if path.suffix=='.gz' else data

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ['command','image','sdk','libbpf','authority','authority-load','work','out']:
        p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--source',type=Path,default=HERE)
    p.add_argument('--refusal',type=Path,action='append',default=[])
    a=p.parse_args();w=a.work.resolve();o=a.out.resolve()
    w.mkdir(parents=True,exist_ok=True);o.mkdir(parents=True,exist_ok=True)
    command=json.loads(read(a.command))['argv'];refusals=[];attempts=[]
    def retain(path):
        target=w/('refusal-'+str(len(refusals))+'.log');target.write_bytes(read(path));refusals.append(target)
    for path in a.refusal:retain(path)
    index=0
    while True:
        label='candidate-'+str(index);component=w/label;raw=o/label
        argv=list(command)
        for option,value in [('--work',component),('--out',raw/'component')]:argv[argv.index(option)+1]=str(value)
        for path in refusals:argv+=['--entry-load-refusal',str(path)]
        process=subprocess.run(argv,capture_output=True)
        raw.mkdir(parents=True,exist_ok=True)
        (raw/'command.json.gz').write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=process.returncode)).encode()))
        (raw/'component.log.gz').write_bytes(gzip.compress(process.stdout+process.stderr))
        if process.returncode:raise RuntimeError(label+' component failed: '+process.stderr.decode(errors='replace')[-1600:])
        transport=w/'transport'
        capacity=build(component/'entry-sites.json',a.sdk.resolve(),a.libbpf.resolve(),a.authority.resolve(),
                       a.authority_load.resolve(),transport,raw/'build',a.source.resolve())
        files={'component.o':component/'component.o','fields.tsv':component/'fields.tsv','entries.json':component/'entry-sites.json',
               'controller':transport/'controller','manager.o':transport/'function_entries.bpf.o',
               'observer.o':transport/'function_entries_observe.bpf.o'}
        guest(w/(label+'-prepare'),raw/'preflight',a.image.resolve(),files,
              '/controller /component.o /fields.tsv /entries.json /manager.o /observer.o prepare > /output/controller.log 2>&1\necho $? > /output/controller.rc\n','prepare')
        folder=raw/'preflight/prepare';rc=int(read(folder/'controller.rc.gz'))
        record=dict(attempt=index,component=str(component),raw=str(raw),capacity=capacity,controller_rc=rc)
        attempts.append(record);(o/'attempts.json.gz').write_bytes(gzip.compress(json.dumps(attempts).encode()))
        print(json.dumps(record),flush=True)
        if rc==0:
            record.update(transport=str(transport),image=str(a.image.resolve()))
            (o/'ready.json.gz').write_bytes(gzip.compress(json.dumps(record).encode()))
            return
        first=folder/'first.verifier.gz'
        if rc!=5 or not first.exists():raise RuntimeError(label+' cold set refused; see '+str(folder))
        text=read(first).decode()
        known=('is not registered as a KOperation' in text or
               ('fixed memory cannot erase typed write authority' in text and
                'Caller passes invalid args into func#' in text))
        if not known:raise RuntimeError(label+' unclassified stock rejection; see '+str(first))
        retain(first);index+=1

if __name__=='__main__':main()
