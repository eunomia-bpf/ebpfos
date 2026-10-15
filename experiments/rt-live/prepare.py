#!/usr/bin/env python3
"""Package WK-admitted members without symbol-specific wrappers or rules."""
import argparse,gzip,json,subprocess
from pathlib import Path

def read(path):
 data=path.read_bytes();return gzip.decompress(data) if path.suffix=='.gz' else data

def main():
 p=argparse.ArgumentParser();p.add_argument('--verdict',type=Path,action='append',required=True);p.add_argument('--units',type=Path,required=True);p.add_argument('--unit-manifest',type=Path);p.add_argument('--tool',type=Path,required=True);p.add_argument('--btf',type=Path,required=True);p.add_argument('--elf-plugin',type=Path,required=True);p.add_argument('--field-tool',type=Path,required=True);p.add_argument('--work',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
 work=a.work.resolve();out=a.out.resolve();work.mkdir(parents=True,exist_ok=True);out.mkdir(parents=True,exist_ok=True)
 selected={}
 for table in a.verdict:
  for row in map(json.loads,read(table).decode().splitlines()):
   if row.get('own_body_verdict')=='admitted':selected[row['function']]=dict(row,verdict_table=str(table.resolve()))
 # WK row IDs belong to a run. Join saved artifacts by symbol when consuming
 # another run's verdicts; the source/layout checks and fresh load still apply.
 artifacts={r['function']:r for r in json.loads(read(a.unit_manifest))} if a.unit_manifest else None
 reports=[]
 for symbol,row in selected.items():
  uid=str(int(row['id']));folder=work/'adapters'/uid;folder.mkdir(parents=True,exist_ok=True)
  report=dict(id=row['id'],function=symbol,verdict_table=row['verdict_table'],status='compiled_ir_unavailable',verified=False,activated=False)
  artifact=artifacts.get(symbol) if artifacts is not None else row
  source=a.units/artifact.get('unit',str(int(artifact['id']))+'.bc') if artifact else None
  report['source_unit']=str(source.resolve()) if source else ''
  report['source_compiled_run']=artifact.get('compiled_run','') if artifact else ''
  if source is None or not source.exists():
   reports.append(report);continue
  if source.suffix=='.gz':
   # Selected unit artifacts can outlive WK's scratch tree in compressed form.
   # Materialize only this source member, never the canonical linked IR.
   try:data=gzip.decompress(source.read_bytes())
   except (OSError,EOFError) as error:
    report.update(status='source_ir_read_failed',error=str(error));reports.append(report);continue
   source=folder/'input.bc';source.write_bytes(data)
  commands=[]
  def command(args):
   args=list(map(str,args));r=subprocess.run(args,capture_output=True);commands.append(dict(argv=args,rc=r.returncode,output=(r.stdout+r.stderr).decode(errors='replace')));return r.returncode
  (folder/'report.json').unlink(missing_ok=True)
  rc=command([a.tool.resolve(),source.resolve(),a.btf.resolve(),symbol,folder/'entry.bc',folder/'report.json'])
  if (folder/'report.json').exists():
   try:report.update(json.loads((folder/'report.json').read_text()))
   except (UnicodeDecodeError,json.JSONDecodeError) as error:
    report.update(status='generator_report_failed',error=str(error));rc=1
  else:report.update(status='generator_failed')
  if not rc:
   for version in [1,2]:
    current=folder/'entry.bc'
    if version==2:
     current=folder/'version2.bc'
     if command(['opt-18','-passes=default<O3>,verify',folder/'entry.bc','-o',current]):rc=1;break
    for argv in [
      ['opt-18','-mtriple=bpf','-load-pass-plugin='+str(a.elf_plugin.resolve()),'-passes=ebpfos-component-elf,verify',current,'-o',folder/f'final{version}.bc'],
      ['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',folder/f'final{version}.bc','-o',folder/f'candidate{version}.o'],
      [a.field_tool.resolve(),'--input',folder/f'final{version}.bc','--btf',a.btf.resolve(),'--table',folder/f'scalar{version}.tsv','--report',folder/f'writes{version}.tsv','--load-table',folder/f'fields{version}.tsv']]:
     rc=command(argv)
     if rc:break
    if rc:break
   report['status']='emission_or_fields_failed' if rc else 'emitted'
  reports.append(report)
  (out/(uid+'-commands.json.gz')).write_bytes(gzip.compress(json.dumps(commands).encode()))
 (out/'reports.json.gz').write_bytes(gzip.compress(json.dumps(reports).encode()))
 emitted=[r for r in reports if r['status']=='emitted']
 if emitted:
  largest=max((work/'adapters'/str(r['id'])/f'candidate{v}.o').stat().st_size for r in emitted for v in [1,2])
  fields=max(len((work/'adapters'/str(r['id'])/f'fields{v}.tsv').read_text().splitlines()) for r in emitted for v in [1,2])
  # ELF extent sizes owned buffers. This does not change verifier work limits.
  (work/'live_limits.h').write_text(f'#define EBPFOS_LIVE_MAX_INSNS {(largest+7)//8}\n#define EBPFOS_LIVE_MAX_FUNCTIONS {max(1,largest//8)}\n#define EBPFOS_LIVE_MAX_FIELDS {max(1,fields)}\n#define EBPFOS_PROGRAM_BATCH_CAPACITY 2\n')
 print(json.dumps(dict(selected=len(reports),emitted=len(emitted))),flush=True)
if __name__=='__main__':main()
