"""Read and summarize saved argument-contract observations.

The retired compiler scan/variant builder is preserved in
archive/tools/eval/whole_image/scope_arguments.py.
"""
from collections import Counter
from tools.common import json_lines


def read_rows(path, fields=None):
    return [{key: row[key] for key in fields} if fields else row for row in json_lines(path)]


def summarize(originals, scans):
    expected = {str(row['id']): row['function'] for row in originals if row['compiled']}
    actual = {str(row['id']): row['function'] for row in scans}
    if len(actual) != len(scans) or actual != expected:
        raise ValueError('scope scan must retain every compiled original exactly once')
    counts = Counter(row['status'] for row in scans)
    return dict(originals=len(originals), compiled=len(expected), statuses=dict(counts),
        A_candidate_functions=sum(bool(row.get('A_candidates')) for row in scans),
        B_candidate_functions=sum(bool(row.get('B_candidates')) for row in scans),
        D_context_functions=sum(bool(row.get('D_candidate')) for row in scans),
        existing_untrusted_argument_functions=sum(bool(row.get('existing_untrusted')) for row in scans),
        admission_gain_measured=False, new_KVM_runs=0, default_pipeline_changed=False)
