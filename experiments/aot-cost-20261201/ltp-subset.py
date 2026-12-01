"""Build the LTP syscall cases of the fork, exec, stat and socket families (static, as ltp.py builds them)
into OUT/ltp/<name>, for ltp.py --cases OUT.   usage: ltp-subset.py LTP_CHECKOUT OUT"""
import re, shutil, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tools.eval.correctness import ltp

FAMILIES = ('fork|vfork|clone|clone3|execve|execl|execle|execlp|execv|execvp|execveat|stat|stat64|lstat|lstat64|fstat|'
            'fstat64|fstatat|newfstatat|statx|socket|socketpair|bind|connect|accept|accept4|listen|send|sendto|sendmsg|'
            'recv|recvfrom|recvmsg|getsockname|getpeername|shutdown|wait|waitpid|wait4|waitid|exit|exit_group|pipe|pipe2')
pattern = re.compile(r'^(%s)[0-9_]*(_child)?$' % FAMILIES)
source, out = Path(sys.argv[1]), Path(sys.argv[2])
binaries = ltp.build(source, ltp.libltp(source))
(out/'ltp').mkdir(parents=True, exist_ok=True)
chosen = [b for b in binaries if pattern.match(b.name)]
for binary in chosen:
    shutil.copy2(binary, out/'ltp'/binary.name)
print(len(binaries), 'built;', len(chosen), 'chosen:', ' '.join(b.name for b in chosen))
