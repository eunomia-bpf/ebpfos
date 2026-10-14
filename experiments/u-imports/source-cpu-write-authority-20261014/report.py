from pathlib import Path
import gzip,json,csv,io,re,hashlib
ROOT=Path('/workspaces/repository');B=ROOT/'.build/u-open-obligations-20261014';R=ROOT/'results/u-open-obligations-20261014';S=Path(__file__).resolve().parent
pairs=json.load(gzip.open(R/'authority-pairs.json.gz','rt'));assert len(pairs)==7
rows=[];gains=0
for x in pairs:
 assert hashlib.sha256((B/str(x['id'])/'original.o').read_bytes()).hexdigest()==x['object_sha256']
 for arm in ['before','after']:
  label=str(x['id'])+'-'+arm;receipt=json.load(gzip.open(R/('scope-'+label+'.json.gz'),'rt'));log=gzip.decompress((R/('scope-'+label+'.verifier.gz')).read_bytes()).decode();own=any(x['function'].encode().hex() in z and ' is safe for any args' in z for z in log.splitlines());full=receipt['rc']==0
  if full:assert own
  message='; '.join(z for z in log.splitlines() if 'field authority missing' in z or 'must be referenced or trusted' in z or 'processed ' in z)
  rows.append(dict(kind='scope',function=x['function'],arm=arm,rc=receipt['rc'],own_admitted=int(own),full_admitted=int(full),added_rows=len(x['added']),message=message,case='',a='',b='',result='',output0='',output1=''))
  if arm=='before':assert not full
  else:gains+=full
assert gains==1
left=list(csv.DictReader(io.StringIO(gzip.decompress((R/'words-native-words.csv.gz').read_bytes()).decode())));right=list(csv.DictReader(io.StringIO(gzip.decompress((R/'words-bpf-words.csv.gz').read_bytes()).decode())));assert len(left)==2048 and left==right
for arm in ['native','bpf']:
 serial=gzip.decompress((R/('words-'+arm+'-serial.log.gz')).read_bytes()).decode(errors='replace') if (R/('words-'+arm+'-serial.log.gz')).exists() else ''
 assert 'BUG:' not in serial and 'Oops:' not in serial
for x in right:rows.append(dict(kind='differential',function='store_words',arm='separate_native_equal',rc='',own_admitted='',full_admitted='',added_rows='',message='',**x))
with (S/'data.csv').open('w',newline='') as f:
 writer=csv.DictWriter(f,fieldnames=rows[0].keys(),lineterminator='\n');writer.writeheader();writer.writerows(rows)
summary=dict(group='field_authority',size=7,new_own_bodies=1,new_complete_loads=1,cleared_first_stops=3,differential_records=2048,production_annotations_added=0,production_annotations_existing=1,test_tags_added_then_removed=1)
(R/'readback.json.gz').write_bytes(gzip.compress(json.dumps(summary).encode()));print(json.dumps(summary));assert (S/'data.csv').stat().st_size<1000000
