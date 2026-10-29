import gzip
import json

from tools.eval.whole_image.running_coverage import export_diagnostics, publish, w2_rows


def test_shared_member_retains_every_native_cause_without_counting_copies(tmp_path):
    native = tmp_path/'native.json'
    native.write_text(json.dumps([dict(component='a', members=['entry', 'shared'],
        reason='native target resolution refused component', targets=[dict(reason='missing target')]),
        dict(component='b', members=['shared'], reason='native target resolution refused component',
             targets=[dict(reason='missing target')])]))
    tiers = tmp_path/'tiers.json'
    tiers.write_text(json.dumps(dict(functions=[dict(function=n, tier='native', copies=[])
                                               for n in ['entry', 'shared']])))
    config = dict(w2=dict(native=str(native), tiers=str(tiers)))
    ranked = publish(config, tmp_path/'report')
    assert len(ranked) == 1 and ranked[0]['functions'] == 2
    assert ranked[0]['stage'] == 'preparation'


def test_trusted_uses_actual_normal_rejection_and_never_native_refusal(tmp_path):
    native = tmp_path/'native.json'
    native.write_text('[]')
    tiers = tmp_path/'tiers.json'
    tiers.write_text(json.dumps(dict(functions=[dict(function='f', tier='trusted', copies=[dict(
        load=dict(target='f', tier='trusted', rejection="R1 invalid mem access 'scalar'",
                  verifier_log='trusted tier: safety proof skipped'))])])))
    row, = w2_rows(dict(native=native, tiers=tiers))
    assert row['tier'] == 'trusted'
    assert row['causes'][0]['stage'] == 'verifier'
    assert row['causes'][0]['cause'] == 'pointer_provenance'
    native_copy = dict(load=dict(target='f', tier='native', rejection="R1 invalid mem access 'scalar'",
                                native_rejection='libbpf: failed to resolve extern missing'))
    tiers.write_text(json.dumps({'functions': [dict(function='f', tier='native', copies=[native_copy])]}))
    row, = w2_rows(dict(native=native, tiers=tiers))
    assert row['causes'][0]['stage'] == 'loading'
    assert row['causes'][0]['cause'] == 'unresolved_symbol'


def test_aot_rejections_do_not_bleed_between_functions_or_trusted_logs(tmp_path):
    path = tmp_path/'stderr.gz'
    path.write_bytes(gzip.compress(b"verified rejection\ta\t-13\nR1 invalid mem access 'scalar'\n"
        b"\nlibbpf: other output\nverified rejection\tb\t-13\ninvalid bpf_context access off=0 size=1\n"))
    rows = export_diagnostics(path)
    assert rows['a']['cause'] == 'pointer_provenance'
    assert 'context' not in rows['a']['diagnostic']
    assert 'context' in rows['b']['diagnostic']


def test_native_profile_note_does_not_hide_the_context_rejection():
    from tools.eval.whole_image.running_coverage import proof
    note = "arg#0 reference type('UNKNOWN ') size cannot be determined: -22\n"
    result = proof(note+"func 'body' size 1 must be 8\ninvalid bpf_context access off=0 size=1\n")
    assert result['cause'] == 'program_context'
    assert proof(note)['cause'] == 'btf_prototype'


def test_aot_private_body_inherits_the_containing_program_rejection(tmp_path):
    import csv
    from tools.eval.whole_image.running_coverage import aot_rows
    native = tmp_path/'native.json'
    native.write_text('[]')
    stderr = tmp_path/'stderr'
    stderr.write_text("verified rejection\tentry\t-13\nR1 invalid mem access 'scalar'\n")
    exports = tmp_path/'exports.csv'
    with exports.open('w') as stream:
        writer = csv.writer(stream)
        writer.writerow(['function', 'program', 'reason'])
        writer.writerows([['entry', 'object-0', ''], ['private', 'object-0', '']])
    tiers = tmp_path/'tiers.csv'
    with tiers.open('w') as stream:
        writer = csv.writer(stream)
        writer.writerow(['function', 'tier', 'native_section', 'offset'])
        writer.writerow(['private', 'trusted', '.text.private', '0'])
    row, = aot_rows(dict(native=native, stderr=stderr, exports=exports, tiers=tiers))
    assert row['causes'][0]['component'] == 'entry'
    assert row['causes'][0]['cause'] == 'pointer_provenance'


def test_unnamed_context_rejection_is_a_verifier_class_for_each_trusted_member(tmp_path):
    from tools.eval.whole_image.running_coverage import component_rows
    row = dict(function='member', tier='trusted', failures=[dict(component='entry',
        stage='verified_load', failure_class='program_context', diagnostic='invalid bpf_context access')])
    (tmp_path/'per-function.jsonl.gz').write_bytes(gzip.compress((json.dumps(row)+'\n').encode()))
    actual, = component_rows(tmp_path)
    assert actual['causes'][0]['stage'] == 'verifier'


