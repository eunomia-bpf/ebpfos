"""Select existing checked native declarations for actual scoped load refusals.

This is build-input selection only. Ordinary compilation, stock verification,
current-image prototype matching and runtime context checks still decide admission.
"""
import csv,gzip,json,re,subprocess
from collections import defaultdict
from pathlib import Path

REGISTRATIONS={'NATIVE_FUNCTION','NATIVE_INLINE_FUNCTION','NATIVE_STATIC_CALL'}
def records(text):
 for line in text.splitlines():
  match=re.fullmatch(r'\s*(NATIVE_\w+)\((.*)\)\s*',line)
  if match:yield line,match[1],[v.strip().strip('"')for v in match[2].split(',')]

def select_imports(base,catalog,failures,defined):
 """Keep full metadata and refuse missing/ambiguous declarations or providers."""
 wanted=defaultdict(set)
 for rows in failures:
  for row in rows:
   for match in re.finditer(r"failed to find BTF for extern '([^']+)'",row.get('reason','')):
    wanted[match[1]].add(row['function'])
 entries=defaultdict(list);parsed=list(records(catalog));already={p[0]for _,k,p in records(base)if k in REGISTRATIONS}
 for line,kind,parts in parsed:
  if kind in REGISTRATIONS:entries[parts[0]].append((line,kind,parts))
 selected={};report=[]
 for name,roots in sorted(wanted.items()):
  declarations=entries[name];row=dict(function=name,roots=';'.join(sorted(roots)),affected=len(roots),status='',entry='',flags='')
  if name in already:row['status']='already_declared'
  elif len(declarations)!=1:row['status']='missing_checked_declaration'if not declarations else'ambiguous_checked_declaration'
  else:
   _,_,parts=declarations[0];row.update(entry=parts[1],flags=parts[-1]);row['status']='selected'if parts[1]in defined else'checked_provider_not_in_current_image'
   if row['status']=='selected':selected[name]=parts[1]
  report.append(row)
 additions=[]
 for line,kind,parts in parsed:
  if kind in REGISTRATIONS:
   if parts[0]in selected:additions.append(line)
  elif kind=='NATIVE_ALIAS':
   if parts[1]in selected.values():additions.append(line)
  elif parts[0]in set(selected)|set(selected.values()):additions.append(line)
 return base.rstrip()+'\n\n'+'\n'.join(additions)+'\n',report

def prepare_imports(base,catalog,receipts,image,out):
 base,catalog,image,out=map(Path,[base,catalog,image,out]);out.mkdir(parents=True,exist_ok=True)
 failures=[]
 for path in receipts:
  path=Path(path);data=path.read_bytes();rows=json.loads(gzip.decompress(data)if path.suffix=='.gz'else data)
  if not isinstance(rows,list):raise ValueError('native import refusals must be prepared-function receipt lists')
  failures.append(rows)
 nm=subprocess.check_output(['llvm-nm-18','--defined-only','--format=posix',str(image)],text=True)
 defined={v.split()[0]for v in nm.splitlines()if len(v.split())>=2}
 text,report=select_imports(base.read_text(),catalog.read_text(),failures,defined)
 target=out/'native-set.def';target.write_text(text)
 with(out/'refusals.csv').open('w')as stream:
  fields=['function','roots','affected','status','entry','flags'];writer=csv.DictWriter(stream,fieldnames=fields,lineterminator='\n');writer.writeheader();writer.writerows(report)
 # Preserve the selected input text and the actual source of every request.
 (out/'inputs.json.gz').write_bytes(gzip.compress(json.dumps(dict(base=str(base),catalog=str(catalog),image=str(image),receipts=list(map(str,receipts)),selected=sum(r['status']=='selected'for r in report))).encode()))
 return target
