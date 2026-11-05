"""Library handlers exposed by the evaluation command.

The boolean retains each handler's original use of its return value as the
process exit status. Handlers that only printed their result still exit zero.
"""
CENSUS = {
    'image-workloads': ('image_workloads', False),
    'image-tiers': ('image_tiers', False),
    'cache': ('cache', False),
    'checkpoint-delta': ('checkpoint_delta', False),
    'context-report': ('context_report', False),
    'hub-checks': ('hub_checks', False),
    'regression-matrix': ('regression_matrix', True),
    'resume-open-image': ('resume_open_image', False),
    'run': ('run', False),
    'scope-integer-record': ('scope_integer_record', False),
    'scope-integer-record-report': ('scope_integer_record_report', False),
    'scope-ready': ('scope_ready', False),
    'scope-saved': ('scope_saved', False),
    'tiers': ('tiers', False),
}

BASELINES = {
    'summary': ('summary', False),
}
