"""Extract the complete ownership pair and separate-native observations."""
from pathlib import Path
import csv, gzip, hashlib, json, re, tarfile

ROOT = Path('/workspaces/repository')
B = ROOT / '.build/u-guarded-object-inputs-20261014'
R = ROOT / 'results/u-guarded-object-inputs-20261014'
HERE = Path(__file__).resolve().parent
rows = []
objects = json.load(gzip.open(R / 'objects.json.gz', 'rt'))
assert len(objects) == 40
for item in objects:
    prefix = 'scope-' + str(item['id']) + '-' + item['arm']
    receipt = json.load(gzip.open(R / (prefix + '.json.gz'), 'rt'))
    log = gzip.open(R / (prefix + '.verifier.gz'), 'rt').read()
    assert not receipt['verifier_log_full']
    target = '__wk_btf_' + item['function'].encode().hex()
    own = target in re.findall(r"Func#[0-9]+ \('([^']+)'\) is safe for any args that match", log)
    assert not own and receipt['rc'] != 0
    messages = [line for line in log.splitlines() if any(s in line for s in [
        'expected=', 'invalid mem access', 'must be referenced', 'must point to scalar',
        'fixed memory cannot', 'requires a pointer', 'Caller passes invalid args'])]
    rows.append(dict(kind='group', function=item['function'], arm=item['arm'],
                     rc=receipt['rc'], own_body_admitted=own, full_load=False,
                     detail='; '.join(messages[-2:]), receipt=prefix + '.json.gz'))
changed = [objects[i]['function'] for i in range(0, 40, 2)
           if objects[i]['sha256'] != objects[i + 1]['sha256']]
assert changed == ['free_uid']
for label in ['before', 'invalid']:
    prefix = 'fixture-controls-' + label
    receipt = json.load(gzip.open(R / (prefix + '.json.gz'), 'rt'))
    log = gzip.open(R / (prefix + '.verifier.gz'), 'rt').read()
    assert receipt['rc'] != 0 and 'Caller passes invalid args' in log
    rows.append(dict(kind='control', function='guarded_owner', arm=label,
                     rc=receipt['rc'], full_load=False, own_body_admitted=False,
                     detail='load only; caller fails checked object contract',
                     receipt=prefix + '.json.gz'))
prefix = 'null-caller-null'
receipt = json.load(gzip.open(R / (prefix + '.json.gz'), 'rt'))
log = gzip.open(R / (prefix + '.verifier.gz'), 'rt').read()
assert receipt['rc'] != 0 and 'max struct nesting depth exceeded' in log
assert 'R1=trusted_ptr_or_null_user_struct' in log
rows.append(dict(kind='source_null_caller', function='free_uid', arm='after',
                 rc=receipt['rc'], full_load=False, own_body_admitted=False,
                 detail='NULL contract passes; native spinlock argument scalar-only nesting rejects',
                 receipt=prefix + '.json.gz'))
paired = []
for label in ['native', 'after']:
    text = gzip.open(R / ('fixture-' + label + '-records.gz'), 'rt').read()
    assert gzip.open(R / ('fixture-' + label + '-rc.gz'), 'rt').read().strip() == '0'
    assert 'COMPLETED,2048' in text
    records = [line.strip() for line in text.splitlines() if line.startswith('RESULT,')]
    assert len(records) == 2048
    paired.append(records)
assert paired[0] == paired[1]
log = gzip.open(R / 'fixture-after-verifier.gz', 'rt').read()
assert "Func#2 ('guarded_owner') is safe for any args that match" in log
assert 'processed 49 insns' in log
for line in paired[1]:
    rows.append(dict(kind='differential', function='guarded_owner', arm='compiled/native',
                     rc=0, own_body_admitted=True, full_load=True, detail=line,
                     receipt='fixture-after-records.gz'))
fields = ['kind', 'function', 'arm', 'rc', 'own_body_admitted', 'full_load', 'detail', 'receipt']
with (HERE / 'data.csv').open('w', newline='') as stream:
    writer = csv.DictWriter(stream, fields, lineterminator='\n')
    writer.writeheader(); writer.writerows(rows)
assert (HERE / 'data.csv').stat().st_size <= 1000000
identity = {}
image = ROOT / '.build/p-native-unused-bulk-20261014/image'
p = ROOT / '.build/wk-busybox-open-scope-20261014T144219Z'
for name, path in [('image', image / 'arch/x86/boot/bzImage'), ('btf', image / 'vmlinux'),
                   ('native_image', ROOT / '.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage'),
                   ('before_plugin', B / 'before.so'), ('after_plugin', B / 'types.so'),
                   ('loader', p / 'loader'),
                   ('libbpf', image / 'tools/bpf/resolve_btfids/libbpf/libbpf.a')]:
    identity[name] = dict(path=str(path), sha256=hashlib.file_digest(path.open('rb'), 'sha256').hexdigest())
(R / 'identity.json.gz').write_bytes(gzip.compress(json.dumps(identity).encode()))
with tarfile.open(R / 'derived-products.tar.gz', 'w:gz') as archive:
    for folder in B.iterdir():
        if folder.is_dir() and (folder / 'after.o').is_file():
            for path in sorted(folder.iterdir()):
                if path.is_file(): archive.add(path, arcname=str(path.relative_to(B)))
    for path in B.iterdir():
        if path.is_file() and path.suffix in ['.bc', '.ll', '.o', '.fields', '.sites', '.scalar', '.so']:
            archive.add(path, arcname=path.name)
    for path in [B / 'execute-native', B / 'execute-bpf', B / 'module/oracle.ko']:
        archive.add(path, arcname=str(path.relative_to(B)))
with tarfile.open(R / 'compiler-controls.tar.gz', 'w:gz') as archive:
    for name in ['source', 'baseline-source', 'controls', 'controls-final', 'controls-complete', 'controls-try-context']:
        archive.add(B / name, arcname=name)
print(json.dumps(dict(group=20, own_body_gains=0, full_load_gains=0,
                      changed_objects=changed, host_controls=47, differential=2048)))
