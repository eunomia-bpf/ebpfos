"""Check declared child framework sessions independently of child exit status."""
import gzip,json
from pathlib import Path
from runtime.link.transactions import check_replies


def stage_nested_sessions(plan,files,out):
    for index,session in enumerate(plan.get('nested_sessions',[])):
        if session.get('scope','global')not in ['global','task']:
            raise ValueError('nested scope must be global or task')
        # This is the exact file staged for the guest, not a later build-tree read.
        requests=Path(files[session['commands']]).read_bytes()
        (out/f'nested-{index}-requests.jsonl.gz').write_bytes(gzip.compress(requests))


def check_nested_sessions(plan,out):
    for index,session in enumerate(plan.get('nested_sessions',[])):
        def lines(path):
            return [json.loads(line)for line in gzip.decompress(path.read_bytes()).splitlines()if line.strip()]
        commands=lines(out/f'nested-{index}-requests.jsonl.gz')
        replies=lines(out/'compiled'/(session['results']+'.gz'))
        try:
            receipt=check_replies(commands,replies,require_bindings=True,scope=session.get('scope','global'))
        except RuntimeError as error:
            raise RuntimeError(f'nested session {index}: {error}')from error
        (out/f'nested-{index}-transactions.json.gz').write_bytes(gzip.compress(json.dumps(receipt).encode()))
