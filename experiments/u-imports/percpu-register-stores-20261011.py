#!/usr/bin/env python3
"""Register GS store family; selected controls only, no whole-image run."""
import importlib.util
from pathlib import Path
import gzip
ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('u_register_guests',ROOT/'experiments/u-imports/percpu-stores-20261011.py')
control=importlib.util.module_from_spec(spec);spec.loader.exec_module(control)
control.BUILD=ROOT/'.build/u-gs-register'
control.RAW=ROOT/'results/u-percpu-register-stores-20261011'
if __name__=='__main__':
    control.main()
    for path in [Path(__file__),ROOT/'tools/componentizer/plan/koperation_emitter.h',
                 ROOT/'tools/componentizer/plan/koperation_result.h']:
        control.packed(control.RAW/'sources'/(path.name+'.gz'),path.read_bytes())
    for path in (control.BUILD/'host-final-checked').glob('*'):
        control.packed(control.RAW/'host'/(path.name+'.gz'),path.read_bytes())
    for name in ['compile-logs-cr4_init','compile-logs-update_spec_ctrl',
                 'compile-logs-event_filter_pid_sched_switch_probe_pre']:
        for path in (control.BUILD/name).glob('*.gz'):
            dest=control.RAW/name;dest.mkdir(exist_ok=True)
            (dest/path.name).write_bytes(path.read_bytes())
