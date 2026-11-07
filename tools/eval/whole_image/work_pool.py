"""Bound unfinished work while retaining compiler intermediates."""
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait


def results(items, worker, jobs):
    remaining = iter(items)
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        pending = set()
        def submit():
            try:
                item = next(remaining)
            except StopIteration:
                return
            pending.add(pool.submit(worker, item))
        for _ in range(jobs):
            submit()
        try:
            while pending:
                done, unfinished = wait(pending, return_when=FIRST_COMPLETED)
                pending = unfinished
                # Observe errors before issuing any replacement work.
                for future in done:
                    future.result()
                for future in done:
                    yield future.result()
                    submit()
        finally:
            for future in pending:
                future.cancel()
