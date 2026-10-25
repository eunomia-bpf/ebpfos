"""Real handoff regressions: omitted stops, stale runner and lost boot memory."""
import json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace
from runtime.link import source

class SourceHandoff(unittest.TestCase):
 def test_prepare_uses_the_runtime_toolkits_instruction_pass(self):
  with tempfile.TemporaryDirectory()as temporary:
   root=Path(temporary);tools=root/'runtime-tools';compiler=root/'compiler-tools'
   tools.mkdir();compiler.mkdir();(tools/'kop-bindings.so').write_bytes(b'current runtime pass')
   (tools/'register-entry').write_bytes(b'normal toolkit register compiler')
   (compiler/'kop-bindings.so').write_bytes(b'older compiler pass')
   body=root/'body.bc';body.write_bytes(b'borrowed body')
   args=SimpleNamespace(work=root/'work',out=root/'out',runtime_tools=tools,compiler_tools=compiler,
       runtime_source=root/'framework',btf=root/'vmlinux',native_set=root/'native.def',jobs=1)
   args.work.mkdir();args.out.mkdir();commands=[]
   def execute(receipt,command):
    commands.append(list(map(str,command)))
    source.packed(args.out/'entry/functions.json.gz',[])
   rows=[dict(id=1,function='constant_callback',terminal=str(body),fields=str(root/'fields'),
              verdict=dict(admitted=True,load_verification='admitted'))]
   with patch.object(source,'execute',side_effect=execute):source.prepare(args,rows)
   command=commands[0]
   self.assertEqual(command[command.index('--koperation-pass')+1],str(tools/'kop-bindings.so'))
   self.assertEqual(command[command.index('--register-entry')+1],str(tools/'register-entry'))

 def test_toolkit_keeps_an_explicitly_staged_legacy_variant(self):
  from runtime.link.source_completion import toolkit_tool
  with tempfile.TemporaryDirectory()as temporary:
   tools=Path(temporary)
   (tools/'driver').write_bytes(b'canonical')
   self.assertEqual(toolkit_tool(tools,'driver','component-driver-current'),tools/'driver')
   (tools/'component-driver-current').write_bytes(b'selected variant')
   self.assertEqual(toolkit_tool(tools,'driver','component-driver-current'),tools/'component-driver-current')

 def test_explicit_runtime_request_forwards_the_entire_refused_catalog(self):
  with tempfile.TemporaryDirectory()as temporary:
   root=Path(temporary);out=root/'source';manifest=root/'names.json'
   rows=[dict(id=1,function='blocked',source='retired.bc',ready=True,stage='ready',
              verdict=dict(admitted=False,load_verification='verifier_failure',
                           load_verifier_message='calling kernel function checked is not allowed'))]
   manifest.write_text(json.dumps(rows));source.packed(out/'verified.json.gz',rows)
   source.packed(out/'prepared.json.gz',[])
   argv=['source','--manifest',str(manifest),'--work',str(root/'work'),'--out',str(out),
         '--compiler-tools',str(root/'retired-tools'),'--runtime-tools',str(root/'retired-tools'),
         '--btf',str(root/'vmlinux'),'--image',str(root/'bzImage'),
         '--native-set',str(root/'native.def'),'--runtime-inputs',str(root/'inputs.json'),
         '--scheduler-load',str(root/'app'),'--from-phase','run','--through','run']
   def execute(receipt,command):
    self.assertEqual(list(map(str,command))[1:3],[str(source.ROOT/'tools/rt.py'),'batch'])
    # Host acknowledgement only; actual KVM must still validate the refusals
    # and genuine empty-history rollback errors through the shared service.
    source.packed(out/'runtime/compiled/named-summary.json.gz',
                  dict(active=[[],[],[],[]],differential=True))
   with patch('sys.argv',argv),patch.object(source,'configure',side_effect=AssertionError('retired compiler reopened')),patch.object(source,'execute',side_effect=execute)as called:
    source.main()
   self.assertEqual(called.call_count,1)
   self.assertFalse((out/'runtime-skipped.json.gz').exists())
   self.assertEqual(source.read(out/'prepared.json.gz')[0]['function'],'blocked')
   self.assertEqual(source.read(out/'summary.json.gz')['runtime']['linked_here'],0)

 def test_resume_uses_shared_entry_with_complete_catalog_and_matched_memory(self):
  with tempfile.TemporaryDirectory()as temporary:
   root=Path(temporary);out=root/'source';run=root/'run';manifest=root/'names.json'
   rows=[dict(id=1,function='prepared',source='retired.bc',module='kernel/test',ready=True,stage='ready',verdict=dict(admitted=True,load_verification='admitted')),
         dict(id=2,function='layout_stop',source='retired.bc',module='kernel/test',ready=False,stage='source-image',diagnostic='unmatched source storage type',verdict=dict(admitted=False)),
         dict(id=3,function='verifier_stop',source='retired.bc',module='kernel/test',ready=True,stage='ready',verdict=dict(admitted=False,load_verification='verifier_failure',load_verifier_message='pointer store: field authority missing'))]
   manifest.write_text(json.dumps(rows));source.packed(out/'verified.json.gz',rows)
   source.packed(out/'prepared.json.gz',[dict(function='prepared',module='kernel/test',status='emitted',object='/unused.o',fields='/unused.tsv')])
   argv=['source','--manifest',str(manifest),'--work',str(root/'work'),'--out',str(out),'--runtime-out',str(run),
       '--compiler-tools',str(root/'retired-tools'),'--runtime-tools',str(root/'retired-tools'),
       '--runtime-source',str(root/'retired-framework'),'--btf',str(root/'vmlinux'),'--image',str(root/'bzImage'),
       '--native-set',str(root/'native.def'),'--runtime-inputs',str(root/'inputs.json'),'--scheduler-load',str(root/'app'),
       '--from-phase','run','--through','run','--memory-mib','4096']
   commands=[]
   def execute(receipt,command):
    commands.append(list(map(str,command)))
    # A fixture acknowledgement, not admission or KVM execution evidence.
    source.packed(run/'compiled/named-summary.json.gz',dict(active=[['prepared'],[],['prepared'],[]],differential=True))
   with patch('sys.argv',argv),patch.object(source,'configure',side_effect=AssertionError('retired compiler reopened')),patch.object(source,'execute',side_effect=execute):
    source.main()
   command=commands[0]
   self.assertEqual(command[1:3],[str(source.ROOT/'tools/rt.py'),'batch'])
   self.assertEqual(command[command.index('--guest-memory-mib')+1],'4096')
   self.assertEqual(command[command.index('--native-image')+1],command[command.index('--image')+1])
   catalog=source.read(Path(command[command.index('--snapshot')+1]));byname={row['function']:row for row in catalog}
   self.assertEqual(set(byname),{'prepared','layout_stop','verifier_stop'})
   self.assertEqual(byname['layout_stop']['stage'],'source-image')
   self.assertEqual(byname['layout_stop']['reason'],'unmatched source storage type')
   self.assertEqual(byname['verifier_stop']['reason'],'pointer store: field authority missing')
   summary=source.read(out/'summary.json.gz');self.assertEqual(summary['runtime']['linked_here'],1)

if __name__=='__main__':unittest.main()
