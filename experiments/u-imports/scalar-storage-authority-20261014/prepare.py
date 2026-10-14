"""Pair authority tables for all three current failures; keep WK ELFs exact."""
from pathlib import Path
import gzip, json, subprocess, hashlib, sys
ROOT=Path(__file__).resolve().parents[3]
B=ROOT/'.build/u-scalar-storage-authority-20261014'
R=ROOT/'results/u-scalar-storage-authority-20261014'
IMAGE=ROOT/'.build/p-trace-bindings-bulk-20261014/image'
sys.path.insert(0,str(ROOT/'experiments/wk-whole-kernel'))
from verdict_protocol import btf_strings
rows=json.load(gzip.open(R/'selection.json.gz','rt'));assert len(rows)==3
header=b'function\tbtf_id\toffset\tsize\n'
pairs=[]
for row in rows:
    d=B/str(row['id'])
    args=list(map(str,[B/'field-tool','--input',d/'early.bc','--btf',IMAGE/'vmlinux',
        '--table',d/'after.scalar','--load-table',d/'source.fields','--report',d/'after.sites']))
    result=subprocess.run(args,capture_output=True)
    (R/(str(row['id'])+'-source-fields.gz')).write_bytes(gzip.compress(
        json.dumps(dict(argv=args,rc=result.returncode)).encode()+b'\n'+result.stdout+result.stderr))
    result.check_returncode()
    names=btf_strings((d/'original.o').read_bytes())
    def named(line):
        return line and line!=header.strip() and (
            line.split()[0] in names or b'__wk_btf_'+line.split()[0].hex().encode() in names)
    before={line for line in (d/'before.fields').read_bytes().splitlines() if named(line)}
    derived={line for line in (d/'source.fields').read_bytes().splitlines() if named(line)}
    after=before|derived
    (d/'after.fields').write_bytes(header+b''.join(line+b'\n' for line in sorted(after)))
    pair=dict(function=row['function'],id=row['id'],object_sha256=hashlib.sha256(
        (d/'original.o').read_bytes()).hexdigest(),before_rows=len(before),after_rows=len(after),
        added=[line.decode() for line in sorted(after-before)])
    pairs.append(pair);print(pair,flush=True)
(R/'pairs.json.gz').write_bytes(gzip.compress(json.dumps(pairs).encode()))
