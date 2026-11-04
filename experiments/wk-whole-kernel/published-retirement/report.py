#!/usr/bin/env python3
"""Extract the observed cleanup-order mistake without rerunning deletion."""
import argparse,csv,gzip,io,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def report(raw):
 repair=json.loads(gzip.decompress((raw/'repair.json.gz').read_bytes()));space=json.loads(gzip.decompress((raw/'space.json.gz').read_bytes()))
 rows=[dict(metric='retired_output_trees',value=len(repair['removed']),unit='directories',scope='units, objects and load-objects in two already-published completed runs'),dict(metric='net_shared_free_space_change',value=repair['reclaimed_bytes'],unit='bytes',scope='measured during repair; concurrent filesystem writers were not controlled'),dict(metric='sampled_used_space',value=space['used_percent'],unit='percent',scope=space['scope']+'; '+space['utc']),dict(metric='sampled_free_space',value=space['free_bytes'],unit='bytes',scope=space['scope']),dict(metric='new_KVM_boots',value=0,unit='boots',scope='host file-retirement diagnostic only; no compiler/verifier result changes')]
 stream=io.StringIO(newline='');writer=csv.DictWriter(stream,fieldnames=['metric','value','unit','scope'],lineterminator='\n');writer.writeheader();writer.writerows(rows);data=stream.getvalue().encode()
 text=(f'A WK cleanup incorrectly kept cache-linked generated output trees as durable inputs; the existing preservation helper consequently copied their data onto the shared volume. Correcting the keep set retires {len(repair["removed"])} completed units/objects/load-objects trees before preserving inputs, matching the normal batch retirement order. Shared free space rose by {repair["reclaimed_bytes"]/1e9:.2f}GB during repair; the later sample is {space["used_percent"]:.2f}% used, with concurrent writers uncontrolled. Frozen compilers, cache blobs, compressed input/timing/verdict tables and admitted-source archives remain. No compiler/verifier result changed; zero new KVM boots. [CSV](wk-retirement-order-20261020.csv); raw `{raw.relative_to(ROOT)}/`.\n')
 destination=ROOT/'archive/history/wk-runs';(destination/'wk-retirement-order-20261020.md').write_text(text);(destination/'wk-retirement-order-20261020.csv').write_bytes(data)
 for name,body in [('analysis.md.gz',text.encode()),('report.csv.gz',data),('executed-report.py.gz',Path(__file__).read_bytes())]:(raw/name).write_bytes(gzip.compress(body))
 print(text,end='')
if __name__=='__main__':p=argparse.ArgumentParser(description=__doc__);p.add_argument('raw',type=Path);report(p.parse_args().raw.resolve())
