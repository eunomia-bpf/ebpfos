import gzip
import json

from tools.eval.whole_image.scope_results import invalidate_context, recover_context


def test_complete_observation_recovers_without_changing_its_proof_status(tmp_path):
    report = tmp_path/'scope/context-records.jsonl.gz'
    report.parent.mkdir()
    record = dict(id=1, function='f', D_candidate=True, D_context_sources=['source'],
        preparation_scope_record=dict(verifier_scope_options=[], scope_record_status='recorded'))
    payload = gzip.compress((json.dumps(record)+'\n').encode())
    report.write_bytes(payload)
    rows = {1: dict(function='f', compiled=True)}
    assert recover_context(tmp_path, rows)
    assert rows[1]['scope_context_options'] == ['D']
    assert rows[1]['verifier_tier_complete'] is False
    assert rows[1]['verifier_scope_options'] is None
    rows[2] = dict(function='new', compiled=True)
    assert not recover_context(tmp_path, rows)
    invalidate_context(tmp_path)
    assert not report.exists()
    prior, = report.parent.glob('context-records-before-compilation-*.jsonl.gz')
    assert prior.read_bytes() == payload
    assert not recover_context(tmp_path, rows)


def test_incomplete_or_wrong_observation_requires_source_inspection(tmp_path):
    report = tmp_path/'scope/context-records.jsonl.gz'
    report.parent.mkdir()
    report.write_bytes(b'partial gzip')
    assert not recover_context(tmp_path, {1: dict(function='f', compiled=True)})
    report.write_bytes(gzip.compress(b'{"id":1,"function":"different"}\n'))
    assert not recover_context(tmp_path, {1: dict(function='f', compiled=True)})


def test_terminal_observation_requires_the_completed_unit_set_and_real_table(tmp_path):
    from tools.eval.whole_image.scope_results import recover_authority
    report, table = tmp_path/'terminal-field-authority.json.gz', tmp_path/'field-authority.tsv.gz'
    report.write_bytes(gzip.compress(json.dumps(dict(units=[dict(id=1, function='f')])).encode()))
    table.write_bytes(gzip.compress(b'function\tbtf_id\toffset\tsize\nf\t1\t0\t8\n'))
    rows = {1: dict(id=1, function='f', compiled=True)}
    assert recover_authority(tmp_path, rows)
    rows[2] = dict(id=2, function='new', compiled=True)
    assert not recover_authority(tmp_path, rows)
    del rows[2]
    table.write_bytes(b'partial gzip')
    assert not recover_authority(tmp_path, rows)
    invalidate_context(tmp_path)
    assert not report.exists()
    assert len(list(tmp_path.glob('terminal-field-authority-before-compilation-*.json.gz'))) == 1
