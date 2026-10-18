"""Run independent guest arms concurrently, retaining every terminal outcome."""
from concurrent.futures import ThreadPoolExecutor
import gzip,json,time


def run_guests(arms, run, *, jobs=2, receipt):
    """Join all guests before a differential reader consumes either arm.

    Each arm owns its staging/output label. Verification and publication stay
    inside its guest; concurrency never shares a running kernel or journal.
    """
    if jobs not in (1,2,3):raise ValueError('guest jobs must be 1, 2 or 3')
    arms=list(arms)
    if len(set(arms))!=len(arms):raise ValueError('guest arm labels must be unique')
    start=time.monotonic()
    def execute(arm):
        began=time.monotonic()
        try:
            run(arm)
            return dict(arm=arm,start_seconds=began-start,
                        end_seconds=time.monotonic()-start,ok=True,error='')
        except Exception as error:
            return dict(arm=arm,start_seconds=began-start,
                        end_seconds=time.monotonic()-start,ok=False,
                        error=type(error).__name__+': '+str(error))
    with ThreadPoolExecutor(max_workers=jobs)as pool:
        results=list(pool.map(execute,arms))
    report=dict(jobs=jobs,wall_seconds=time.monotonic()-start,arms=results,
                scope='guest staging, boot, execution and export; excludes build/preparation and differential readback')
    receipt.parent.mkdir(parents=True,exist_ok=True)
    receipt.write_bytes(gzip.compress(json.dumps(report).encode()))
    failed=[row for row in results if not row['ok']]
    if failed:raise RuntimeError('guest arms failed: '+'; '.join(row['arm']+': '+row['error']for row in failed))
    return report
