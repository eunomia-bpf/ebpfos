"""Select checked native declarations from scoped objects and load refusals.

This is build-input selection only. Ordinary compilation, stock verification,
current-image prototype matching and runtime context checks still decide admission.
"""
import csv,gzip,io,json,re,subprocess
from collections import defaultdict
from pathlib import Path

REGISTRATIONS={'NATIVE_FUNCTION','NATIVE_INLINE_FUNCTION','NATIVE_STATIC_CALL'}
def kernel_directive(line,kind):
 """Compiler catalogs quote tokens; the kernel's token-pasting macros cannot.

 Keep annotation string literals verbatim. Only identifiers, indices and flag
 expressions change spelling; no declaration or contract value is changed.
 """
 inner=line[line.index('(')+1:line.rindex(')')]
 arguments=re.split(r',(?=(?:[^"\\]|\\.|"(?:[^"\\]|\\.)*")*$)',inner)
 changed=False
 for index,value in enumerate(arguments):
  value=value.strip()
  if kind in {'NATIVE_ARG','NATIVE_POINTEE_TAG'}and index==2:continue
  if value.startswith('"'):
   token=json.loads(value)
   if not isinstance(token,str)or not re.fullmatch(r'[A-Za-z_0-9| \t]+',token):
    raise ValueError('invalid kernel declaration token: '+value)
   arguments[index]=token;changed=True
 return kind+'('+', '.join(value.strip()for value in arguments)+')'if changed else line

def records(text):
 for line in text.splitlines():
  match=re.fullmatch(r'\s*(NATIVE_\w+)\((.*)\)\s*',line)
  if match:yield line,match[1],[v.strip().strip('"')for v in match[2].split(',')]

def select_imports(base,catalog,failures,defined,object_imports=None,component_members=(),pending_contracts=()):
 """Keep full metadata and refuse missing/ambiguous declarations or providers."""
 wanted=defaultdict(set)
 for name,roots in (object_imports or {}).items():wanted[name].update(roots)
 for rows in failures:
  for row in rows:
   # A provider can have a FUNC/BTF identity yet lack kfunc registration.
   # Selection does not authorize the call: keep the catalog's flags/tags,
   # and let the ordinary verifier check the newly registered boundary.
   # Source admission and named binding retain the same loader failure in
   # different receipts. Do not lose the source's nested libbpf diagnostic.
   verdict=row.get('verdict',{})
   reason='\n'.join(str(value)for value in [row.get('reason',''),
       verdict.get('verifier_message',''),verdict.get('load_verifier_message',''),
       verdict.get('libbpf_log','')] if value)
   for pattern in [r"failed to find BTF for extern '([^']+)'",
                   r"calling kernel function ([A-Za-z_][A-Za-z_0-9.]*) is not allowed"]:
    for match in re.finditer(pattern,reason):wanted[match[1]].add(row['function'])
 entries=defaultdict(list);parsed=list(records(catalog));already={n for _,k,p in records(base)if k in REGISTRATIONS for n in p[:2]}
 for line,kind,parts in parsed:
  if kind in REGISTRATIONS:entries[parts[0]].append((line,kind,parts))
 selected={};report=[]
 for name,roots in sorted(wanted.items()):
  declarations=entries[name];row=dict(function=name,roots=';'.join(sorted(roots)),affected=len(roots),status='',entry='',flags='')
  if name in component_members:row['status']='component_body_required'
  elif name in already:row['status']='already_declared'
  elif len(declarations)!=1:row['status']='missing_checked_declaration'if not declarations else'ambiguous_checked_declaration'
  else:
   _,_,parts=declarations[0];row.update(entry=parts[1],flags=parts[-1]);row['status']='selected'if parts[1]in defined else'checked_provider_not_in_current_image'
   if name in pending_contracts or parts[1]in pending_contracts:row['status']='source_context_contract_pending'
   if row['status']=='selected':selected[name]=parts[1]
  report.append(row)
 additions=[]
 for line,kind,parts in parsed:
  if kind in REGISTRATIONS:
   if parts[0]in selected:additions.append(kernel_directive(line,kind))
  elif kind=='NATIVE_ALIAS':
   if parts[1]in selected.values():additions.append(kernel_directive(line,kind))
  elif parts[0]in set(selected)|set(selected.values()):additions.append(kernel_directive(line,kind))
 return base.rstrip()+'\n\n'+'\n'.join(additions)+'\n',report