def test_incomplete_census_never_supplies_finished_or_zero_counts(tmp_path):
    from tools.eval.whole_image.running_coverage import completed_census_counts
    spec = dict(raw=tmp_path, status=tmp_path/'status.json')
    (tmp_path/'summary.json.gz').write_bytes(gzip.compress(json.dumps(dict(
        measured=20, compiled=15, own_body_admitted=4)).encode()))
    assert completed_census_counts(spec) == []
    spec['status'].write_text('{"returncode":1}')
    assert completed_census_counts(spec) == []
    spec['status'].write_text('{"returncode":0}')
    counts = {row['metric']: row['functions'] for row in completed_census_counts(spec)}
    assert counts == dict(source_functions=20, compiled=15, own_body_verifier_admitted=4)


def test_compiler_deadline_is_not_a_lowering_decision_and_kernel_fault_goes_to_verifier(tmp_path):
    from tools.eval.whole_image.running_coverage import owner, refusal_cause
    failure = refusal_cause(dict(reason='compiler refused component', returncode=124,
                                 logs=str(tmp_path/'missing')))
    assert failure['stage'] == 'measurement'
    assert owner(failure['stage'], failure['cause']) == 'WK/EXTRACT/NOREFUSE/AOTALL'
    assert owner('measurement', 'verified_load_kernel_fault') == 'U/VERIFY2/VERIFY3'


def test_native_load_statistics_do_not_invent_a_stack_failure(tmp_path):
    native = tmp_path/'native.json'
    native.write_text('[]')
    tiers = tmp_path/'tiers.json'
    load = dict(target='entry', tier='native', native_error=-7,
                native_rejection='verification time 199 usec\nstack depth 56+0\n'
                'processed 0 insns (limit 32000000) max_states_per_insn 0\n')
    tiers.write_text(json.dumps({'functions': [dict(function='entry', tier='native', copies=[dict(load=load)])]}))
    row, = w2_rows(dict(native=native, tiers=tiers))
    assert row['causes'][0]['cause'] == 'native_load_errno_-7_without_diagnostic'
    load['native_rejection'] = ('The function _printk with variable args is unsupported.\n'
                                'stack depth 0+0\nprocessed 0 insns (limit 32000000)\n')
    tiers.write_text(json.dumps({'functions': [dict(function='entry', tier='native', copies=[dict(load=load)])]}))
    row, = w2_rows(dict(native=native, tiers=tiers))
    assert row['causes'][0]['cause'] == 'native_variadic_abi'
    load.update(native_error=-22, native_rejection='Invalid argument')
    tiers.write_text(json.dumps({'functions': [dict(function='entry', tier='native', copies=[dict(load=load)])]}))
    row, = w2_rows(dict(native=native, tiers=tiers))
    assert row['causes'][0]['cause'] == 'native_load_errno_-22_without_diagnostic'


def test_loader_open_failures_match_the_actual_target_and_error(tmp_path):
    native, tiers, stderr, plan = (tmp_path/name for name in ['native.json', 'tiers.json', 'stderr', 'image.tsv'])
    native.write_text('[]')
    plan.write_text('object-0.o\tprogram\tf\tauto\tframes\t1\nobject-1.o\tprogram\tg\tauto\tframes\t2\n')
    stderr.write_text("libbpf: extern (func ksym) 'f': func_proto [24] incompatible with vmlinux [12266]\n"
                      "retained native component\tobject-0.o\t-22\n"
                      "verified rejection\tg\t-13\nR1 invalid mem access 'scalar'\n"
                      "retained native component\tobject-1.o\t-22\n")
    loads = [dict(function=name, tier='native', copies=[dict(load=dict(target=name, tier='native',
             native_error=-22, native_rejection='Invalid argument'))]) for name in ['f', 'g']]
    tiers.write_text(json.dumps(dict(functions=loads)))
    rows = list(w2_rows(dict(native=native, tiers=tiers, stderr=stderr, plan=plan)))
    assert rows[0]['causes'][0]['cause'] == 'native_import_btf_prototype'
    assert rows[0]['causes'][0]['evidence'] == stderr
    assert rows[1]['causes'][0]['cause'] == 'native_load_errno_-22_without_diagnostic'
    stderr.write_text("libbpf: extern (func ksym) 'f': not found in kernel or module BTFs\n"
                      "retained native component\tobject-0.o\t-2\n")
    assert list(w2_rows(dict(native=native, tiers=tiers, stderr=stderr, plan=plan)))[0]['causes'][0]['cause'] == 'native_load_errno_-22_without_diagnostic'


def test_saved_component_varargs_failure_uses_the_current_diagnostic_class(tmp_path):
    from tools.eval.whole_image.running_coverage import component_rows, owner
    row = dict(function='member', tier='native', failures=[dict(component='entry',
        stage='trusted_load', failure_class='other', diagnostic='The function _printk with variable args is unsupported.')])
    (tmp_path/'per-function.jsonl.gz').write_bytes(gzip.compress((json.dumps(row)+'\n').encode()))
    actual, = component_rows(tmp_path)
    assert actual['causes'][0]['cause'] == 'native_variadic_abi'
    assert owner(actual['causes'][0]['stage'], actual['causes'][0]['cause']) == 'U/VERIFY2/VERIFY3'
