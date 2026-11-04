#!/usr/bin/env python3
"""Publish the complete retry while preserving the preceding known-object fault."""
import csv,importlib.util,json
from pathlib import Path
HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('entry_finish',HERE.parent/'ready-entry-round4/finish.py')
finish=importlib.util.module_from_spec(spec);spec.loader.exec_module(finish)
finish.HERE=HERE
finish.STATE=finish.ROOT/'.build/wk-whole-kernel/ready-entry-round7-current.json'
def after():
 p=HERE/'result-summary.csv';r=list(csv.DictReader(p.open()));r += [dict(metric='total_actual_KVM_boots_including_initial_fault_attempt',value=5),dict(metric='initial_incomplete_fault_guests',value=1),dict(metric='initial_completed_native_guests',value=1)]
 with p.open('w')as f:q=csv.DictWriter(f,fieldnames=list(r[0]),lineterminator='\n');q.writeheader();q.writerows(r)
 p=HERE/'analysis.md';t=p.read_text().replace('**Host preparation is running;zero new guest verdicts or link credit.**','**Preparation and a separate three-boot retry completed. The initial faulting attempt remains failed.**');t+='''\n## Complete retry and fault accounting\n\nThere are **five actual KVM boots in this study**:initial native+incomplete faulting compiled,then a separate native/compiled/injected-failure retry. The retry's existing filter withholds the exact known bad object;it offers37 of38 emitted objects. Only the two actual checked names in its complete receipts receive link credit. The initial fault is not repaired,its guest did not roll back,and it contributes0 credit. [Initial runtime inputs](failed-runtime-readback.csv) check the compressed first controller,manager,observer and snapshots before cleanup. All final checked object/field/IR files also match the normal replay.\n\nThe first host diagnostic projection collapsed three0-instruction `__noreturn` attachment refusals into `no_diagnostic`. Actual logs explicitly refuse fexit/fsession/fmod_ret attachments to `__x64_sys_exit`,`__x64_sys_exit_group` and `kthread_complete_and_exit`. The shared terminal reader now keeps that message;the class is attachment with ownerRT/P,not three unknown/rejected bodies. Two structured unresolved-native-text refusals likewise retain their own cause and ownerP. Nine attribution controls cover the observed shapes. No compiler,verifier answer or PC changes,and no guest rerun for diagnostic repair.\n''';p.write_text(t)
if __name__=='__main__':finish.main();after()
