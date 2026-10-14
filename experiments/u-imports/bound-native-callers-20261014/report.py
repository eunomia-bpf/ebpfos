"""Extract named admission, invalid caller refusals, and complete execution pairs."""
from pathlib import Path
import csv, gzip, json, re, hashlib, tarfile
ROOT = Path('/workspaces/repository')
B = ROOT / '.build/u-bound-native-callers-20261014'
R = ROOT / 'results/u-bound-native-callers-20261014'
OUT = Path(__file__).resolve().parent
rows = []; verdicts = {}
objects = json.load(gzip.open(R / 'objects.json.gz', 'rt'))
for item in objects:
    prefix = 'complete-' + str(item['id']) + '-' + item['arm']
    receipt = json.load(gzip.open(R / (prefix + '.json.gz'), 'rt'))
    log = gzip.open(R / (prefix + '.verifier.gz'), 'rt').read()
    lib = gzip.open(R / (prefix + '.load.log.gz'), 'rt').read()
    assert not receipt['verifier_log_full']
    assert 'not found in kernel or module BTFs' not in lib
    target = '__wk_btf_' + item['function'].encode().hex()
    safe = re.findall(r"Func#[0-9]+ \('([^']+)'\) is safe for any args that match", log)
    own = target in safe
    verdicts[(item['function'], item['arm'])] = (own, receipt['rc'] == 0)
    messages = [line for line in log.splitlines() if any(s in line for s in ['expected=', 'invalid mem access', 'must be referenced', 'must point to scalar', 'fixed memory cannot', 'misaligned access'])]
    rows.append(dict(kind='group', function=item['function'], arm=item['arm'], rc=receipt['rc'], own_body_admitted=own, full_load=receipt['rc'] == 0, typed_producer=item['typed_producer'], instructions=receipt['load_instructions'], detail='; '.join(messages[-2:]), receipt='results/u-bound-native-callers-20261014/' + prefix + '.json.gz'))
gains = {name for name, arm in verdicts if arm == 'after' and verdicts[(name, arm)][0] and not verdicts[(name, 'before')][0]}
assert gains == {'futex_exec_release', 'futex_exit_release'}
assert sum(full for (name, arm), (own, full) in verdicts.items() if arm == 'after') == 2
assert all(not verdicts[(name, 'before')][0] for name in gains)
for item in json.load(gzip.open(R / 'negative-objects.json.gz', 'rt')):
    prefix = 'negative-' + item['id'] + '-after'
    receipt = json.load(gzip.open(R / (prefix + '.json.gz'), 'rt'))
    log = gzip.open(R / (prefix + '.verifier.gz'), 'rt').read()
    assert receipt['rc'] != 0 and 'Caller passes invalid args' in log
    rows.append(dict(kind='invalid_caller', function=item['function'], arm=item['kind'], rc=receipt['rc'], own_body_admitted=False, full_load=False, detail='load only; NULL/scalar cannot satisfy required typed argument', receipt='results/u-bound-native-callers-20261014/' + prefix + '.json.gz'))
paired = []
for label in ['execution-native', 'execution-bpf-matching-library']:
    text = gzip.open(R / (label + '-records.gz'), 'rt').read()
    assert gzip.open(R / (label + '-rc.gz'), 'rt').read().strip() == '0'
    assert 'COMPLETED,2048' in text
    records = [line.strip() for line in text.splitlines() if line.startswith('RESULT,')]
    assert len(records) == 2048
    paired.append(records)
assert paired[0] == paired[1]
for line in paired[1]:
    rows.append(dict(kind='differential', function='futex_exec_release', arm='compiled/native', rc=0, detail=line, receipt='results/u-bound-native-callers-20261014/execution-bpf-matching-library-records.gz'))
fields = ['kind', 'function', 'arm', 'rc', 'own_body_admitted', 'full_load', 'typed_producer', 'instructions', 'detail', 'receipt']
with (OUT / 'data.csv').open('w', newline='') as stream:
    writer = csv.DictWriter(stream, fields, lineterminator='\n'); writer.writeheader(); writer.writerows(rows)
assert (OUT / 'data.csv').stat().st_size < 1000000
identity = {}
for name, path in [('image', ROOT / '.build/p-formatted-bindings-20261014/image/arch/x86/boot/bzImage'), ('btf', ROOT / '.build/p-formatted-bindings-20261014/image/vmlinux'), ('native_image', ROOT / '.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage'), ('baseline_driver', ROOT / '.build/v-typed-entry-group-20261014/driver-baseline'), ('typed_driver', ROOT / '.build/v-typed-entry-group-20261014/driver'), ('final_name_plugin', ROOT / '.build/u-literal-native-imports-20261014/after.so'), ('loader', ROOT / '.build/wk-busybox-open-scope-20261014T125904Z/loader'), ('libbpf', ROOT / '.build/p-formatted-bindings-20261014/image/tools/bpf/resolve_btfids/libbpf/libbpf.a')]:
    identity[name] = dict(path=str(path), sha256=hashlib.file_digest(path.open('rb'), 'sha256').hexdigest())
(R / 'identity.json.gz').write_bytes(gzip.compress(json.dumps(identity).encode()))
with tarfile.open(R / 'derived-products.tar.gz', 'w:gz') as archive:
    for folder in B.iterdir():
        if folder.is_dir() and (folder / 'after.o').is_file():
            for path in sorted(folder.iterdir()):
                if path.is_file(): archive.add(path, arcname=str(path.relative_to(B)))
    for path in [B / 'execute-native', B / 'execute-bpf', B / 'module/oracle.ko']:
        archive.add(path, arcname=str(path.relative_to(B)))
print(json.dumps(dict(group=11, own_body_gains=2, full_load_gains=2, invalid_callers=4, differential=2048)))
