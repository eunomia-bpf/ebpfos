#!/usr/bin/env python3
"""Validate the actual payback decision and preserve every charged interval."""
from pathlib import Path
import argparse,gzip,importlib.util,json
ROOT=Path(__file__).resolve().parents[4]
spec=importlib.util.spec_from_file_location('holdout',ROOT/'experiments/eval/agent-evolution/task-agent-holdout/report.py');holdout=importlib.util.module_from_spec(spec);spec.loader.exec_module(holdout)
def extract(raw,out):
 counts=holdout.extract(raw,out,arms=['forward'],payback=True);costs=holdout.read(raw/'forward/cost-decisions.csv.gz');assert len(costs)==6
 for r in costs:
  saving=int(r['minimum_saving_per32768_ns']);cost=int(r['qualification_ns']);r.update(projected_remaining_saving_ns=saving*int(r['remaining_units'])//32768,projected_payback_units=cost*32768//saving+1 if saving else'',scope='Observed finite-window rate projection; qualification includes actual native controls/reporting; not measured future profit')
 holdout.write(out/'cost-decisions.csv',costs);controls=holdout.read(raw/'payback-host-controls.csv.gz');assert len(controls)==9 and all(r['passed']=='1'for r in controls);holdout.write(out/'host-controls.csv',controls)
 legacy=[r for r in costs if r['objective']=='unchanged-legacy-client'];assert not any(r['final_keep']=='1'for r in legacy);counts.update(host_math_controls=len(controls));holdout.write(out/'counts.csv',[dict(metric=k,value=v)for k,v in counts.items()])
 table='\n'.join(f"| {r['copy']} | {r['timing_keep']} | {int(r['qualification_ns'])/1e9:.3f} | {int(r['cold_setup_ns'])/1e6:.3f} | {int(r['projected_remaining_saving_ns'])/1e6:.3f} | {r['projected_payback_units']} | {r['final_keep']} |"for r in legacy)
 (out/'analysis.md').write_text(f'''# The live agent charges qualification before a short-task keep

One new real KVM boot re-admits three copies of the exact original/proposal mmap bodies and applies a measured payback rule to RT's actual per-task entry loop. The [preceding calculation](../task-agent-cost/analysis.md) found that the historical four steady-rate keeps did not repay5.32–5.59s of qualification within their65,536 remaining allocations. This run **executes** the cost-aware decision;it does not retroactively change those historical keeps.

After the same pilot and three original/proposal/original holdouts,the controller measures qualification wall time before selection. It includes actual selected/control work,checks,reporting and prior selection requests. A measured initial setup interval covers streams,manager/body admission,view construction,backing setup and fork;its complete cost is charged to the first resident-copy alternative. Later copies reuse that already loaded cohort. Both objective rows share earlier qualification windows and are alternative decision charges,not additive costs. The stronger prealigned objective also includes earlier legacy evaluation elapsed since training start;it is a conservative shared-session charge and already fails the fewer-call criterion. Host policy composition,initial source/native profiling,KVM startup,final work and restoration are outside these guest intervals;this is not a complete cold-start accounting claim.

A keep requires the pilot,all holdouts and fewer calls,then `observed_saving*remaining_units > qualification_ns*observed_units`. Saving is the minimum nonnegative difference against both adjacent originals across all three holdouts. Remaining work is the actual65,536-unit final workload;the measured trial width is32,768. The shared [integer helper](../agent_payback.h) uses128-bit cross-products to preserve the strict comparison without overflow/truncation. Nine [host controls](host-controls.csv) include a real observed short/first-profitable horizon,equality,zero observations and64-bit-overflow cases;these are diagnostics,not extra KVM claims.

| Copy | Timing-only keep | Charged qualification s | Included cold setup ms | Projected remaining saving ms | Projected payback units | Actual cost-aware keep |
|---|---:|---:|---:|---:|---:|---:|
{table}

[Actual cost decisions](cost-decisions.csv) retain each timestamp,charge,forecast and decision. The reader recomputes the rate from actual holdout rows,checks qualification timing against training/last-original/final-selection requests,then verifies final selected versions and observed call counts. Timing-qualified keeps rejected solely by the new cost condition:{counts['cost_gate_rollbacks']}. All three legacy cases end on original code;the stronger native objective also rejects all three. The same selected task then executes the final workload and original retry probe;the other held process stays native while views are active. No posthoc edit or placeholder body supplies execution evidence.

All{counts['checks']:,} checks pass across{counts['allocation_units']:,} allocation units and{counts['mmap_calls']:,} actual mmap/munmap pairs. All six loaded graph instances release. [Samples](samples.csv), [holdouts](holdouts.csv), [issued requests](requests.csv), [final decisions](final-decisions.csv), [counts](counts.csv), [research questions](research-questions.csv). This is a bounded deterministic policy-template agent and an additional decision in the same no-hook mmap loop;the demonstration count stays two and whole-image gain is zero.

This short-run refusal is not a measured long-horizon gain. Forecasts extrapolate finite observations;host interference,history and future drift remain. Qualification is already paid when this gate runs:it prevents promoting a short remaining workload as a profitable deployment,but does not recover that sunk work or demonstrate optimal pre-screening. The [prior holdout study](../task-agent-holdout/analysis.md) retains four actual timing-only keeps and its rejected pilot that later passed. Every adverse window remains. Complete workloads use checked CLOCK_MONOTONIC; [selection API latency](selection-latency.csv) stays separate from ordinary-call cost and machine pause. [Matched calls](../task-placement/analysis.md) and [dense worker continuity](../switch-continuity-dense/analysis.md) keep their separate scopes.

Raw:`{raw.relative_to(ROOT)}/`;exact derived inputs/controller/source,build/QEMU commands,actual serial,verifier/JIT/export/selection logs and all samples. Image4ef3acb80f74 is read in place,4CPUs/2GiB,actualTSC before/after;inherited2048-subprogram ceiling versus upstream256 and million-instruction budget unchanged. No new kernel/verifier/JIT/KOperation or canonical copies. Native mmap retains allocator/state ownership;general mixed-state,asynchronous routing and layout migration remain open. Replay:[run.py](../task-agent-cost/run.py) `--prepare`,then`--state STATE`;this reader `--raw RAW --out OUT`.
''')
 controls_path=raw/'reader-controls.json.gz'
 if controls_path.exists():
  controls=json.loads(gzip.decompress(controls_path.read_bytes()));assert len(controls)==2 and all(r['rejected']for r in controls);holdout.write(out/'reader-controls.csv',controls)
  with(out/'analysis.md').open('a')as f:f.write('\nTwo additional host reader controls alter the cost-fit decision or measured qualification charge in actual receipts;both refuse extraction. [Controls](reader-controls.csv) validate readback,not additional kernel execution.\n')
 receipt=raw/'retirement.json.gz'
 if receipt.exists():
  retired=json.loads(gzip.decompress(receipt.read_bytes()));holdout.write(out/'retirements.csv',retired['removed'])
  with(out/'analysis.md').open('a')as f:f.write('\nAfter result commit`'+retired['result_commit']+'` was pushed,the completed owned build and older task-agent raw payloads were retired after archive/readback checks. [Retirements](retirements.csv) retain allocation counts;three task-agent replay inputs remain frozen along with the older three foundation inputs. Only the latest holdout/payback full raw runs and active census remain.\n')
 return counts
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();print(json.dumps(extract(a.raw.resolve(),a.out.resolve()),indent=2))
if __name__=='__main__':main()
