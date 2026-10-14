"""Verify the complete paired scope and extract the separate-native records."""
from pathlib import Path
import gzip,json,csv,io,re,hashlib
ROOT=Path(__file__).resolve().parents[3]
B=ROOT/'.build/u-scalar-storage-authority-20261014';R=ROOT/'results/u-scalar-storage-authority-20261014'
HERE=Path(__file__).resolve().parent
pairs=json.load(gzip.open(R/'pairs.json.gz','rt'));assert len(pairs)==3
rows=[];gained=set()
for pair in pairs:
    assert hashlib.sha256((B/str(pair['id'])/'original.o').read_bytes()).hexdigest()==pair['object_sha256']
    for arm in ['before','after']:
        label=str(pair['id'])+'-'+arm
        receipt=json.load(gzip.open(R/('scope-'+label+'.json.gz'),'rt'))
        log=gzip.open(R/('scope-'+label+'.verifier.gz'),'rt').read()
        own=any(pair['function'].encode().hex() in line and ' is safe for any args' in line for line in log.splitlines())
        full=receipt['rc']==0
        assert own==full
        if arm=='before':assert not full
        elif full:gained.add(pair['function'])
        message='; '.join(line for line in log.splitlines() if any(text in line for text in [
            'field authority missing','Possibly NULL pointer','must be referenced or trusted','processed ']))
        rows.append(dict(kind='scope',function=pair['function'],arm=arm,rc=receipt['rc'],
            own_admitted=int(own),full_admitted=int(full),added_rows=len(pair['added']),
            message=message,case='',a='',b='',result='',union_word='',flags='',counter='',zeroed=''))
assert gained=={'__x64_sys_arch_prctl','signal_setup_done'}
scope=json.load(gzip.open(R/'scope-command.json.gz','rt'))
assert scope['argv'][scope['argv'].index('-m')+1]=='4096'
records=[]
for arm in ['native','bpf']:
    assert gzip.open(R/('effects-'+arm+'-rc.gz'),'rt').read().strip()=='0'
    text=gzip.open(R/('effects-'+arm+'-records.gz'),'rt').read()
    assert text.endswith('EFFECTS_COMPLETE records=2048\n')
    records.append(list(csv.DictReader(io.StringIO(text.split('EFFECTS_COMPLETE')[0]))))
    serial=gzip.open(R/('effects-'+arm+'-serial.log.gz'),'rt',errors='replace').read()
    assert 'CONTROL_COMPLETE' in serial and 'BUG:' not in serial and 'Oops:' not in serial
assert len(records[0])==2048 and records[0]==records[1]
for row in records[1]:
    rows.append(dict(kind='differential',function='scalar_entry',arm='separate_native_equal',
        rc='',own_admitted='',full_admitted='',added_rows='',message='',**row))
assert json.load(gzip.open(R/'default-lowering-readback.json.gz','rt'))['elf_equal']
assert all(row['equal'] for row in json.load(gzip.open(R/'final-field-tool-readback.json.gz','rt')))
for label,marker in [
    ('host-regions','cases=26'),('host-storage','cases=18'),('locked-query','accepted=4 refused=2'),
    ('host-fields','"controls": 36'),('host-source-stores','"controls": 21'),
    ('host-pointer-facts','passed=55'),('host-storage-compatibility','wrong_bound PASS')]:
    assert marker in gzip.open(R/(label+'.gz'),'rt').read(),label
assert 'AssertionError' in gzip.open(R/'host-before-counterexample.gz','rt').read()
assert all(row['equal'] for row in json.load(gzip.open(R/'executed-artifacts.json.gz','rt')))
with (HERE/'data.csv').open('w',newline='') as output:
    writer=csv.DictWriter(output,fieldnames=rows[0],lineterminator='\n');writer.writeheader();writer.writerows(rows)
assert (HERE/'data.csv').stat().st_size<1_000_000
summary=dict(group='field_authority',size=3,new_bodies=2,new_complete_loads=2,losses=0,
    cleared_field_stops=3,separate_native_records=2048,host_controls=182,annotations_added=0,annotations_total=1)
(R/'readback.json.gz').write_bytes(gzip.compress(json.dumps(summary).encode()))
print(json.dumps(summary))
