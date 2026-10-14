"""Extract the full paired group and separate-native observations."""
from pathlib import Path
import csv, gzip, hashlib, json, re, tarfile
from run import ROOT, B, R, OLD, P, IMAGE

HERE = Path(__file__).resolve().parent
objects = json.load(gzip.open(R / 'objects.json.gz', 'rt'))
assert len(objects) == 38
selection = json.load(gzip.open(R / 'selection.json.gz', 'rt'))
assert len(selection) == 19
rows = []
verdicts = {}
for item in objects:
    folder = B / str(item['id'])
    label = str(item['id']) + '-' + item['arm']
    receipt_name = 'scope-' + label + '.json.gz'
    receipt = json.load(gzip.open(R / receipt_name, 'rt'))
    log = gzip.open(R / ('scope-' + label + '.verifier.gz'), 'rt').read()
    assert not receipt['verifier_log_full']
    target = '__wk_btf_' + item['function'].encode().hex()
    safe = target in re.findall(r"Func#[0-9]+ \('([^']+)'\) is safe for any args that match", log)
    verdicts[(item['function'], item['arm'])] = (safe, receipt['rc'] == 0)
    actual = folder / (item['arm'] + '.o')
    assert hashlib.sha256(actual.read_bytes()).hexdigest() == item['sha256']
    assert actual.read_bytes() == (B / 'guests/scope-fs' / (label + '.o')).read_bytes()
    assert (folder / (item['arm'] + '.fields')).read_bytes() == (B / 'guests/scope-fs' / (label + '.fields')).read_bytes()
    processed = re.findall(r'processed (\d+) insns', log)
    messages = [line for line in log.splitlines() if any(text in line for text in (
        'expected=', 'invalid mem access', 'must be referenced',
        'must point to scalar', 'Caller passes invalid args', 'Possibly NULL'))]
    rows.append(dict(kind='paired_group', function=item['function'], arm=item['arm'],
        rc=receipt['rc'], own_body_admitted=safe, full_load=receipt['rc'] == 0,
        processed=processed[-1] if processed else '', detail='; '.join(messages[-2:]), receipt=receipt_name))
gains = {name for name, arm in verdicts if arm == 'after'
         and verdicts[(name, arm)][0] and not verdicts[(name, 'before')][0]}
assert gains == {'has_pid_permissions'}
assert not any(safe or full for (name, arm), (safe, full) in verdicts.items() if arm == 'before')
assert sum(full for (name, arm), (safe, full) in verdicts.items() if arm == 'after') == 1
changed = []
for before, after in zip(objects[::2], objects[1::2]):
    assert before['function'] == after['function'] and before['arm'] == 'before' and after['arm'] == 'after'
    folder = B / str(before['id'])
    assert (folder / 'before.fields').read_bytes() == (folder / 'after.fields').read_bytes()
    command = json.loads(gzip.open(R / (str(before['id']) + '-paired-body.gz'), 'rt').readline())
    assert command['rc'] == 0
    if before['sha256'] != after['sha256']:
        changed.append(before['function'])
assert changed == ['has_pid_permissions']
facts = json.loads(gzip.open(R / 'source-contracts.gz', 'rt').read().splitlines()[1])
assert facts['inferred'] == 1224 and facts['rounds'] == 12
assert {(row['function'], row['argument'], row['mapped']) for row in facts['selected']} == {
    ('unshare_fd', 1, True), ('has_pid_permissions', 1, True)}
for fact in facts['selected']:
    rows.append(dict(kind='source_fact', function=fact['function'], arm='complete original image',
        detail='argument ' + str(fact['argument']) + ': source address fact; no lifetime', receipt='source-contracts.gz'))
