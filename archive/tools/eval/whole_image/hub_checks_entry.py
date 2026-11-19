"""Retired hub watch/CLI fragment from cf570b4439; globals belong to its original module.

Function bodies are preserved; this fragment is not a relocated command.
"""
import argparse
import fcntl
from tools.common import file_lock
from tools.eval.cli import command as evaluation_command


def watch(parent):
    state=ROOT/'.build/wk-hub-checks-state.json'
    saved=json.loads(state.read_text()) if state.exists() else {}
    cursor=saved.get('cursor',subprocess.check_output(['git', '-C', str(ROOT), *('rev-parse', 'refs/remotes/origin/main')], text=True).strip())
    incomplete=saved.get('incomplete',[])
    completed=saved.get('last_completed')
    guest_context=saved.get('guest_context')
    if guest_context is None:
        _,previous=previous_hub_result()
        if previous:guest_context=[previous.get('image'),previous.get('btf')]
    retries=0
    def persist():
        state.write_text(json.dumps(dict(cursor=cursor,last_completed=completed,
            incomplete=incomplete,guest_context=guest_context)))
    def attempt(revision):
        nonlocal completed,retries,guest_context
        selected=latest_prepared_parent(parent)
        p=subprocess.run([*evaluation_command(str(Path(__file__).resolve())),'--revision',revision,'--parent',str(selected)],cwd=ROOT)
        if p.returncode:
            if revision not in incomplete:incomplete.append(revision)
            retries+=1
            print('hub check incomplete; evidence retained; full watcher continues:',revision,flush=True)
        else:
            # A completed current scope supersedes older retry work. Their
            # published failures remain failures, never inferred verdicts.
            incomplete.clear()
            completed=revision;retries=0
            _,result=previous_hub_result()
            guest_context=[result['image'],result['btf']]
        persist()
    if not saved:attempt(cursor)
    while True:
        flush(ROOT)
        retire_ready_scopes()
        ran=False
        for revision in pushed_events(cursor):
            changed=rule_change(cursor,revision)
            if changed:
                print('pushed hub rules',revision,changed,flush=True)
                attempt(revision);ran=True
            cursor=revision;persist()
        if not ran and prepared_guest_context(latest_prepared_parent(parent))!=guest_context and retries<3:
            print('prepared verifier guest changed; scoped hub refresh',flush=True)
            attempt(cursor);ran=True
        if not ran and incomplete and retries<3:
            time.sleep(60);attempt(incomplete[-1])
        else:time.sleep(10)


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--parent',type=Path,required=True);parser.add_argument('--revision');parser.add_argument('--watch',action='store_true');parser.add_argument('--kernel-build',type=Path);parser.add_argument('--hub',action='append',choices=list(HUBS));args=parser.parse_args()
    if args.hub:
        globals()['HUBS']={name:HUBS[name] for name in args.hub}
    if args.watch and (args.hub or args.kernel_build):
        parser.error('candidate image/hub selection applies to one scoped check')
    if args.watch:
        with file_lock(ROOT/'.build/wk-hub-checks.lock', fcntl.LOCK_EX|fcntl.LOCK_NB):
            watch(args.parent.resolve())
    else:
        revision=subprocess.check_output(['git', '-C', str(ROOT), *('rev-parse', args.revision or 'refs/remotes/origin/main')], text=True).strip();subprocess.run(['git','merge-base','--is-ancestor',revision,'refs/remotes/origin/main'],cwd=ROOT,check=True)
        check(revision,latest_prepared_parent(args.parent.resolve()),args.kernel_build.resolve() if args.kernel_build else None)
