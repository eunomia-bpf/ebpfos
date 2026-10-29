"""Runtime scope use belongs to its named subprogram, including static callees."""
from runtime_scopes import record_runtime_scopes


def test_native_scalar_context_assumption_names_its_original_entry():
    raw = "func 'native_output' relies on verifier option B: native scalar context object (8 bytes)\n"
    row = dict(function='native_output', verifier_scope_options=[])
    record_runtime_scopes(row, raw)
    assert row['function_verifier_scope_options'] == {'native_output': ['B']}
    assert row['scope_own_runtime_options'] == ['B']
    caller = dict(function='other_member', verifier_scope_options=[])
    record_runtime_scopes(caller, raw)
    assert caller['scope_own_runtime_options'] == []


def test_named_runtime_options_do_not_spill_to_caller():
    row = dict(function='caller', verifier_scope_options=['C'])
    record_runtime_scopes(row, "func#1 relies on verifier option F; name='callee'\n"
                          "func#0 relies on verifier option E; name='caller'\n")
    assert row['function_verifier_scope_options'] == {'callee': ['F'], 'caller': ['E']}
    assert row['verifier_scope_options'] == ['C', 'E']


def test_missing_names_and_historical_scope_remain_partial():
    row = dict(function='root', verifier_scope_options=None)
    record_runtime_scopes(row, "func#0 relies on verifier option F; name='<unknown>'\n")
    assert row['scope_runtime_options'] == [] and row['verifier_scope_options'] is None
    assert row['scope_runtime_unmapped'] == [dict(subprogram=0, option='F')]
    assert row['verifier_tier_complete'] is False


def test_legacy_global_names_and_encoded_static_names():
    row = dict(function='source.name', verifier_scope_options=[])
    record_runtime_scopes(row, "func#2 relies on verifier option F; name='__wk_btf_736f757263652e6e616d65'\n"
                          "Validating other() func#1...\nfunc#1 relies on verifier option E\n")
    assert row['function_verifier_scope_options'] == {'other': ['E'], 'source.name': ['F']}
    assert row['verifier_scope_options'] == ['F']


def test_admission_completes_current_metadata_after_runtime_use():
    row = dict(function='root', verifier_scope_options=['E'],
               scope_metadata_complete=True, admitted=True)
    record_runtime_scopes(row, "func#0 relies on verifier option F; name='root'\n")
    assert row['verifier_scope_options'] == ['F']
    assert row['verifier_tier'] == 'F' and row['verifier_tier_complete']
    row['admitted'] = False
    record_runtime_scopes(row, '')
    assert not row['verifier_tier_complete']


def test_complete_current_record_merges_all_declared_and_used_options():
    from tools.componentizer.scope.prepare import context_records
    row = dict(function='root', compiled=True)
    preparation = dict(verifier_scope_enabled=['E', 'F'], verifier_scope_options=['E'],
                       scope_record_status='recorded', scope_unit_complete=True,
                       scope_unit_members=['root'], scope_unit_options=['E'],
                       scope_argument_contracts=dict(status='observed', options=['B']))
    report = [dict(id=0, function='root', preparation_scope_record=preparation,
                   D_candidate=True, D_context_sources=['bpf_this_cpu_ptr'])]
    context_records(report, {0: row})
    assert row['verifier_scope_options'] == ['B', 'D', 'E'] and not row['verifier_tier_complete']
    row['admitted'] = True
    record_runtime_scopes(row, "func#0 relies on verifier option F; name='root'\n"
                               "func#0 relies on verifier option E; name='root'\n")
    assert row['verifier_scope_options'] == ['B', 'D', 'E', 'F'] and row['verifier_tier_complete']


def test_selected_callee_evidence_keeps_its_own_scope():
    from subprograms import collect_evidence
    target = dict(id=1, function='callee', compiled=True, admitted=False,
                  verifier_scope_options=['C'], scope_metadata_complete=True)
    caller = dict(id=0, function='caller', compiled=True, admitted=False,
                  function_verifier_scope_options={'caller': ['E'], 'callee': ['F']},
                  subprogram_verdicts=[dict(function='callee', subprogram=1, verdict='admitted')])
    collect_evidence([caller, target])
    assert target['verifier_scope_options'] == ['C', 'F']
    assert target['verifier_tier_complete']


def test_truncated_logs_cannot_complete_scope_records():
    row = dict(function='root', verifier_scope_options=[], scope_metadata_complete=True,
               admitted=True, verifier_log_full=True)
    record_runtime_scopes(row, '')
    assert not row['verifier_tier_complete']


def test_unit_members_include_callees_but_exclude_loader_factories():
    row = dict(function='root', verifier_scope_options=['E'], admitted=True,
               scope_metadata_complete=True, scope_unit_members=['root', 'wait'])
    record_runtime_scopes(row, "func#2 relies on verifier option E; name='wait'\n"
                              "func#0 relies on verifier option F; name='loader_factory'\n")
    assert row['scope_own_runtime_options'] == []
    assert row['scope_runtime_options'] == ['E']
    assert row['verifier_scope_options'] == ['E']