for label in ('before', 'original-0', 'original-7', 'fixture-0', 'fixture-7'):
    prefix = 'controls-' + label
    receipt = json.load(gzip.open(R / (prefix + '.json.gz'), 'rt'))
    log = gzip.open(R / (prefix + '.verifier.gz'), 'rt').read()
    assert receipt['rc'] != 0 and not receipt['verifier_log_full']
    assert 'Caller passes invalid args' in log
    rows.append(dict(kind='load_only_control', function='caller', arm=label, rc=receipt['rc'],
        own_body_admitted=False, full_load=False, detail='rejected before execution', receipt=prefix + '.json.gz'))
paired = []
for arm in ('native', 'after'):
    serial = gzip.open(R / ('fixture-' + arm + '-serial.log.gz'), 'rt').read()
    assert 'CONTROL_COMPLETE' in serial and 'Oops:' not in serial and 'BUG:' not in serial
    assert gzip.open(R / ('fixture-' + arm + '-rc.gz'), 'rt').read().strip() == '0'
    text = gzip.open(R / ('fixture-' + arm + '-records.gz'), 'rt').read()
    assert 'COMPLETED,2048' in text
    records = [line for line in text.splitlines() if line.startswith('RESULT,')]
    assert len(records) == 2048
    paired.append(records)
assert paired[0] == paired[1]
for line in paired[1]:
    rows.append(dict(kind='differential', function='guarded_owner', arm='compiled/native',
        rc=0, own_body_admitted=True, full_load=True, detail=line, receipt='fixture-after-records.gz'))
for key, expected in (('scope', '4096'), ('fixture-native', '1024'), ('fixture-after', '1024'), ('controls', '1024')):
    launch = json.load(gzip.open(R / (key + '-command.json.gz'), 'rt'))
    argv = launch['argv']
    assert argv[argv.index('-m') + 1] == expected and argv[argv.index('-smp') + 1] == '4'
    assert '-enable-kvm' in argv
    identity = json.load(gzip.open(R / 'identity.json.gz', 'rt'))
    image_key = 'native_image' if key == 'fixture-native' else 'image'
    assert launch['image_sha256'] == identity[image_key]['sha256']
assert (B / 'fixture-after.o').read_bytes() == (B / 'guests/fixture-after-fs/program.o').read_bytes()
assert (B / 'fixture-after.fields').read_bytes() == (B / 'guests/fixture-after-fs/fields').read_bytes()
with (HERE / 'data.csv').open('w', newline='') as output:
    fields = ['kind', 'function', 'arm', 'rc', 'own_body_admitted', 'full_load', 'processed', 'detail', 'receipt']
    writer = csv.DictWriter(output, fields, lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
assert (HERE / 'data.csv').stat().st_size <= 1000000
with tarfile.open(R / 'derived-products.tar.gz', 'w:gz') as archive:
    for row in selection:
        folder = B / str(row['id'])
        for path in sorted(folder.iterdir()):
            if path.is_file():
                archive.add(path, arcname=str(path.relative_to(B)))
    for path in sorted(B.iterdir()):
        if path.is_file():
            archive.add(path, arcname=path.name)
with tarfile.open(R / 'retained-tools.tar.gz', 'w:gz') as archive:
    for name in ('before.so', 'types.so', 'source-contracts', 'strip', 'fixture', 'inline', 'bad-calls'):
        archive.add(OLD / name, arcname=name)
    archive.add(ROOT / 'results/u-boundary-nullability-20261014/compiler-controls.tar.gz', arcname='compiler-controls.tar.gz')
    archive.add(P / 'loader', arcname='loader')
    archive.add(P / 'field-tool', arcname='field-tool')
    archive.add(ROOT / '.build/v-typed-entry-group-20261014/driver', arcname='driver')
summary = dict(group=19, paired_body_gains=1, paired_complete_load_gains=1,
               distinct_additional_repairs=0, losses=0, unchanged_objects=18,
               unchanged_authority_tables=19, load_only_negative_controls=4,
               baseline_fixture_refusals=1, fresh_differential_records=2048,
               whole_image_acceptance='pending', new_annotations=0, total_annotations=1)
(R / 'summary.json.gz').write_bytes(gzip.compress(json.dumps(summary).encode()))
print(json.dumps(summary))
