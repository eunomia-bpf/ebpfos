#!/usr/bin/env python3
"""Replay only the three WK roots affected by lost native-call attachments."""
import csv,gzip,hashlib,json,os,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
WK=ROOT/'results/wk-sched-compiler-refresh-20261016T000746Z'
BUILD=ROOT/'.build/p-native-binding-bulk-20261014/call-witness'
WORK=Path('/tmp/p-native-call-witness-20261016')
RAW=ROOT/'results/p-native-call-witness-20261016'
IDS={4418,4557,4652}
def packed(path,data):
    path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(gzip.compress(data,mtime=0))
def command(args,name,env=None):
    p=subprocess.run(list(map(str,args)),env=env,capture_output=True)
    packed(RAW/(name+'.gz'),json.dumps(dict(argv=list(map(str,args)),rc=p.returncode)).encode()+b'\n'+p.stdout+p.stderr)
    if p.returncode:raise RuntimeError(name+': '+p.stderr.decode(errors='replace')[-2500:])
    return p.stdout

def main():
    sys.path.insert(0,str(ROOT/'experiments/wk-busybox-open'))
    from scoped import definition
    roots={r['function'] for r in csv.DictReader((ROOT/'experiments/wk-module-cut/large-members.csv').open()) if r['module']=='kernel/sched'}
    definition(json.loads(gzip.decompress((WK/'candidate-definition.json.gz').read_bytes())),WORK/'native.def',excluded=roots)
    inline=WORK/'native-inline.bc';inline.write_bytes(gzip.decompress((WK/'sched/native-inline.bc.gz').read_bytes()))
    canonical=Path('/workspaces/canonical/20261006-2d3e88d9f')
    env=dict(os.environ,EBPFOS_NATIVE_SET=str(WORK/'native.def'),EBPFOS_NATIVE_INLINE_IR=str(inline),
      EBPFOS_TYPE_BTF=str(ROOT/'.build/p-native-binding-bulk-20261014/register-class/image-04/vmlinux'),
      EBPFOS_STATIC_CALL_BTF=str(canonical/'vmlinux.btf'),EBPFOS_ASM_FILES_FEATURES=str(canonical/'feature-bits.tsv'),P_X86_TABLE=str(canonical/'p-source-table.tsv'))
    original=json.loads(gzip.decompress((WK/'sched/root-compile-checkpoint.json.gz').read_bytes()))
    stages=['native-boundary','idioms','assembly','kernel-globals','optimize','memory-lowering','object-arguments','read-chains','refine','types','assembly-requirements','loop-checks','codegen']
    frontier={row['id']:row for row in csv.DictReader((ROOT/'docs/history/wk-runs/wk-sched-compiler-refresh-20261016T000746Z/compile-boundary-functions.csv').open())}
    counts=[]
    for row in original['roots']:
        if row['id'] not in IDS:continue
        index=str(row['id']);folder=WORK/index;folder.mkdir(exist_ok=True)
        digest=row['input_ir_hash'];source=folder/'source.bc';source.write_bytes(gzip.decompress((ROOT/'results/wk-cache/blobs'/digest[:2]/(digest+'.gz')).read_bytes()))
        assert hashlib.sha256(source.read_bytes()).hexdigest()==digest
        current=source
        for stage in stages:
            args=json.loads(gzip.open(WK/'sched/compile'/index/(stage+'.gz'),'rt').readline())['argv']
            output=folder/('program.o' if stage=='codegen' else stage+'.bc')
            args=[('-load-pass-plugin='+str(BUILD/Path(a.split('=',1)[1]).name)) if a.startswith('-load-pass-plugin=') else a for a in args]
            args[-3:]=[str(current),'-o',str(output)]
            command(args,index+'/'+stage,env);current=output
        final=folder/'loop-checks.bc'
        digest=frontier[index]['input_ir_sha256']
        baseline=folder/'baseline.bc'
        baseline.write_bytes(gzip.decompress((ROOT/'results/wk-cache/blobs'/digest[:2]/(digest+'.gz')).read_bytes()))
        assert hashlib.sha256(baseline.read_bytes()).hexdigest()==digest
        command(['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',baseline,'-o',folder/'baseline.o'],index+'/baseline-codegen')
        command([BUILD/'units-candidate','--input',final,'--out',folder/'inventory','--inventory'],index+'/inventory',env)
        inventory=list(csv.DictReader((folder/'inventory/functions-0.tsv').open(),delimiter='\t'))
        # Retain actual emitted code and IR, without changing any import in the reader.
        packed(RAW/index/'emitted.bc.gz',final.read_bytes());packed(RAW/index/'program.o.gz',current.read_bytes())
        packed(RAW/index/'inventory.tsv.gz',(folder/'inventory/functions-0.tsv').read_bytes())
        actual=json.loads(command([BUILD/'test','--inspect',final,'unused'],index+'/calls'))
        bad=[c['callee'] for c in actual['calls'] if not c['checked']]
        counts.append(dict(function=row['function'],id=index,checked_calls=len(actual['calls'])-len(bad),unmarked_calls=';'.join(sorted(set(bad))),source_sha256=row['input_ir_hash']))
        print(counts[-1],flush=True)
    assert len(counts)==3
    out=Path(__file__).parent/'replay.csv'
    with out.open('w') as stream:
        writer=csv.DictWriter(stream,fieldnames=list(counts[0]),lineterminator="\n");writer.writeheader();writer.writerows(counts)
if __name__=='__main__':main()
