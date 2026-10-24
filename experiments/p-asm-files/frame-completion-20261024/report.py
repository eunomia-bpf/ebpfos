from pathlib import Path
import collections
import csv
import gzip
import json
import re

root = Path('/workspaces/repository')
raw = root / 'results/p-frame-completion-20261024'
out = Path(__file__).resolve().parent
replay = json.load(open(raw / 'replay.json'))
assert len(replay) == 24
counts = collections.Counter(x['stage'] for x in replay)
assert counts == {'checked': 8, 'prefix:source-control': 9, 'image-link': 7}
paired = [x for x in replay if x['stage'] == 'checked']
assert all(not x['arms']['before']['compiled'] and x['arms']['after']['compiled'] for x in paired)
cold = {x['function']: x for x in json.load(open(raw / 'cold.json'))}
assert len(cold) == 8 and all(x['stage'] == 'checked' for x in cold.values())
prepared = {name for name, x in cold.items() if x['entry'] == 'prepared'}
assert prepared == {'register_pidns_sysctls', 'async_schedule_dev_nocall', 'setup_userns_sysctls'}
kvm = json.load(open(raw / 'kvm/summary.json'))
assert kvm['paired_cases'] == 1024 and not kvm['mismatches'] and kvm['scalar_dereference_rejected']
assert kvm['whole_image_admission_delta'] is None
assert 'BTF_BINDINGS checks=96' in (raw / 'controls-final.log').read_text()
assert 'FRAME_ADDRESS_CHECKS 108' in (raw / 'frame-controls.log').read_text()
for arm in ['before', 'missing-image']:
    text = gzip.decompress((raw / (arm + '-fixture-codegen.log.gz')).read_bytes()).decode()
    assert 'unimplemented opcode' in text
for mode in ['native', 'bpf']:
    lines = (raw / 'kvm' / (mode + '-execution.log')).read_text().splitlines()
    assert sum(x.startswith('CASE ') for x in lines) == 1024
native = [x for x in (raw / 'kvm/native-execution.log').read_text().splitlines() if x.startswith('CASE ')]
bpf = [x for x in (raw / 'kvm/bpf-execution.log').read_text().splitlines() if x.startswith('CASE ')]
assert native == bpf
assert "invalid mem access 'scalar'" in (raw / 'kvm/readonly-verifier.log').read_text()
rows = []
fields = ['kind', 'item', 'before', 'after', 'delta', 'detail']
def add(kind, item, b='', a='', detail=''):
    rows.append(dict(zip(fields, [kind, item, b, a,
        a-b if isinstance(a, int) and isinstance(b, int) else '', detail])))
for item in ['linked', 'admitted_Linux_bodies', 'source_closures']:
    add('whole_image_demonstrated_gain', item, 0, 0,
        'No new Linux-body KVM admission or native-entry activation; fixture execution is separate')
add('scope', 'canonical_function_denominator', 20965, 20965)
add('scope', 'completion_selected_checkpoint_names', 6939, 6939, 'Not a representative whole-image census')
add('scope', 'historical_frame_backend_stops', 24, 24)
add('replay', 'source_control_refusals_before_comparison', 9, 9, 'Candidate completion pass not reached')
add('replay', 'source_storage_layout_refusals_before_comparison', 7, 7, 'Actual image-link refuses incompatible storage; candidate completion pass not reached')
add('matched_compiler_comparison', 'BPF_emission', 0, 8,
    'Same eight image-linked inputs and execution BTF; only descriptor-completion plugin changes')
add('matched_compiler_comparison', 'cold_prepared_entries', 0, 3, 'Other five retain ABI/native-result/live-text barriers')
add('KVM_fixture', 'native_matched_cases', 0, 1024, 'Separate native oracle and BPF guest; frame/call-site relations, not numeric address equality across images')
add('KVM_fixture', 'mismatches', 0, 0)
add('KVM_fixture', 'raw_frame_dereference_rejected', '', 1, 'Actual verifier rejects scalar memory access; no pointer capability added')
add('controls', 'binding_API_checks', '', 96, 'Initial/completion modes, exact unsigned ABI, stale IDs, depth 1/255, 32-bit pointer, address space and source-only CPU producer checks')
add('controls', 'existing_frame_lowering_checks', '', 108, 'Conservative effects through callers, idempotence and missing-descriptor guards')
add('controls', 'before_fixture_emission', 'backend refusal', 'BPF emitted', 'Both arms bind the same descriptor-enabled target image')
add('controls', 'missing_descriptor_image', 'unsupported', 'unsupported', 'Canonical image still cannot emit frame operations; no fallback ID or invented capability')
add('identity', 'compiler', '', 'LLVM18.1.3', 'Frozen WK lowering/codegen plus isolated before/after completion builds')
add('identity', 'execution_image', '', 'L1-enabled Linux7.1.8', 'Borrowed V report-image; no kernel/verifier/budget change; no upstream-stock claim')
for x in replay:
    name = x['function']; c = cold.get(name)
    if x['stage'] == 'checked':
        before, after = 'codegen_failure', 'BPF_emitted'
    else:
        before = after = 'not_compared:' + x['stage']
    add('Linux_unit', name, before, after, json.dumps(dict(
        id=x['id'], stage=x['stage'], original_failure=x['compiler_message'],
        candidate_pass_reached=x['stage']=='checked', cold_ABI=c['ABI'] if c else None,
        cold_entry=(c['entry'] or 'source_ABI:'+c['ABI']) if c else None,
        Linux_body_admission='unmeasured'), separators=(',', ':')))
for status, count in sorted(collections.Counter(x['entry'] or 'source_ABI:'+x['ABI'] for x in cold.values()).items()):
    add('cold_entry_outcome', status, '', count, 'Newly emitted eight-unit scope only; different image from the historical 709-entry census')
with (out / 'comparison.csv').open('w', newline='') as stream:
    writer = csv.DictWriter(stream, fieldnames=fields, lineterminator='\n')
    writer.writeheader(); writer.writerows(rows)
assert (out / 'comparison.csv').stat().st_size < 1000000
(out / 'analysis.md').write_text(
    '**Late descriptor completion gains eight emitted Linux units and three cold entries; '
    'demonstrated whole-image verified/linked gain 0.** The existing depth-zero frame/return-address '
    'lowering now also runs after image binding completes, as used by runtime preparation; raw '
    'address results gain no memory capability and CPU-storage producer checks remain separate. '
    'Of 24 historical backend stops from a completion-selected 6,939-name checkpoint, eight reach '
    'matched image-linked inputs: emission 0→8, cold preparation 0→3; nine stop earlier at source '
    'control and seven at incompatible storage layouts. Both plugin builds, 96 binding checks and '
    '108 existing frame checks pass. On the borrowed L1-enabled Linux 7.1.8 image, 1,024 KVM '
    'frame/call-site relation cases match a separate native guest, and raw frame dereferencing is '
    'rejected. Missing descriptors and ancestor-frame requests remain unsupported. These fixture '
    'results do not admit or activate the eight Linux bodies; no kernel/verifier change or '
    'upstream-stock claim is made. [CSV](comparison.csv); raw: '
    '`results/p-frame-completion-20261024/`; [checkpoint](../../eval/compiler-checkpoint-20261024/analysis.md).\n')
print(len(rows), 'CSV rows', (out / 'comparison.csv').stat().st_size, 'bytes')
