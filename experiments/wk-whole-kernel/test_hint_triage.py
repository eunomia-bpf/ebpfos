"""Host controls for observed stop scope and censored hint ceilings."""
from pathlib import Path
import csv,gzip,json,os,tempfile,unittest
from unittest.mock import patch
import hint_triage as triage

class HintTriage(unittest.TestCase):
 def test_following_reader_does_not_require_a_corpus_in_process_arguments(self):
  with tempfile.TemporaryDirectory()as directory:
   root=Path(directory)
   with self.assertRaisesRegex(ValueError,'without --follow-current'):triage.initial_raw(None,False,root)
   with self.assertRaisesRegex(ValueError,'no published'):triage.initial_raw(None,True,root)
   old=root/'results/wk-open-image-20261018T152115Z';old.mkdir(parents=True);(old/'stream-publication.json.gz').write_bytes(b'published')
   newer=root/'results/wk-open-image-20261019T194106Z';newer.mkdir()
   self.assertEqual(triage.initial_raw(None,True,root),old)
   (newer/'stream-publication.json.gz').write_bytes(b'published')
   self.assertEqual(triage.initial_raw(None,True,root),newer)
   self.assertEqual(triage.initial_raw(old,True,root),old)

 def test_status_heading_changes_do_not_stop_classification_publication(self):
  line='unverified: current classification'
  for text in ['All-eBPF closure-complete: pending\n\nother lane\n','Open-boundary whole image: pending\n\nother lane\n','# renamed status\n\nother lane\n','unverified: stale\n\nother lane\n']:
   with self.subTest(text=text):
    got=triage.status_line(text,line)
    self.assertEqual(got.count(line),1)
    self.assertIn('other lane',got)
    self.assertEqual(triage.status_line(got,line),got)
 def test_successor_has_separate_tables_and_dated_control_links(self):
  self.assertEqual(triage.report_out('results/wk-open-image-20261017T055349Z'),triage.OUT)
  successor=triage.report_out('results/wk-open-image-20261018T032107Z')
  self.assertNotEqual(successor,triage.OUT)
  got=triage.historical_links('[initial](initial-readback.csv) [functions](functions-01.csv)',successor)
  self.assertIn('../'+triage.OUT.name+'/initial-readback.csv',got)
  self.assertIn('[functions](functions-01.csv)',got)
 def test_field_facts_do_not_complete_opaque_bindings_or_revive_expired_values(self):
  cases=[('R1 must be referenced or trusted','ownership','hint-able'),
   ('pointer store: field authority missing for func#1 type=9 off=8 size=8','field_authority','hint-able'),
   ('Possibly NULL pointer passed to trusted arg1','pointer_provenance','hint-able'),
   ("arg#0 reference type('UNKNOWN ') size cannot be determined: -22",'btf_prototype','not hint-able'),
   ('arg#0 pointer type UNKNOWN  must point to scalar, or struct with scalar','btf_prototype','not hint-able'),
   ('arg#0 pointer type STRUCT file must point to scalar, or struct with scalar','btf_prototype','unknown'),
   ('kernel function _raw_spin_lock args#0 expected pointer to STRUCT raw_spinlock but R1 has a scalar','lock_state','unknown'),
   ('arg#0 fixed memory cannot erase typed write authority','btf_prototype','not hint-able'),
   ('pointer store: stored value is untrusted or expired','other','unknown'),
   ('R3 is ptr_cpupri invalid variable offset: off=0, var_off=(0x0; 0x3ffffff8)','other','not hint-able'),
   ('access beyond struct list_head at off 584 size 8','memory_bounds','not hint-able'),
   ('Caller passes invalid args into func#1','btf_prototype','unknown')]
  for message,category,group in cases:
   with self.subTest(message=message):self.assertEqual(triage.decision(message,category)['group'],group)
 def test_symbol_and_argument_positions_do_not_split_one_failure_cause(self):
  self.assertEqual(triage.normalized('Possibly NULL pointer passed to trusted arg1','pointer_provenance'),triage.normalized('Possibly NULL pointer passed to trusted arg4','pointer_provenance'))
  self.assertEqual(triage.normalized('kernel function short args#0 pointer type UNKNOWN  is not supported','other'),triage.normalized('kernel function __ebpfos_native_unit_aaaaaaaa_an_extremely_long_symbol args#0 pointer type UNKNOWN  is not supported','lock_state'))
  self.assertEqual(triage.decision('cannot access ptr member head with moff 0 in struct rcu_cblist with off 1 size 1','lock_state')['lane'],'U')
 def test_unchecked_body_keeps_driver_pc_and_real_load_stop(self):
  row=dict(function='root',id=1,own_body_verdict='not_checked',verifier_message='nonterminal prototype warning',verifier_instruction=None,load_verifier_message="arg#0 reference type('UNKNOWN ') size cannot be determined: -22",load_verifier_class='btf_prototype',load_verifier_instruction=2)
  got=triage.record(row,0,triage.ROOT/'results/fixture')
  self.assertEqual(got['group'],'not hint-able');self.assertEqual(got['load_instruction'],2);self.assertIsNone(got['own_instruction']);self.assertEqual(got['only_this_group_proven'],'unmeasured')
 def test_actual_frame_argument_needs_its_last_write_at_the_failing_call(self):
  message='arg#1 pointer type STRUCT affinity_context must point to scalar, or struct with scalar'
  before="\nValidating original() func#1...\n11: (bf) r2 = r10 ; R2=fp0 R10=fp0\n12: (07) r2 += -24 ; R2=fp-24\n"
  tail='13: (85) call __set_cpus_allowed_ptr#34719\n'+message+'\n'
  proof=triage.stack_argument(message,before+tail)
  self.assertEqual((proof['producer_register'],proof['producer_state'],proof['producer_instruction']),('R2','fp-24',12))
  for log in [before.replace('Validating original() func#1...','topological listing'),before+'12: (bf) r2 = r7\n'+tail,before+'12: (85) call other#2\n'+tail,before+tail.replace(message,'another diagnostic'),before.replace('R2=fp-24','R2=untrusted_ptr_affinity_context()')+tail]:
   with self.subTest(log=log):self.assertIsNone(triage.stack_argument(message,log))
  row=dict(id=1,function='original',own_body_verdict='rejected',verifier_message=message,verifier_class='btf_prototype',verifier_instruction=13)
  actual=triage.record(row,0,triage.ROOT/'results/fixture',producer=proof)
  self.assertEqual((actual['group'],actual['lane'],actual['own_instruction']),('not hint-able','P',13))
 def test_literal_null_is_a_binding_obligation_and_needs_executed_zero_proof(self):
  message='Possibly NULL pointer passed to trusted arg1'
  before='\nValidating original() func#1...\n5: (b7) r2 = 0 ; R2=0\n6: (b4) w3 = -1 ; R3=0xffffffff\n'
  tail='8: (85) call cpu_util#53815\n'+message+'\n'
  proof=triage.null_argument(message,before+tail)
  row=dict(id=1,function='original',own_body_verdict='rejected',verifier_message=message,verifier_instruction=8)
  actual=triage.record(row,0,triage.ROOT/'results/fixture',producer=proof)
  self.assertEqual((actual['group'],actual['lane'],actual['producer_register'],actual['producer_instruction']),('not hint-able','P/WK','R2',5))
  for log in [before.replace('Validating original() func#1...','topological listing')+tail,
              before.replace('r2 = 0 ; R2=0','r2 = r1 ; R2=trusted_ptr_or_null()')+tail,
              before+'7: (bf) r2 = r1 ; R2=trusted_ptr_or_null()\n'+tail,
              before+'7: (85) call other#2\n'+tail,
              before+tail.replace('call cpu_util#53815','call pc+1'),
              before.replace('R2=0','R2=scalar()')+tail]:
   with self.subTest(log=log):self.assertIsNone(triage.null_argument(message,log))
 def test_caller_detail_requires_adjacent_executed_call_and_keeps_unknown_types(self):
  terminal="Caller passes invalid args into func#1 ('original')"
  header='\n0: R1=ctx() R10=fp0\n0: (18) r1 = 0xffff88810024f150 ; R1=map_value(ks=4,vs=2944)\n2: (85) call pc+2\n'
  cases=[('arg#0 requires BTF object offset 128','not hint-able','WK/V'),
   ('arg#0 expects a user address value','not hint-able','WK/V'),
   ('arg#1 has incompatible address space','not hint-able','WK/V'),
   ('Global function original() with 6 > 5 args. Buggy compiler.','not hint-able','U'),
   ("R3 min value is negative, either use unsigned or 'var &= const'",'hint-able','V'),
   ('eBPFOS component context range crosses a forbidden or differently-permissioned region','hint-able','U'),
   ("arg#0 reference type('STRUCT file') is ambiguous",'unknown','V'),
   ("arg#0 reference type('STRUCT (anon)') candidate matching error: -22",'unknown','V')]
  for detail,group,lane in cases:
   with self.subTest(detail=detail):
    proof=triage.caller_argument(terminal,header+detail+'\n'+terminal+'\nprocessed 2 insns\n')
    self.assertEqual(proof['producer_detail'],detail)
    row=dict(id=1,function='original',own_body_verdict='not_checked',verifier_message=terminal,load_verifier_message=terminal,load_verifier_instruction=2)
    actual=triage.record(row,0,triage.ROOT/'results/fixture',producer=proof)
    self.assertEqual((actual['group'],actual['lane'],actual['own_instruction'],actual['load_instruction']),(group,lane,None,2))
    self.assertEqual(actual['saved_stop'],terminal)
  detail=cases[0][0]
  for log in [header.replace('0: R1=ctx() R10=fp0','topological listing')+detail+'\n'+terminal,
              header+detail+'\nunrelated warning\n'+terminal,
              header+detail+'\n3: (b7) r0 = 0\n'+terminal,
              header+detail+'\nCaller passes invalid args into a different function']:
   with self.subTest(log=log):self.assertIsNone(triage.caller_argument(terminal,log))
 def test_frame_and_function_pointer_failures_have_different_owners(self):
  self.assertEqual(triage.decision('R1 type=scalar expected=fp')['lane'],'P/V')
  self.assertEqual(triage.decision('arg1 expected pointer to func')['lane'],'SC')
 def test_complete_partition_excludes_own_admitted_but_retains_failed_full_load(self):
  with tempfile.TemporaryDirectory()as folder,patch.object(triage,'ROOT',Path(folder)):
   root=Path(folder);raw=root/'results/fixture';arm=raw/'batches/0000';arm.mkdir(parents=True)
   def pack(p,v):p.write_bytes(gzip.compress(json.dumps(v).encode()))
   def row(n,own,rc,message):
    return dict(id=n,function='fn'+str(n),compiled=True,compiler_stage='compiled',admitted=own=='admitted',own_body_verdict=own,rc=rc,verifier_message=message,verifier_class=triage.classify(message),load_verifier_message=message,load_verifier_class=triage.classify(message),verification='verifier_failure')
   rows=[row(0,'rejected',-13,'R1 must be referenced or trusted'),row(1,'not_checked',-22,"arg#0 reference type('UNKNOWN ') size cannot be determined: -22"),row(2,'not_checked',-13,'Caller passes invalid args into func#1'),row(3,'admitted',-13,'The sequence of 8193 jumps is too complex.'),row(4,'admitted',0,'')]
   counts=dict(total=20965,completed=5,pending=20960,compiled=5,own_body_admitted=2,complete_load_admitted=1)
   pack(raw/'stream-publication.json.gz',dict(batch=0,counts=counts));pack(raw/'identity.json.gz',dict(git='host-fixture'));pack(arm/'audit.json.gz',dict(own_body_evidence_matches=True))
   (arm/'per-function.jsonl.gz').write_bytes(gzip.compress(('\n'.join(map(json.dumps,rows))+'\n').encode()))
   a=triage.render(raw,root/'out-a');self.assertEqual((a['unverified'],a['hint_able'],a['not_hint_able'],a['unknown'],a['hint_ceiling']),(3,1,1,1,1));self.assertEqual(a['own_admitted_but_full_load_refused'],1)
   data=triage.csv_rows(root/'out-a/functions-01.csv');self.assertEqual({r['function']for r in data},{'fn0','fn1','fn2'});self.assertTrue(all(r['only_this_group_proven']=='unmeasured'for r in data))
   old=Path.cwd()
   try:
    os.chdir(root);b=triage.render(Path('results/fixture'),root/'out-b')
   finally:os.chdir(old)
   self.assertEqual(a,b);self.assertEqual((root/'out-a/functions-01.csv').read_bytes(),(root/'out-b/functions-01.csv').read_bytes())

if __name__=='__main__':unittest.main()