def compiled_imports(receipts,base,catalog,out,native_functions=()):
 """Read catalogued and actual image function imports from compiled objects.

 libbpf stops at the first unresolved extern; later imports in the same ELF
 must not require another image rebuild to become visible. An image code
 symbol identifies a function dependency, not a checked callable contract:
 uncatalogued functions remain explicit missing_checked_declaration refusals.
 Data imports do not become function dependencies through this discovery.
 """
 known={p[0]for _,k,p in records(catalog)if k in REGISTRATIONS}|set(native_functions)
 already={n for _,k,p in records(base)if k in REGISTRATIONS for n in p[:2]}
 wanted=defaultdict(set);commands=[];members=set()
 for path in receipts:
  path=Path(path);data=path.read_bytes();rows=json.loads(gzip.decompress(data)if path.suffix=='.gz'else data)
  if not isinstance(rows,list):raise ValueError('compiled import inputs must be source-result lists')
  members.update(row['function']for row in rows if row.get('component_closure'))
  for row in rows:
   if not row.get('ready'):continue
   obj=Path(row['object'])
   argv=['llvm-nm-18','--undefined-only','--format=posix',str(obj)]
   result=subprocess.run(argv,capture_output=True,text=True)
   commands.append(dict(function=row['function'],argv=argv,rc=result.returncode,stdout=result.stdout,stderr=result.stderr))
   (out/'object-imports.json.gz').write_bytes(gzip.compress(json.dumps(commands).encode()))
   result.check_returncode()
   for line in result.stdout.splitlines():
    fields=line.split()
    if len(fields)>=2 and fields[1]=='U'and fields[0]in known-already:
     wanted[fields[0]].add(row['function'])
 return wanted,members

def ordinary_call_abi(row):
 """The ordinary kfunc transport has five scalar/pointer argument words.

 Other native ABIs need their existing adapters; a code symbol alone cannot
 authorize a variadic, aggregate, floating or stack-argument call.
 """
 signature=row.get('abi_signature','')
 match=re.fullmatch(r'(void|ptr|i1|i8|i16|i32|i64) \((.*)\)',signature)
 if row.get('status')!='abi_shape' or not match:return False
 args=match[2].split(', ')if match[2]else[]
 return len(args)<=5 and all(v in {'ptr','i1','i8','i16','i32','i64'}for v in args)

def call_abi_detail(row):
 """Classify the actual native prototype, including unsupported C values."""
 if row.get('status')not in {'abi_shape','unsupported_abi'}:return None
 if ordinary_call_abi(row):return 'ordinary'
 if '0'in row.get('arg_type_ids','').split(','):return 'variadic'
 signature=row.get('abi_signature','')
 if '('in signature and len(signature.split('(',1)[1].rstrip(')').split(','))>5:
  return 'argument_register_overflow'
 return 'record_or_other_abi'

def probe_call_abis(probe,image,names,receipt):
 command=[str(probe),str(image),*sorted(names)]
 result=subprocess.run(command,capture_output=True,text=True)
 receipt.write_bytes(gzip.compress(json.dumps(dict(argv=command,rc=result.returncode,
     stdout=result.stdout,stderr=result.stderr)).encode()))
 result.check_returncode()
 return {r['symbol']:r for r in csv.DictReader(io.StringIO(result.stdout),delimiter='\t')}

def extend_image_catalog(catalog,image,report,pending,probe,registrar,out):
 """Ask the existing registrar for missing, ordinary live FUNC prototypes.

 Never derive a callable contract from an ELF symbol alone. The registrar
 retains existing flags/tags and rejects absent, ambiguous, expired or
 originally registered kfuncs. Other ABIs keep requiring their adapters.
 """
 if not probe:raise ValueError('image prototype registration needs a BTF function probe')
 names={r['function']for r in report if r['status']=='missing_checked_declaration'}-pending
 if not names:return catalog.read_text()
 abis=probe_call_abis(probe,image,names,out/'prototype-abis.json.gz')
 names={n for n in names if ordinary_call_abi(abis.get(n,{}))}
 if not names:return catalog.read_text()
 requested=out/'prototype-requests.txt';requested.write_text(''.join(n+'\n'for n in sorted(names)))
 extended=out/'prototype-catalog.def'
 command=list(map(str,[registrar,requested,catalog,image,image,extended]))
 result=subprocess.run(command,capture_output=True,text=True)
 (out/'prototype-registration.json.gz').write_bytes(gzip.compress(json.dumps(dict(
     argv=command,rc=result.returncode,stdout=result.stdout,stderr=result.stderr)).encode()))
 result.check_returncode()
 return extended.read_text()

