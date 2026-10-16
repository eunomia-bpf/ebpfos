#!/usr/bin/env python3
"""Exact same-run receipts recover failed inputs; ambiguity never selects one."""
import gzip,hashlib,json,tempfile,zipfile
from pathlib import Path
from module_recover import recover,Cache

def main():
    with tempfile.TemporaryDirectory()as directory:
        root=Path(directory);run=root/'measured';run.mkdir();cache=Cache(root/'cache',run)
        members=[dict(function=name,id=i,member=f'units/{i}.bc.gz',compiled=name!='uncompiled',
            status='not_compiled'if name=='uncompiled'else'missing',ir_sha256='',compressed_bytes=0,
            own_body_admitted=False)for i,name in enumerate(['failed','ambiguous','uncompiled'])]
        source_rows=[dict(function=r['function'],id=r['id'],input_ir_hash='input-'+r['function'])for r in members]
        (run/'per-function.jsonl.gz').write_bytes(gzip.compress(''.join(json.dumps(r)+'\n'for r in source_rows).encode()))
        with zipfile.ZipFile(run/'module-sources.zip','w')as z:z.writestr('manifest.json',json.dumps(members))
        original=hashlib.sha256((run/'module-sources.zip').read_bytes()).hexdigest()
        for number,(name,body)in enumerate([('failed',b'exact failed typed body'),('ambiguous',b'one'),('ambiguous',b'two')]):
            row=next(r for r in source_rows if r['function']==name)
            unit=cache.blob(body);key=hashlib.sha256(str(number).encode()).hexdigest()
            cache.put(key,dict(kind='function-compilation',row=dict(row,compiled=True),
                origin=str(run),outputs=dict(unit=unit,object='another pipeline stage')))
        cache.close(complete=True)
        result=recover(run,root/'cache',root/'recovered')
        assert (result['recovered'],result['retained'],result['missing'],result['not_compiled'])==(1,1,1,1),result
        assert result['ambiguous_final_units']==1
        assert hashlib.sha256((run/'module-sources.zip').read_bytes()).hexdigest()==original
        with zipfile.ZipFile(root/'recovered/module-sources.zip')as z:
            assert gzip.decompress(z.read('units/0.bc.gz'))==b'exact failed typed body'
            assert len(json.loads(z.read('manifest.json')))==3
        print('same-run rejected body recovered; ambiguous/uncompiled stay explicit; source archive unchanged')
if __name__=='__main__':main()
