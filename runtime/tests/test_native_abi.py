"""Real ELF imports compose native C interfaces without losing old contracts."""
import gzip,json,subprocess,tempfile,unittest
from pathlib import Path
from runtime.native.native_abi import export_interfaces,export_scalar_imports,original_contracts,requested_functions


class NativeInterfaces(unittest.TestCase):
 def test_classified_selection_counts_instances_and_keeps_missing_entries_separate(self):
  with tempfile.TemporaryDirectory() as directory:
   path=Path(directory)/'classes.json.gz'
   rows=[dict(classification='native_abi_adapter_required',abi_detail=detail,missing_symbol=name)
         for detail,name in [('record','value'),('record','value'),('record','pair'),('variadic','format')]]
   rows += [dict(classification='native_symbol_absent',missing_symbol='missing')]*4
   rows += [dict(classification='checked_native_declaration_not_selected',
                 abi_detail='checked_native_declaration_not_selected',missing_symbol='ordinary')]
   path.write_bytes(gzip.compress(json.dumps(rows).encode()))
   self.assertEqual(requested_functions(classification=path),(['pair','value'],'record'))
   self.assertEqual(requested_functions(classification=path,abi_detail='variadic'),(['format'],'variadic'))
   self.assertEqual(requested_functions(classification=path,
       binding_class='checked_native_declaration_not_selected'),
       (['ordinary'],'checked_native_declaration_not_selected'))
   names=Path(directory)/'names';names.write_text('second\nfirst\nsecond\n')
   self.assertEqual(requested_functions(functions=names),(['first','second'],None))

 def test_original_contract_selection_preserves_flags_and_refuses_reverse_projection(self):
  with tempfile.TemporaryDirectory() as directory:
   root=Path(directory);catalog=root/'catalog.def'
   catalog.write_text('NATIVE_FUNCTION(wide, wide, KF_SLEEPABLE)\n'
       'NATIVE_ARG(wide, 0, "arg:max:7")\n'
       'NATIVE_FUNCTION(projected, __ebpfos_native_packet_projected, KF_DESTRUCTIVE)\n'
       'NATIVE_ARG(__ebpfos_native_packet_projected, 4, "arg:readonly")\n'
       'NATIVE_FUNCTION(unused, unused, KF_RELEASE)\n')
   calls=[]
   def run(label,argv):
    calls.append(label)
    self.assertEqual(Path(argv[1]).read_text(),'missing\n')
    Path(argv[-1]).write_text(Path(argv[2]).read_text()+
        'NATIVE_FUNCTION(missing, missing, KF_DESTRUCTIVE)\n')
   selected,refused=original_contracts(functions=['wide','projected','missing'],
       catalog=catalog,image=root/'image',registrar=root/'registrar',work=root,run=run)
   self.assertEqual(calls,['native-abi-prototypes'])
   self.assertEqual(selected.read_text(),'NATIVE_FUNCTION(wide, wide, KF_SLEEPABLE)\n'
       'NATIVE_ARG(wide, 0, "arg:max:7")\n'
       'NATIVE_FUNCTION(missing, missing, KF_DESTRUCTIVE)\n')
   self.assertEqual([row['function'] for row in refused],['projected'])

 def test_flag_only_abi_entry_recovers_source_but_contracts_and_other_mappings_refuse(self):
  with tempfile.TemporaryDirectory()as directory:
   root=Path(directory);catalog=root/'catalog.def'
   catalog.write_text('NATIVE_FUNCTION(plain, __ebpfos_native_abi_plain, KF_DESTRUCTIVE | KF_SLEEPABLE)\n'
       'NATIVE_FUNCTION(tagged, __ebpfos_native_abi_tagged, KF_DESTRUCTIVE)\n'
       'NATIVE_ARG(__ebpfos_native_abi_tagged, 0, "arg:trusted")\n'
       'NATIVE_FUNCTION(aliased, __ebpfos_native_abi_aliased, KF_DESTRUCTIVE)\n'
       'NATIVE_ALIAS(other, __ebpfos_native_abi_aliased)\n'
       'NATIVE_FUNCTION(replacement, other_body, KF_DESTRUCTIVE)\n')
   def run(*args):self.fail('complete flag-only declarations need no inferred metadata')
   selected,refused=original_contracts(functions=['plain','tagged','aliased','replacement'],
       catalog=catalog,image=root/'image',registrar=root/'registrar',work=root,run=run)
   self.assertEqual(selected.read_text(),
       'NATIVE_FUNCTION(plain, plain, KF_DESTRUCTIVE | KF_SLEEPABLE)\n')
   self.assertEqual({r['function']for r in refused},{'tagged','aliased','replacement'})

 def test_bounded_result_projection_is_reproved_without_changing_contracts(self):
  with tempfile.TemporaryDirectory()as directory:
   root=Path(directory);base=root/'base';source=root/'source';out=root/'out'
   for p in [base,source,out]:p.mkdir()
   (base/'source').symlink_to(source,target_is_directory=True)
   code=source/'provider.c';code.write_text('''struct pair { unsigned long a,b; };
__attribute__((noinline)) struct pair shift(unsigned long x,unsigned char n) {
 return (struct pair){x<<n,x>>n}; }
''')
   unit=base/'provider.o'
   subprocess.run(['clang-18','-O2','-g','-emit-llvm','-c',code,'-o',unit],check=True,capture_output=True)
   (base/'.provider.o.cmd').write_text('saved := clang-18 -O2 -g -emit-llvm -c -o provider.o '+str(code)+'\nsource_provider.o := '+str(code)+'\n')
   subprocess.run(['llvm-ar-18','cDPrST',base/'vmlinux.a',unit],check=True,capture_output=True)
   image=root/'image';subprocess.run(['clang-18','-O2','-nostdlib','-static','-Wl,-e,shift',code,'-o',image],check=True,capture_output=True)
   registry=root/'old.def';original='NATIVE_FUNCTION(shift, __ebpfos_native_result_shift, KF_DESTRUCTIVE)\nNATIVE_ARG(__ebpfos_native_result_shift, 1, "arg:max:63")\n'
   registry.write_text(original)
   helper=Path(__file__).resolve().parents[2]/'tools/componentizer/native_set'
   cached={}
   def run(label,argv):
    # Compiler artifacts may be reused only for these identical tools in this
    # one test. Every exporter/composer invocation still executes on real IR.
    if label.startswith('native-abi-tool-') and label in cached:
     Path(argv[-1]).write_bytes(cached[label]);Path(argv[-1]).chmod(0o755);return b''
    result=subprocess.check_output(list(map(str,argv)),stderr=subprocess.PIPE)
    if label.startswith('native-abi-tool-'):cached[label]=Path(argv[-1]).read_bytes()
    return result
   def refresh(name):
    return export_scalar_imports(receipts=[],registry=registry,image=image,base=base,
       source=source,work=root/name,out=out,helper=helper,replacements=[],run=run)
   native,replacements=refresh('good');self.assertEqual(native.read_text(),original)
   written=Path(replacements[0].split('=',1)[1])
   subprocess.run(['llvm-diff-18',unit,written,'shift'],check=True,capture_output=True)
   registry.write_text(original.replace('arg:max:63','arg:max:7'))
   with self.assertRaises(subprocess.CalledProcessError)as refused:refresh('changed')
   self.assertIn(b'changed argument contracts',refused.exception.stderr)
   registry.write_text(original.replace('arg:max:63','arg:trusted'))
   withheld,none=refresh('other-contract');self.assertEqual(none,[])
   self.assertEqual(withheld.read_text(),registry.read_text())

 def test_c_interface_overflow_composes_checked_scalar_packet(self):
  with tempfile.TemporaryDirectory()as directory:
   root=Path(directory);base=root/'base';source=root/'source';out=root/'out'
   for p in [base,source,out]:p.mkdir()
   (base/'source').symlink_to(source,target_is_directory=True)
   code=source/'provider.c';code.write_text('''typedef unsigned long word;
word state;
__attribute__((noinline)) word wide(word a,word b,word c,word d,word e,word f){state+=f;return a+b+c+d+e+f;}
__attribute__((noinline)) word direct(word a,word b,word c,word d,word e){return a+b+c+d+e;}
''')
   unit=base/'provider.o'
   subprocess.run(['clang-18','-O2','-g','-emit-llvm','-c',code,'-o',unit],check=True,capture_output=True)
   (base/'.provider.o.cmd').write_text('saved := clang-18 -O2 -g -emit-llvm -c -o provider.o '+str(code)+'\nsource_provider.o := '+str(code)+'\n')
   subprocess.run(['llvm-ar-18','cDPrST',base/'vmlinux.a',unit],check=True,capture_output=True)
   registry=root/'old.def';registry.write_text('NATIVE_FUNCTION(direct, direct, KF_SLEEPABLE)\n')
   catalog=root/'original.def';catalog.write_text('NATIVE_FUNCTION(wide, wide, KF_SLEEPABLE)\nNATIVE_ARG(wide, 0, "arg:max:7")\n'
       'NATIVE_FUNCTION(direct, __ebpfos_native_abi_direct, KF_SLEEPABLE)\n')
   helper=Path(__file__).resolve().parents[2]/'tools/componentizer/native_set'
   def run(label,argv):return subprocess.check_output(list(map(str,argv)),stderr=subprocess.PIPE)
   original,refused=original_contracts(functions=['wide','direct'],catalog=catalog,
       image=root/'image',registrar=root/'registrar',work=root,run=run)
   self.assertFalse(refused)
   combined,replacements=export_interfaces(catalog=original,registry=registry,base=base,
       source=source,work=root/'interfaces',out=out,helper=helper,replacements=[],run=run)
   text=combined.read_text()
   self.assertIn('NATIVE_FUNCTION(wide, __ebpfos_native_packet_wide, KF_SLEEPABLE)',text)
   self.assertIn('NATIVE_ARG(__ebpfos_native_packet_wide, 0, "arg:max:7")',text)
   self.assertIn(registry.read_text().strip(),text)
   written=Path(replacements[0].split('=',1)[1])
   subprocess.run(['llvm-diff-18',unit,written,'wide','direct'],check=True,capture_output=True)
   ir=subprocess.check_output(['llvm-dis-18',written,'-o','-'],text=True)
   self.assertIn('@__ebpfos_native_packet_wide(',ir)
   self.assertNotIn('@__ebpfos_native_packet_direct(',ir)
   report=json.load(gzip.open(out/'native-abi-interfaces.json.gz','rt'))
   self.assertEqual(report[0]['result']['scalar_packets']['exported'],1)

 def test_missing_imports_and_repeated_retained_interfaces(self):
  with tempfile.TemporaryDirectory()as directory:
   root=Path(directory);base=root/'base';source=root/'source';out=root/'out'
   for p in [base,source,out]:p.mkdir()
   (base/'source').symlink_to(source,target_is_directory=True)
   code=source/'provider.c';code.write_text('''unsigned native_data;
__attribute__((noinline)) unsigned first(unsigned x){return (x&255)+15;}
__attribute__((noinline)) unsigned later(unsigned x){return x>>3;}
__attribute__((noinline)) unsigned known(unsigned x){return x^15;}
__attribute__((noinline)) unsigned effectful(unsigned x){return native_data+x;}
struct pair { unsigned long a,b; };
__attribute__((noinline)) struct pair record(unsigned x){return (struct pair){x,x^17};}
''')
   unit=base/'provider.o'
   subprocess.run(['clang-18','-O2','-g','-emit-llvm','-c',code,'-o',unit],check=True,capture_output=True)
   (base/'.provider.o.cmd').write_text('saved := clang-18 -O2 -g -emit-llvm -c -o provider.o '+str(code)+'\nsource_provider.o := '+str(code)+'\n')
   subprocess.run(['llvm-ar-18','cDPrST',base/'vmlinux.a',unit],check=True,capture_output=True)
   image=root/'image'
   subprocess.run(['clang-18','-O2','-nostdlib','-static','-Wl,-e,first',code,'-o',image],check=True,capture_output=True)
   caller=root/'caller.c';caller.write_text('struct pair { unsigned long a,b; }; extern struct pair record(unsigned); extern unsigned first(unsigned),later(unsigned),known(unsigned),effectful(unsigned),native_data; unsigned caller(unsigned x){return first(x)+later(x)+known(x)+effectful(x)+native_data+record(x).b;}')
   obj=root/'caller.o';subprocess.run(['clang-18','-O2','-c',caller,'-o',obj],check=True,capture_output=True)
   receipt=root/'compiled.json';receipt.write_text(json.dumps([dict(id=1,function='caller',ready=True,object=str(obj))]))
   registry=root/'old.def';registry.write_text('NATIVE_FUNCTION(known, known, KF_SLEEPABLE)\nNATIVE_ARG(known, 0, "arg:max:7")\nNATIVE_PROTOTYPE(known)\n')
   helper=Path(__file__).resolve().parents[2]/'tools/componentizer/native_set'
   def run(label,argv):return subprocess.check_output(list(map(str,argv)),stderr=subprocess.PIPE)
   native,replacements=export_scalar_imports(receipts=[receipt],registry=registry,image=image,
       base=base,source=source,work=root/'scalar',out=out,helper=helper,replacements=[],run=run)
   # A real aggregate-result call may stop BPF codegen before ELF emission.
   # Its LLVM declarations must enter the same bulk dependency selection.
   pre=root/'caller.bc';subprocess.run(['clang-18','-O2','-emit-llvm','-c',caller,'-o',pre],check=True,capture_output=True)
   pending=root/'pending.json';pending.write_text(json.dumps([
       dict(id=2,function='caller',ready=False,stage='codegen',native_dependency_ir=str(pre)),
       dict(id=3,function='not_lowered',ready=False,stage='types',native_dependency_ir=str(pre))]))
   pending_out=root/'pending-out';pending_out.mkdir()
   pre_native,pre_replacements=export_scalar_imports(receipts=[pending],registry=registry,image=image,
       base=base,source=source,work=root/'pending-native',out=pending_out,helper=helper,replacements=[],run=run)
   self.assertEqual(pre_native.read_text(),native.read_text())
   requests=json.load(gzip.open(pending_out/'scalar-import-requests.json.gz','rt'))
   self.assertTrue(requests)
   self.assertTrue(all(row['callers']==['caller']for row in requests))
   text=native.read_text()
   self.assertEqual(text.count('NATIVE_FUNCTION('),4,
       json.load(gzip.open(out/'scalar-import-interfaces.json.gz','rt')))
   for line in registry.read_text().splitlines():self.assertIn(line,text)
   self.assertIn('NATIVE_FUNCTION(first, first, KF_DESTRUCTIVE)',text)
   self.assertIn('NATIVE_FUNCTION(later, later, KF_DESTRUCTIVE)',text)
   self.assertIn('NATIVE_FUNCTION(record, __ebpfos_native_result_record, KF_DESTRUCTIVE)',text)
   self.assertNotIn('NATIVE_FUNCTION(effectful',text)
   requests=json.load(gzip.open(out/'scalar-import-requests.json.gz','rt'))
   self.assertEqual({v['function']for v in requests},{'first','later','effectful','record'})
   rows=json.load(gzip.open(out/'scalar-import-interfaces.json.gz','rt'))
   self.assertEqual({v['function']for v in rows if v['status']=='retained'},{'first','later'})
   self.assertEqual({v['function']for v in rows if v['status']=='exported'},{'record'})
   self.assertEqual(len(replacements),1)
   written=Path(replacements[0].split('=',1)[1])
   ir=subprocess.check_output(['llvm-dis-18',written,'-o','-'],text=True)
   self.assertIn('@llvm.compiler.used',ir)
   subprocess.run(['llvm-diff-18',unit,written,'first','later'],check=True,capture_output=True)
   catalog=root/'original.def';catalog.write_text('NATIVE_FUNCTION(first, first, KF_DESTRUCTIVE)\n')
   # A second image build must carry the retained module and merge an already
   # registered C interface once, keeping unrelated requirements verbatim.
   combined,again=export_interfaces(catalog=catalog,registry=native,base=base,
       source=source,work=root/'repeat',out=out,helper=helper,replacements=replacements,run=run)
   self.assertEqual(combined.read_text().count('NATIVE_FUNCTION(first,'),1)
   self.assertIn('NATIVE_ARG(known, 0, "arg:max:7")',combined.read_text())
   rebuilt=Path(again[0].split('=',1)[1])
   self.assertNotEqual(rebuilt,written)
   self.assertIn('@llvm.compiler.used',subprocess.check_output(['llvm-dis-18',rebuilt,'-o','-'],text=True))
   subprocess.run(['llvm-diff-18',unit,rebuilt,'first','later'],check=True,capture_output=True)
   # Rebuilding from the original TU must regenerate the registered result
   # adapter. A known name alone is not a retained native implementation.
   refreshed, fresh = export_scalar_imports(receipts=[receipt],registry=combined,image=image,
       base=base,source=source,work=root/'fresh',out=out,helper=helper,replacements=[],run=run)
   self.assertEqual(refreshed.read_text(), combined.read_text())
   self.assertEqual(len(fresh),1)
   written=Path(fresh[0].split('=',1)[1])
   ir=subprocess.check_output(['llvm-dis-18',written,'-o','-'],text=True)
   self.assertIn('@__ebpfos_native_result_record(',ir)
   subprocess.run(['llvm-diff-18',unit,written,'first','later','record'],check=True,capture_output=True)
   # A smaller new caller cut must still rebuild every retained projection.
   only=root/'only-first.c';only.write_text('extern unsigned first(unsigned); unsigned caller(unsigned x){return first(x);}')
   only_obj=root/'only-first.o';subprocess.run(['clang-18','-O2','-c',only,'-o',only_obj],check=True,capture_output=True)
   reduced=root/'reduced.json';reduced.write_text(json.dumps([dict(id=4,function='caller',ready=True,object=str(only_obj))]))
   retained,retained_modules=export_scalar_imports(receipts=[reduced],registry=refreshed,image=image,
       base=base,source=source,work=root/'retained',out=out,helper=helper,replacements=[],run=run)
   self.assertEqual(retained.read_text(),refreshed.read_text())
   restored_ir=subprocess.check_output(['llvm-dis-18',retained_modules[0].split('=',1)[1],'-o','-'],text=True)
   from runtime.link.imports import records,REGISTRATIONS
   targets=[parts[1]for _,kind,parts in records(refreshed.read_text())
            if kind in REGISTRATIONS and parts[0]in ['first','later','record']]
   self.assertEqual(len(targets),3)
   for symbol in targets:
    self.assertRegex(restored_ir,r'define[^\n]*@'+symbol+r'\(')
   # An earlier checked stage may already have supplied that projection.
   # Reuse its real module without making a second colliding definition.
   carried, reuse = export_scalar_imports(receipts=[receipt],registry=refreshed,image=image,
       base=base,source=source,work=root/'carried',out=out,helper=helper,replacements=fresh,run=run)
   self.assertEqual(carried.read_text(),refreshed.read_text())
   self.assertEqual(reuse,fresh)


if __name__=='__main__':unittest.main()
