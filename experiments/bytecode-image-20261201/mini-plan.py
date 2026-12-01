"""Cut a small plan out of a whole-image plan: the lines of the named definitions, in one shard.

usage: python3 mini-plan.py PLAN OUT DEFINITION...   (OUT must not exist)
"""
import json
import shutil
import sys
from pathlib import Path

plan, out, names = Path(sys.argv[1]), Path(sys.argv[2]), set(sys.argv[3:])
out.mkdir()
lines = []
for shard in sorted(plan.glob('shard-*.tsv')):
    for line in shard.read_text().splitlines():
        fields = line.split('\t')
        if fields[1] in names:
            lines.append(line)
            for member in (fields[0], fields[4]):
                if member != '-':
                    shutil.copy2(plan/member, out/member)
(out/'shard-000.tsv').write_text(''.join(line+'\n' for line in lines))
summary = json.loads((plan/'plan.json').read_text())
summary.update(definitions=len(lines), shards=[dict(plan='shard-000.tsv', definitions=len(lines))])
(out/'plan.json').write_text(json.dumps(summary, indent=1)+'\n')
print(len(lines), 'definitions of', len(names), 'named')
