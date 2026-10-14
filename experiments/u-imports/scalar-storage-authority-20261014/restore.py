"""Restore only the three field-authority roots from WK163005's cache."""
from pathlib import Path
import gzip,json,zipfile,re,hashlib,sys
ROOT=Path(__file__).resolve().parents[3]
B=ROOT/'.build/u-scalar-storage-authority-20261014';R=ROOT/'results/u-scalar-storage-authority-20261014'
W=ROOT/'results/wk-busybox-open-scope-20261014T163005Z';CACHE=ROOT/'results/wk-cache'
sys.path.insert(0,str(ROOT/'experiments/wk-whole-kernel'))
from verdict_protocol import btf_strings
B.mkdir(exist_ok=True);R.mkdir(exist_ok=True)
rows=[json.loads(line) for line in gzip.open(W/'per-function.jsonl.gz','rt')]
rows=[row for row in rows if row.get('owner')=='U' and row.get('normalized_cause','').startswith('field_authority:')]
assert len(rows)==3
selected={str(row['id']):row for row in rows};found={}
for key in json.load(gzip.open(CACHE/'manifests/wk-busybox-open-scope-20261014T163005Z.json.gz','rt'))['records']:
    with zipfile.ZipFile(CACHE/'records'/key[:2]/(key+'.zip')) as archive:
        recipe=json.loads(archive.read('record.json')).get('recipe',{})
        if recipe.get('kind')!='lower/idioms':continue
        command=json.loads(gzip.decompress(archive.read('log.gz')).split(b'\n',1)[0])
        match=re.search(r'/(loads|source-units)/(\d+)/idioms.bc$',command['argv'][-1])
        if not match or match[2] not in selected:continue
        ident=match[2]
        if ident in found and match[1]!='loads':continue
        directory=B/ident;directory.mkdir(exist_ok=True)
        blob=recipe['inputs']['unit'];data=gzip.decompress((CACHE/'blobs'/blob[:2]/(blob+'.gz')).read_bytes())
        assert hashlib.sha256(data).hexdigest()==blob
        (directory/'early.bc').write_bytes(data);found[ident]=dict(record=key,input=blob,argv=command['argv'])
assert set(found)==set(selected)
protocol=json.load(gzip.open(W/'verdict-cache-inputs.json.gz','rt'))
all_fields=gzip.decompress((W/'field-authority.tsv.gz').read_bytes());header=b'function\tbtf_id\toffset\tsize\n'
for ident in selected:
    directory=B/ident;blob=protocol['objects'][ident]
    data=gzip.decompress((CACHE/'blobs'/blob[:2]/(blob+'.gz')).read_bytes())
    assert hashlib.sha256(data).hexdigest()==blob
    (directory/'original.o').write_bytes(data);names=btf_strings(data)
    fields={line for line in all_fields.splitlines() if line and line!=header.strip() and (
        line.split()[0] in names or b'__wk_btf_'+line.split()[0].hex().encode() in names)}
    (directory/'before.fields').write_bytes(header+b''.join(line+b'\n' for line in sorted(fields)))
    found[ident]['object']=blob
(R/'selection.json.gz').write_bytes(gzip.compress(json.dumps(rows).encode()))
(R/'prefixes.json.gz').write_bytes(gzip.compress(json.dumps(found).encode()))
