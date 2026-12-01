"""Build the LTP syscall cases of the fork, exec, stat and socket families (static, with ltp.py's own library
and compile commands) into OUT/ltp/<name>, for ltp.py --cases OUT.
usage: ltp-subset.py LTP_CHECKOUT OUT   (the checkout is configured first: make autotools; ./configure)"""
import shutil, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tools.eval.correctness import ltp

ltp.CASES = ('fork vfork clone clone3 execve execl execle execlp execv execvp execveat stat lstat fstat fstatat statx '
             'socket socketpair bind connect accept accept4 listen send sendto sendmsg recv recvfrom recvmsg '
             'getsockname getpeername shutdown wait waitpid wait4 waitid exit exit_group pipe pipe2').split()
source, out = Path(sys.argv[1]), Path(sys.argv[2])
if not (source/'include/config.h').is_file():
    subprocess.run(['make', 'autotools'], cwd=source, check=True, stdout=subprocess.DEVNULL)
    subprocess.run(['./configure'], cwd=source, check=True, stdout=subprocess.DEVNULL)
binaries = ltp.build(source, ltp.libltp(source))
(out/'ltp').mkdir(parents=True, exist_ok=True)
for binary in binaries:
    shutil.copy2(binary, out/'ltp'/binary.name)
print(len(binaries), 'built:', ' '.join(b.name for b in binaries))
