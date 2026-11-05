"""Compile retained units with the register-call ABI and compare saved objects."""
import argparse,gzip,hashlib,json,subprocess,threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tools.common import thread_map


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ['config','work','raw']:parser.add_argument('--'+name,type=Path,required=True)
    args=parser.parse_args();config=json.loads(args.config.read_text())
    work,raw=args.work.resolve(),args.raw.resolve()
    if work.is_relative_to('/workspaces'):parser.error('scratch belongs on node disk')
    work.mkdir(parents=True,exist_ok=True);raw.mkdir(parents=True,exist_ok=True)
    memory=subprocess.check_output(['free','-g'],text=True);(raw/'memory-before.txt').write_text(memory)
    if int(memory.splitlines()[1].split()[-1])<6:raise RuntimeError('insufficient available memory')
    source=Path(config['source']);cohorts=json.loads(Path(config['frozen']).read_text())
    selected=set().union(*(set(v) for v in cohorts.values()))
    with gzip.open(source/'compilation-only.jsonl.gz','rt') as stream:rows=list(map(json.loads,stream))
    rows=[r for r in rows if r['compiled'] and (config.get('all_compiled') or r['function'] in selected)]
    results=[];lock=threading.Lock()
    def one(row):
        index=str(row['id']);folder=work/index;folder.mkdir(exist_ok=True)
        result=dict(function=row['function'],source_id=row['id'],compiled_before=True,
                    compiled_after=False,ELF_equal=False,preserved_calls=None,stop='input')
        commands=[]
        try:
            original=gzip.decompress((source/'units'/(index+'.bc.gz')).read_bytes())
            saved=gzip.decompress((source/'objects'/(index+'.o.gz')).read_bytes())
            (folder/'source.bc').write_bytes(original)
            result['input_sha256']=hashlib.sha256(original).hexdigest()
            for argv in [[config['callx'],str(folder/'source.bc'),str(folder/'after.bc'),str(folder/'scope.json')],
                         [config['codegen'],'-mtriple=bpf','-mcpu='+config.get('cpu','v4'),'-filetype=obj',str(folder/'after.bc'),'-o',str(folder/'after.o')]]:
                process=subprocess.run(argv,capture_output=True)
                commands.append(dict(argv=argv,rc=process.returncode,stdout=process.stdout.decode(errors='replace'),stderr=process.stderr.decode(errors='replace')))
                if process.returncode:break
            result['stop']='compiler'
            if len(commands)==2 and commands[-1]['rc']==0:
                actual=(folder/'after.o').read_bytes();report=json.loads((folder/'scope.json').read_text())
                result.update(compiled_after=True,ELF_equal=actual==saved,preserved_calls=report['preserved_calls'],stop='compiled',saved_sha256=hashlib.sha256(saved).hexdigest(),after_sha256=hashlib.sha256(actual).hexdigest())
                if actual!=saved:
                    for leaf in ['source.bc','after.bc','after.o']:(raw/(index+'-'+leaf+'.gz')).write_bytes(gzip.compress((folder/leaf).read_bytes()))
        except (OSError,ValueError) as error:result['diagnostic']=str(error)
        (raw/(index+'-commands.json.gz')).write_bytes(gzip.compress(json.dumps(commands).encode()))
        with lock:
            results.append(result)
            with (raw/'functions.jsonl').open('a') as stream:stream.write(json.dumps(result)+'\n')
            if len(results)%100==0:print('compiled',len(results),'of',len(rows),flush=True)
        for path in folder.iterdir():path.unlink()
        folder.rmdir()
    if (raw/'functions.jsonl').exists():parser.error('use a new raw directory for each replay')
    with thread_map(one, rows, jobs=config.get('jobs',4)) as mapped_results:list(mapped_results)
    summary=[]
    for label,names in cohorts.items():
        subset=[r for r in results if r['function'] in set(names)]
        summary.append(dict(cohort=label,names=len(names),compiled_before=len(subset),compiled_after=sum(r['compiled_after'] for r in subset),losses=sum(not r['compiled_after'] for r in subset),ELF_equal=sum(r['ELF_equal'] for r in subset),new_callx=sum(r['preserved_calls'] or 0 for r in subset)))
    (raw/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps(summary),flush=True)
