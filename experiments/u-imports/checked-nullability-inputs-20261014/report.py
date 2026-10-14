"""Verify unchanged complete-group verdicts and fresh separate-native records."""
from pathlib import Path
import csv, gzip, hashlib, json, re, tarfile

ROOT = Path('/workspaces/repository')
B = ROOT / '.build/u-checked-nullability-inputs-20261014'
R = ROOT / 'results/u-checked-nullability-inputs-20261014'
HERE = Path(__file__).resolve().parent
rows = []
objects = json.load(gzip.open(R / 'objects.json.gz', 'rt'))
assert len(objects) == 40
for i in range(0, 40, 2):
    assert objects[i]['sha256'] == objects[i + 1]['sha256']
for item in objects:
    prefix = 'scope-' + str(item['id']) + '-' + item['arm']
    receipt = json.load(gzip.open(R / (prefix + '.json.gz'), 'rt'))
    log = gzip.open(R / (prefix + '.verifier.gz'), 'rt').read()
    target = '__wk_btf_' + item['function'].encode().hex()
    safe = re.findall(r"Func#[0-9]+ \('([^']+)'\) is safe for any args that match", log)
    assert not receipt['verifier_log_full'] and receipt['rc'] != 0 and target not in safe
    messages = [line for line in log.splitlines() if any(s in line for s in [
        'expected=', 'invalid mem access', 'must be referenced', 'must point to scalar',
        'fixed memory cannot', 'requires a pointer', 'Caller passes invalid args'])]
    rows.append(dict(kind='group', function=item['function'], arm=item['arm'],
                     rc=receipt['rc'], own_body_admitted=False, full_load=False,
                     detail='; '.join(messages[-2:]), receipt=prefix + '.json.gz'))
before = gzip.open(R / 'controls-before.gz', 'rt').read()
after = gzip.open(R / 'controls-after.gz', 'rt').read()
assert json.loads(before.splitlines()[0])['rc'] != 0 and 'optimization_nonnull' in before
assert json.loads(after.splitlines()[0])['rc'] == 0
assert json.loads(after.splitlines()[1])['controls'] == 47
rows.append(dict(kind='host_counterexample', function='optimization_nonnull', arm='before/after',
                 rc=0, detail='optimization attribute alone: trusted contract present/absent; 47 controls pass',
                 receipt='controls-before.gz; controls-after.gz'))
paired = []
for arm in ['native', 'after']:
    text = gzip.open(R / ('fixture-' + arm + '-records.gz'), 'rt').read()
    assert gzip.open(R / ('fixture-' + arm + '-rc.gz'), 'rt').read().strip() == '0'
    assert 'COMPLETED,2048' in text
    records = [line.strip() for line in text.splitlines() if line.startswith('RESULT,')]
    assert len(records) == 2048
    paired.append(records)
assert paired[0] == paired[1]
log = gzip.open(R / 'fixture-after-verifier.gz', 'rt').read()
assert "Func#2 ('guarded_owner') is safe for any args that match" in log
assert 'processed 49 insns' in log
for line in paired[1]:
    rows.append(dict(kind='differential', function='guarded_owner', arm='compiled/native', rc=0,
                     own_body_admitted=True, full_load=True, detail=line, receipt='fixture-after-records.gz'))
fields = ['kind', 'function', 'arm', 'rc', 'own_body_admitted', 'full_load', 'detail', 'receipt']
with (HERE / 'data.csv').open('w', newline='') as stream:
    writer = csv.DictWriter(stream, fields, lineterminator='\n'); writer.writeheader(); writer.writerows(rows)
assert (HERE / 'data.csv').stat().st_size <= 1000000
identity = {}
image = ROOT / '.build/p-native-unused-bulk-20261014/image'
p = ROOT / '.build/wk-busybox-open-scope-20261014T144219Z'
for name, path in [('image', image / 'arch/x86/boot/bzImage'), ('btf', image / 'vmlinux'),
                   ('native_image', ROOT / '.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage'),
                   ('before_plugin', B / 'before.so'), ('after_plugin', B / 'types.so'), ('loader', p / 'loader')]:
    identity[name] = dict(path=str(path), sha256=hashlib.file_digest(path.open('rb'), 'sha256').hexdigest())
(R / 'identity.json.gz').write_bytes(gzip.compress(json.dumps(identity).encode()))
with tarfile.open(R / 'derived-products.tar.gz', 'w:gz') as archive:
    for folder in B.iterdir():
        if folder.is_dir() and (folder / 'after.o').is_file():
            for path in sorted(folder.iterdir()):
                if path.is_file(): archive.add(path, arcname=str(path.relative_to(B)))
    for path in [B / 'fixture.bc', B / 'fixture.o', B / 'before.so', B / 'types.so']:
        archive.add(path, arcname=path.name)
with tarfile.open(R / 'compiler-controls.tar.gz', 'w:gz') as archive:
    for name in ['source', 'baseline-header.h', 'controls-before', 'controls-after']:
        archive.add(B / name, arcname=name)
print(json.dumps(dict(group=20, own_body_gains=0, full_load_gains=0, losses=0,
                      identical_objects=20, host_controls=47, differential=2048)))
