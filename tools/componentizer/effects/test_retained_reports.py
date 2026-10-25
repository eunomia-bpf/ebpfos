#!/usr/bin/env python3
"""Re-read retained source fixtures and audit an address-effects migration."""
import argparse
import csv
import gzip
import hashlib
import json
from pathlib import Path
import subprocess
import sys
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT))
from tools.componentizer.effects.report import audit_function_addresses, audit_qualified_pointers, audit_flexible_fields
from tools.componentizer.effects.contract import compare


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('config','reader','before-reader','host','full-host','out'):
        parser.add_argument('--'+name,type=Path,required=True)
    parser.add_argument('--checker',type=Path,help='frozen shared checker; avoid rebuilding against unrelated checkout edits')
    parser.add_argument('--migration',choices=['function-addresses','qualified-pointers','flexible-fields','scalar-bytes'],default='function-addresses')
    args=parser.parse_args();out=args.out.resolve();out.mkdir(parents=True,exist_ok=True)
    commands,rows=[],[]
    def run(label,argv,data=None):
        argv=list(map(str,argv));p=subprocess.run(argv,input=data,capture_output=True,text=True)
        commands.append(dict(label=label,argv=argv,rc=p.returncode,stdout=p.stdout,stderr=p.stderr))
        (out/'commands.json.gz').write_bytes(gzip.compress(json.dumps(commands).encode()))
        p.check_returncode();return p.stdout
    for index,query in enumerate(json.loads(args.config.read_text())):
        work=out/str(index);work.mkdir(exist_ok=True);source=Path(query['input']);data=source.read_bytes()
        if source.suffix=='.gz':data=gzip.decompress(data)
        source=work/'input.bc';source.write_bytes(data)
        (work/'input.bc.gz').write_bytes(gzip.compress(data))
        effects={}
        for side,reader in [('before',args.before_reader),('after',args.reader)]:
            target=work/(side+'.json')
            run(str(index)+'-'+side,[reader.resolve(),'--input',source,'--function',query['function'],*query['flags'],'--output',target])
            effects[side]=json.loads(target.read_text())
        before,after=effects['before'],effects['after']
        if args.migration in ('flexible-fields','scalar-bytes'):audit_flexible_fields(before,after)
        elif args.migration=='qualified-pointers':audit_qualified_pointers(before,after)
        else:audit_function_addresses(before,after)
        if args.migration in ('flexible-fields','scalar-bytes'):
            metadata='source_scalar_byte_views'if args.migration=='scalar-bytes'else 'source_flexible_arrays'
            unrelated=not after.get(metadata) and before['definitions']==after['definitions']
        else:unrelated = not after.get('source_type_qualifiers') if args.migration=='qualified-pointers' else 'address_taken_function'not in before['unresolved']
        if unrelated:
            assert before==after,(index,'unrelated report changed')
        host=args.host if '--shared-state'in query['flags']else args.full_host
        actual=json.loads(run(str(index)+'-host',[host.resolve()],json.dumps(dict(old=after,new=after))))
        own=(json.loads(run(str(index)+'-checker',[args.checker.resolve()],json.dumps(dict(old=after,new=after))))
             if args.checker else compare(after,after))
        assert own['allowed']==actual['allowed']==after['complete'],index
        rows.append(dict(case=str(index)+':'+query['suite'],passed=1,identical=int(before==after),
                         complete=int(after['complete']),input_sha256=hashlib.sha256(data).hexdigest(),kvm_runs=0))
        with (out/'controls.csv').open('w')as stream:
            writer=csv.DictWriter(stream,fieldnames=rows[0],lineterminator='\n');writer.writeheader();writer.writerows(rows)
    print(json.dumps(dict(source_fixtures=len(rows),identical=sum(r['identical']for r in rows),kvm_runs=0)))


if __name__=='__main__':main()
