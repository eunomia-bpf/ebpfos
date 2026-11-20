"""Read saved context-repair preparation outcomes without a private compiler copy."""
from pathlib import Path
import csv,gzip,json,sys
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT))
from runtime.measure.measurement import table

def retained_image():
 retained=ROOT/'experiments/p-asm-files/context-transfer-20261018/retained.csv'
 records=list(csv.DictReader(retained.open()))
 elf=next(r for r in records if r['role']=='produced_image'and r['path'].endswith('/vmlinux'))
 image=ROOT/elf['path']
 return image.parent,retained

def main():
 state=json.loads((ROOT/'.build/wk-whole-kernel/context-readmission-current.json').read_text())
 raw,out=Path(state['raw']),Path(state['out'])
 rows=list(csv.DictReader((out/'preparation.csv').open()))
 command=raw/'prepare-command.json.gz'
 envelope=json.loads(gzip.decompress(command.read_bytes()).split(b'\n',1)[0]) if command.is_file() else {}
 summary=dict(selected=len(rows),emitted=sum(r['status']=='emitted' for r in rows),
  refused=sum(r['status']!='emitted' for r in rows),compiler_command_rc=envelope.get('rc'),
  elapsed_ns=envelope.get('elapsed_ns'),new_compiler_calls=0,KVM_calls=0,
  scope='saved preparation records; no new source copy, compilation or execution')
 table(out,'counts',[summary]);print(json.dumps(summary),flush=True)

if __name__=='__main__':main()