def prepare_imports(base,catalog,receipts,image,out,objects=(),context_reports=(),function_probe=None,register_prototypes=None):
 base,catalog,image,out=map(Path,[base,catalog,image,out]);out.mkdir(parents=True,exist_ok=True)
 failures=[]
 for path in receipts:
  path=Path(path);data=path.read_bytes();rows=json.loads(gzip.decompress(data)if path.suffix=='.gz'else data)
  if not isinstance(rows,list):raise ValueError('native import refusals must be prepared-function receipt lists')
  failures.append(rows)
 nm=subprocess.check_output(['llvm-nm-18','--defined-only','--format=posix',str(image)],text=True)
 defined={v.split()[0]for v in nm.splitlines()if len(v.split())>=2}
 functions={v.split()[0]for v in nm.splitlines()if len(v.split())>=2 and v.split()[1]in {'t','T','w','W'}}
 base_text,catalog_text=base.read_text(),catalog.read_text()
 imports,members=compiled_imports(objects,base_text,catalog_text,out,functions)if objects else (None,set())
 pending=set()
 for path in context_reports:
  path=Path(path);data=path.read_bytes();context=json.loads(gzip.decompress(data)if path.suffix=='.gz'else data)
  for row in context['pending_native_contracts']:
   if row['registration_permitted'] is False:pending.add(row['function'])
 text,report=select_imports(base_text,catalog_text,failures,defined,imports,members,pending)
 if register_prototypes:
  catalog_text=extend_image_catalog(catalog,image,report,pending,function_probe,register_prototypes,out)
  text,report=select_imports(base_text,catalog_text,failures,defined,imports,members,pending)
 if function_probe:
  selected={r['entry']for r in report if r['status']=='selected'}
  if selected:
   abis=probe_call_abis(function_probe,image,selected,out/'call-abis.json.gz')
   unsupported={n for n in selected if not ordinary_call_abi(abis.get(n,{}))}
   # Reuse the original selector to carry only the retained flags, aliases
   # and complete argument contracts of the supported declarations.
   filtered='\n'.join(line for line,kind,parts in records(catalog_text)
       if kind not in REGISTRATIONS or parts[1]not in unsupported)
   text,_=select_imports(base_text,filtered,failures,defined,imports,members,pending)
   for row in report:
    if row['status']=='selected' and row['entry']in unsupported:
     row['status']='requires_native_abi_adapter'
 target=out/'native-set.def';target.write_text(text)
 with(out/'refusals.csv').open('w')as stream:
  fields=['function','roots','affected','status','entry','flags'];writer=csv.DictWriter(stream,fieldnames=fields,lineterminator='\n');writer.writeheader();writer.writerows(report)
 # Preserve the selected input text and the actual source of every request.
 (out/'inputs.json.gz').write_bytes(gzip.compress(json.dumps(dict(base=str(base),catalog=str(catalog),image=str(image),receipts=list(map(str,receipts)),objects=list(map(str,objects)),context_reports=list(map(str,context_reports)),register_prototypes=str(register_prototypes)if register_prototypes else None,selected=sum(r['status']=='selected'for r in report))).encode()))
 return target

def main(arguments=None):
 import argparse
 parser=argparse.ArgumentParser(description=__doc__)
 for name in ['base','catalog','image','out']:parser.add_argument('--'+name,type=Path,required=True)
 for name in ['refusals','objects','context-report']:parser.add_argument('--'+name,type=Path,action='append',default=[])
 parser.add_argument('--function-probe',type=Path,help='shared BTF function probe; select ordinary scalar/pointer calls only')
 parser.add_argument('--register-prototypes',type=Path,help='shared register-boundary tool; request missing ordinary live image prototypes')
 args=parser.parse_args(arguments)
 target=prepare_imports(args.base,args.catalog,args.refusals,args.image,args.out,
     args.objects,args.context_report,args.function_probe,args.register_prototypes)
 print(target)

if __name__=='__main__':main()
