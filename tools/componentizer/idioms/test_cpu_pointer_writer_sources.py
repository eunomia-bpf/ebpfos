"""Decode the original typed CPU producer before lowering; no read promotion."""

import argparse,csv,hashlib,json,subprocess

from pathlib import Path

rows=[]

def run(label,args):
    result=subprocess.run(list(map(str,args)),capture_output=True)
    (a.out/(label+'.log')).write_bytes(result.stdout+result.stderr);result.check_returncode()


def main():
    global a, digest, fields, folder, mode, n, p, r, selected, source, yes
    p=argparse.ArgumentParser()
    for n in ['tool','control','source','btf','out']:p.add_argument('--'+n,type=Path,required=True)
    a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=True)
    for mode in ['original','spacing','volatile','memory_clobber','fs','plain','narrow','extra','offset','lea','unknown_clobber','uninitialized','shifted_operand']:
        source=a.source
        if mode!='original':
            source=a.out/(mode+'.bc');run(mode+'-source',[a.control,a.source,mode,source])
        digest=hashlib.sha256(source.read_bytes()).hexdigest();folder=a.out/mode;folder.mkdir(exist_ok=True)
        run(mode,[a.tool,'--input',source,'--btf',a.btf,'--table',folder/'scalar','--load-table',folder/'fields','--report',folder/'sites','--pointer-table',folder/'pointers','--nullability',folder/'facts'])
        fields=list(csv.DictReader((folder/'fields').open(),delimiter='\t'))
        selected=[r for r in fields if r['function']=='copy_from_kernel_nofault' and r['offset']=='2028' and r['size']=='4']
        yes=mode in ['original','spacing','volatile','memory_clobber']
        assert bool(selected)==yes,(mode,selected)
        assert all(r['effective_nullable']=='1' for r in csv.DictReader((folder/'facts').open(),delimiter='\t')),mode
        assert hashlib.sha256(source.read_bytes()).hexdigest()==digest,mode
        rows.append(dict(case=mode,task_field_identified=yes,source_unchanged=True,read_promotions=0))
    (a.out/'summary.json').write_text(json.dumps(rows))
    print('SOURCE_PRODUCER_HOST cases='+str(len(rows)))
