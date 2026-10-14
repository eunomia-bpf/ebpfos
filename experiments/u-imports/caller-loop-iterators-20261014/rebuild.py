from pathlib import Path
import gzip,json,tarfile,subprocess
ROOT=Path('/workspaces/repository');B=ROOT/'.build/u-caller-iterators-20261014';R=ROOT/'results/u-caller-iterators-20261014'
B.mkdir(exist_ok=True);source=B/'source';source.mkdir(exist_ok=True)
with tarfile.open(R/'compiler-source-after.tar.gz') as t:t.extractall(source,filter='data')
command=json.loads(gzip.open(R/'build-analysis-invalidation-fixed.gz','rt').readline())['argv']
p=subprocess.run(command,cwd=ROOT,capture_output=True);p.check_returncode()
print('candidate compiler rebuilt from retained complete source')
