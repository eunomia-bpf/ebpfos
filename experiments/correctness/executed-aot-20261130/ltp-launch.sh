/bin/busybox cat /proc/meminfo > /output/meminfo-before-apps
( echo 1 > /proc/sys/kernel/bpf_stats_enabled ) 2>/output/bpf-stats-enable.stderr
echo $? > /output/bpf-stats-enable.rc
PYTHONHOME=/usr PYTHONDONTWRITEBYTECODE=1 /usr/bin/python3.12 /measure-observations.py --guest-bpf-stats --definitions /definition-programs.json --stop-file /output/program-counts-stop > /output/program-counts.jsonl 2>/output/program-counts.stderr &
stats_pid=$!
/bin/busybox cat /proc/stat > /output/contention-start.stat
echo CASE_APPLICATIONS_START > /dev/console
exec 2>/output/controller.stderr
/bin/busybox ln -s busybox /bin/sh
/bin/busybox mkdir -p /tmp /dev/shm
/bin/busybox mount -t tmpfs none /tmp
/bin/busybox mount -t tmpfs none /dev/shm
/bin/busybox rm -f /tmp/ltp_ipc
export LTP_IPC_PATH=/tmp/ltp_ipc
cd /tmp
echo CASE_CORRECTNESS_START > /dev/console
/bin/busybox timeout 60 /ltp/access01 > /output/access01.out 2>&1; echo $? > /output/access01.rc
/bin/busybox timeout 60 /ltp/access02 > /output/access02.out 2>&1; echo $? > /output/access02.rc
/bin/busybox timeout 60 /ltp/access03 > /output/access03.out 2>&1; echo $? > /output/access03.rc
/bin/busybox timeout 60 /ltp/access04 > /output/access04.out 2>&1; echo $? > /output/access04.rc
/bin/busybox timeout 60 /ltp/chdir01 > /output/chdir01.out 2>&1; echo $? > /output/chdir01.rc
/bin/busybox timeout 60 /ltp/chdir02 > /output/chdir02.out 2>&1; echo $? > /output/chdir02.rc
/bin/busybox timeout 60 /ltp/chdir04 > /output/chdir04.out 2>&1; echo $? > /output/chdir04.rc
/bin/busybox timeout 60 /ltp/chmod01 > /output/chmod01.out 2>&1; echo $? > /output/chmod01.rc
/bin/busybox timeout 60 /ltp/chmod03 > /output/chmod03.out 2>&1; echo $? > /output/chmod03.rc
/bin/busybox timeout 60 /ltp/chmod05 > /output/chmod05.out 2>&1; echo $? > /output/chmod05.rc
/bin/busybox timeout 60 /ltp/chmod06 > /output/chmod06.out 2>&1; echo $? > /output/chmod06.rc
/bin/busybox timeout 60 /ltp/chmod07 > /output/chmod07.out 2>&1; echo $? > /output/chmod07.rc
/bin/busybox timeout 60 /ltp/chmod08 > /output/chmod08.out 2>&1; echo $? > /output/chmod08.rc
/bin/busybox timeout 60 /ltp/chmod09 > /output/chmod09.out 2>&1; echo $? > /output/chmod09.rc
/bin/busybox timeout 60 /ltp/chroot01 > /output/chroot01.out 2>&1; echo $? > /output/chroot01.rc
/bin/busybox timeout 60 /ltp/chroot02 > /output/chroot02.out 2>&1; echo $? > /output/chroot02.rc
/bin/busybox timeout 60 /ltp/chroot03 > /output/chroot03.out 2>&1; echo $? > /output/chroot03.rc
/bin/busybox timeout 60 /ltp/chroot04 > /output/chroot04.out 2>&1; echo $? > /output/chroot04.rc
/bin/busybox timeout 60 /ltp/close01 > /output/close01.out 2>&1; echo $? > /output/close01.rc
/bin/busybox timeout 60 /ltp/close02 > /output/close02.out 2>&1; echo $? > /output/close02.rc
/bin/busybox timeout 60 /ltp/creat01 > /output/creat01.out 2>&1; echo $? > /output/creat01.rc
/bin/busybox timeout 60 /ltp/creat03 > /output/creat03.out 2>&1; echo $? > /output/creat03.rc
/bin/busybox timeout 60 /ltp/creat04 > /output/creat04.out 2>&1; echo $? > /output/creat04.rc
/bin/busybox timeout 60 /ltp/creat05 > /output/creat05.out 2>&1; echo $? > /output/creat05.rc
/bin/busybox timeout 60 /ltp/creat06 > /output/creat06.out 2>&1; echo $? > /output/creat06.rc
/bin/busybox timeout 60 /ltp/creat07 > /output/creat07.out 2>&1; echo $? > /output/creat07.rc
/bin/busybox timeout 60 /ltp/creat07_child > /output/creat07_child.out 2>&1; echo $? > /output/creat07_child.rc
/bin/busybox timeout 60 /ltp/creat08 > /output/creat08.out 2>&1; echo $? > /output/creat08.rc
/bin/busybox timeout 60 /ltp/creat09 > /output/creat09.out 2>&1; echo $? > /output/creat09.rc
/bin/busybox timeout 60 /ltp/dup01 > /output/dup01.out 2>&1; echo $? > /output/dup01.rc
/bin/busybox timeout 60 /ltp/dup02 > /output/dup02.out 2>&1; echo $? > /output/dup02.rc
/bin/busybox timeout 60 /ltp/dup03 > /output/dup03.out 2>&1; echo $? > /output/dup03.rc
/bin/busybox timeout 60 /ltp/dup04 > /output/dup04.out 2>&1; echo $? > /output/dup04.rc
/bin/busybox timeout 60 /ltp/dup05 > /output/dup05.out 2>&1; echo $? > /output/dup05.rc
/bin/busybox timeout 60 /ltp/dup06 > /output/dup06.out 2>&1; echo $? > /output/dup06.rc
/bin/busybox timeout 60 /ltp/dup07 > /output/dup07.out 2>&1; echo $? > /output/dup07.rc
/bin/busybox timeout 60 /ltp/dup3_01 > /output/dup3_01.out 2>&1; echo $? > /output/dup3_01.rc
/bin/busybox timeout 60 /ltp/dup3_02 > /output/dup3_02.out 2>&1; echo $? > /output/dup3_02.rc
/bin/busybox timeout 60 /ltp/fcntl01 > /output/fcntl01.out 2>&1; echo $? > /output/fcntl01.rc
/bin/busybox timeout 60 /ltp/fcntl02 > /output/fcntl02.out 2>&1; echo $? > /output/fcntl02.rc
/bin/busybox timeout 60 /ltp/fcntl03 > /output/fcntl03.out 2>&1; echo $? > /output/fcntl03.rc
/bin/busybox timeout 60 /ltp/fcntl04 > /output/fcntl04.out 2>&1; echo $? > /output/fcntl04.rc
/bin/busybox timeout 60 /ltp/fcntl05 > /output/fcntl05.out 2>&1; echo $? > /output/fcntl05.rc
/bin/busybox timeout 60 /ltp/fcntl07 > /output/fcntl07.out 2>&1; echo $? > /output/fcntl07.rc
/bin/busybox timeout 60 /ltp/fcntl08 > /output/fcntl08.out 2>&1; echo $? > /output/fcntl08.rc
/bin/busybox timeout 60 /ltp/fcntl09 > /output/fcntl09.out 2>&1; echo $? > /output/fcntl09.rc
/bin/busybox timeout 60 /ltp/fcntl10 > /output/fcntl10.out 2>&1; echo $? > /output/fcntl10.rc
/bin/busybox timeout 60 /ltp/fcntl11 > /output/fcntl11.out 2>&1; echo $? > /output/fcntl11.rc
/bin/busybox timeout 60 /ltp/fcntl12 > /output/fcntl12.out 2>&1; echo $? > /output/fcntl12.rc
/bin/busybox timeout 60 /ltp/fcntl13 > /output/fcntl13.out 2>&1; echo $? > /output/fcntl13.rc
/bin/busybox timeout 60 /ltp/fcntl14 > /output/fcntl14.out 2>&1; echo $? > /output/fcntl14.rc
/bin/busybox timeout 60 /ltp/fcntl15 > /output/fcntl15.out 2>&1; echo $? > /output/fcntl15.rc
/bin/busybox timeout 60 /ltp/fcntl16 > /output/fcntl16.out 2>&1; echo $? > /output/fcntl16.rc
/bin/busybox timeout 60 /ltp/fcntl17 > /output/fcntl17.out 2>&1; echo $? > /output/fcntl17.rc
/bin/busybox timeout 60 /ltp/fcntl18 > /output/fcntl18.out 2>&1; echo $? > /output/fcntl18.rc
/bin/busybox timeout 60 /ltp/fcntl19 > /output/fcntl19.out 2>&1; echo $? > /output/fcntl19.rc
/bin/busybox timeout 60 /ltp/fcntl20 > /output/fcntl20.out 2>&1; echo $? > /output/fcntl20.rc
/bin/busybox timeout 60 /ltp/fcntl21 > /output/fcntl21.out 2>&1; echo $? > /output/fcntl21.rc
/bin/busybox timeout 60 /ltp/fcntl22 > /output/fcntl22.out 2>&1; echo $? > /output/fcntl22.rc
/bin/busybox timeout 60 /ltp/fcntl23 > /output/fcntl23.out 2>&1; echo $? > /output/fcntl23.rc
/bin/busybox timeout 60 /ltp/fcntl24 > /output/fcntl24.out 2>&1; echo $? > /output/fcntl24.rc
/bin/busybox timeout 60 /ltp/fcntl25 > /output/fcntl25.out 2>&1; echo $? > /output/fcntl25.rc
/bin/busybox timeout 60 /ltp/fcntl26 > /output/fcntl26.out 2>&1; echo $? > /output/fcntl26.rc
/bin/busybox timeout 60 /ltp/fcntl29 > /output/fcntl29.out 2>&1; echo $? > /output/fcntl29.rc
/bin/busybox timeout 60 /ltp/fcntl30 > /output/fcntl30.out 2>&1; echo $? > /output/fcntl30.rc
/bin/busybox timeout 60 /ltp/fcntl34 > /output/fcntl34.out 2>&1; echo $? > /output/fcntl34.rc
/bin/busybox timeout 60 /ltp/fcntl35 > /output/fcntl35.out 2>&1; echo $? > /output/fcntl35.rc
/bin/busybox timeout 60 /ltp/fcntl36 > /output/fcntl36.out 2>&1; echo $? > /output/fcntl36.rc
/bin/busybox timeout 60 /ltp/fcntl37 > /output/fcntl37.out 2>&1; echo $? > /output/fcntl37.rc
/bin/busybox timeout 60 /ltp/fcntl40 > /output/fcntl40.out 2>&1; echo $? > /output/fcntl40.rc
/bin/busybox timeout 60 /ltp/fstat02 > /output/fstat02.out 2>&1; echo $? > /output/fstat02.rc
/bin/busybox timeout 60 /ltp/fstat03 > /output/fstat03.out 2>&1; echo $? > /output/fstat03.rc
/bin/busybox timeout 60 /ltp/fstatfs01 > /output/fstatfs01.out 2>&1; echo $? > /output/fstatfs01.rc
/bin/busybox timeout 60 /ltp/fstatfs02 > /output/fstatfs02.out 2>&1; echo $? > /output/fstatfs02.rc
/bin/busybox timeout 60 /ltp/ftruncate01 > /output/ftruncate01.out 2>&1; echo $? > /output/ftruncate01.rc
/bin/busybox timeout 60 /ltp/ftruncate03 > /output/ftruncate03.out 2>&1; echo $? > /output/ftruncate03.rc
/bin/busybox timeout 60 /ltp/ftruncate04 > /output/ftruncate04.out 2>&1; echo $? > /output/ftruncate04.rc
/bin/busybox timeout 60 /ltp/getcwd01 > /output/getcwd01.out 2>&1; echo $? > /output/getcwd01.rc
/bin/busybox timeout 60 /ltp/getcwd02 > /output/getcwd02.out 2>&1; echo $? > /output/getcwd02.rc
/bin/busybox timeout 60 /ltp/getcwd03 > /output/getcwd03.out 2>&1; echo $? > /output/getcwd03.rc
/bin/busybox timeout 60 /ltp/getcwd04 > /output/getcwd04.out 2>&1; echo $? > /output/getcwd04.rc
/bin/busybox timeout 60 /ltp/getdents01 > /output/getdents01.out 2>&1; echo $? > /output/getdents01.rc
/bin/busybox timeout 60 /ltp/getdents02 > /output/getdents02.out 2>&1; echo $? > /output/getdents02.rc
/bin/busybox timeout 60 /ltp/getpid01 > /output/getpid01.out 2>&1; echo $? > /output/getpid01.rc
/bin/busybox timeout 60 /ltp/getppid01 > /output/getppid01.out 2>&1; echo $? > /output/getppid01.rc
/bin/busybox timeout 60 /ltp/getppid02 > /output/getppid02.out 2>&1; echo $? > /output/getppid02.rc
/bin/busybox timeout 60 /ltp/link02 > /output/link02.out 2>&1; echo $? > /output/link02.rc
/bin/busybox timeout 60 /ltp/link04 > /output/link04.out 2>&1; echo $? > /output/link04.rc
/bin/busybox timeout 60 /ltp/link05 > /output/link05.out 2>&1; echo $? > /output/link05.rc
/bin/busybox timeout 60 /ltp/link08 > /output/link08.out 2>&1; echo $? > /output/link08.rc
/bin/busybox timeout 60 /ltp/lseek01 > /output/lseek01.out 2>&1; echo $? > /output/lseek01.rc
/bin/busybox timeout 60 /ltp/lseek02 > /output/lseek02.out 2>&1; echo $? > /output/lseek02.rc
/bin/busybox timeout 60 /ltp/lseek07 > /output/lseek07.out 2>&1; echo $? > /output/lseek07.rc
/bin/busybox timeout 60 /ltp/lseek11 > /output/lseek11.out 2>&1; echo $? > /output/lseek11.rc
/bin/busybox timeout 60 /ltp/mkdir02 > /output/mkdir02.out 2>&1; echo $? > /output/mkdir02.rc
/bin/busybox timeout 60 /ltp/mkdir03 > /output/mkdir03.out 2>&1; echo $? > /output/mkdir03.rc
/bin/busybox timeout 60 /ltp/mkdir04 > /output/mkdir04.out 2>&1; echo $? > /output/mkdir04.rc
/bin/busybox timeout 60 /ltp/mkdir05 > /output/mkdir05.out 2>&1; echo $? > /output/mkdir05.rc
/bin/busybox timeout 60 /ltp/mkdir09 > /output/mkdir09.out 2>&1; echo $? > /output/mkdir09.rc
/bin/busybox timeout 60 /ltp/mknod01 > /output/mknod01.out 2>&1; echo $? > /output/mknod01.rc
/bin/busybox timeout 60 /ltp/mknod02 > /output/mknod02.out 2>&1; echo $? > /output/mknod02.rc
/bin/busybox timeout 60 /ltp/mknod03 > /output/mknod03.out 2>&1; echo $? > /output/mknod03.rc
/bin/busybox timeout 60 /ltp/mknod04 > /output/mknod04.out 2>&1; echo $? > /output/mknod04.rc
/bin/busybox timeout 60 /ltp/mknod05 > /output/mknod05.out 2>&1; echo $? > /output/mknod05.rc
/bin/busybox timeout 60 /ltp/mknod06 > /output/mknod06.out 2>&1; echo $? > /output/mknod06.rc
/bin/busybox timeout 60 /ltp/mknod07 > /output/mknod07.out 2>&1; echo $? > /output/mknod07.rc
/bin/busybox timeout 60 /ltp/mknod08 > /output/mknod08.out 2>&1; echo $? > /output/mknod08.rc
/bin/busybox timeout 60 /ltp/mknod09 > /output/mknod09.out 2>&1; echo $? > /output/mknod09.rc
/bin/busybox timeout 60 /ltp/open01 > /output/open01.out 2>&1; echo $? > /output/open01.rc
/bin/busybox timeout 60 /ltp/open02 > /output/open02.out 2>&1; echo $? > /output/open02.rc
/bin/busybox timeout 60 /ltp/open03 > /output/open03.out 2>&1; echo $? > /output/open03.rc
/bin/busybox timeout 60 /ltp/open04 > /output/open04.out 2>&1; echo $? > /output/open04.rc
/bin/busybox timeout 60 /ltp/open06 > /output/open06.out 2>&1; echo $? > /output/open06.rc
/bin/busybox timeout 60 /ltp/open07 > /output/open07.out 2>&1; echo $? > /output/open07.rc
/bin/busybox timeout 60 /ltp/open08 > /output/open08.out 2>&1; echo $? > /output/open08.rc
/bin/busybox timeout 60 /ltp/open09 > /output/open09.out 2>&1; echo $? > /output/open09.rc
/bin/busybox timeout 60 /ltp/open10 > /output/open10.out 2>&1; echo $? > /output/open10.rc
/bin/busybox timeout 60 /ltp/open11 > /output/open11.out 2>&1; echo $? > /output/open11.rc
/bin/busybox timeout 60 /ltp/open12 > /output/open12.out 2>&1; echo $? > /output/open12.rc
/bin/busybox timeout 60 /ltp/open12_child > /output/open12_child.out 2>&1; echo $? > /output/open12_child.rc
/bin/busybox timeout 60 /ltp/open13 > /output/open13.out 2>&1; echo $? > /output/open13.rc
/bin/busybox timeout 60 /ltp/open14 > /output/open14.out 2>&1; echo $? > /output/open14.rc
/bin/busybox timeout 60 /ltp/open15 > /output/open15.out 2>&1; echo $? > /output/open15.rc
/bin/busybox timeout 60 /ltp/open16 > /output/open16.out 2>&1; echo $? > /output/open16.rc
/bin/busybox timeout 60 /ltp/pipe01 > /output/pipe01.out 2>&1; echo $? > /output/pipe01.rc
/bin/busybox timeout 60 /ltp/pipe02 > /output/pipe02.out 2>&1; echo $? > /output/pipe02.rc
/bin/busybox timeout 60 /ltp/pipe03 > /output/pipe03.out 2>&1; echo $? > /output/pipe03.rc
/bin/busybox timeout 60 /ltp/pipe04 > /output/pipe04.out 2>&1; echo $? > /output/pipe04.rc
/bin/busybox timeout 60 /ltp/pipe05 > /output/pipe05.out 2>&1; echo $? > /output/pipe05.rc
/bin/busybox timeout 60 /ltp/pipe06 > /output/pipe06.out 2>&1; echo $? > /output/pipe06.rc
/bin/busybox timeout 60 /ltp/pipe07 > /output/pipe07.out 2>&1; echo $? > /output/pipe07.rc
/bin/busybox timeout 60 /ltp/pipe08 > /output/pipe08.out 2>&1; echo $? > /output/pipe08.rc
/bin/busybox timeout 60 /ltp/pipe09 > /output/pipe09.out 2>&1; echo $? > /output/pipe09.rc
/bin/busybox timeout 60 /ltp/pipe10 > /output/pipe10.out 2>&1; echo $? > /output/pipe10.rc
/bin/busybox timeout 60 /ltp/pipe11 > /output/pipe11.out 2>&1; echo $? > /output/pipe11.rc
/bin/busybox timeout 60 /ltp/pipe12 > /output/pipe12.out 2>&1; echo $? > /output/pipe12.rc
/bin/busybox timeout 60 /ltp/pipe13 > /output/pipe13.out 2>&1; echo $? > /output/pipe13.rc
/bin/busybox timeout 60 /ltp/pipe14 > /output/pipe14.out 2>&1; echo $? > /output/pipe14.rc
/bin/busybox timeout 60 /ltp/pipe15 > /output/pipe15.out 2>&1; echo $? > /output/pipe15.rc
/bin/busybox timeout 60 /ltp/read01 > /output/read01.out 2>&1; echo $? > /output/read01.rc
/bin/busybox timeout 60 /ltp/read02 > /output/read02.out 2>&1; echo $? > /output/read02.rc
/bin/busybox timeout 60 /ltp/read03 > /output/read03.out 2>&1; echo $? > /output/read03.rc
/bin/busybox timeout 60 /ltp/read04 > /output/read04.out 2>&1; echo $? > /output/read04.rc
/bin/busybox timeout 60 /ltp/readlink01 > /output/readlink01.out 2>&1; echo $? > /output/readlink01.rc
/bin/busybox timeout 60 /ltp/readlink03 > /output/readlink03.out 2>&1; echo $? > /output/readlink03.rc
/bin/busybox timeout 60 /ltp/readv01 > /output/readv01.out 2>&1; echo $? > /output/readv01.rc
/bin/busybox timeout 60 /ltp/readv02 > /output/readv02.out 2>&1; echo $? > /output/readv02.rc
/bin/busybox timeout 60 /ltp/rename01 > /output/rename01.out 2>&1; echo $? > /output/rename01.rc
/bin/busybox timeout 60 /ltp/rename03 > /output/rename03.out 2>&1; echo $? > /output/rename03.rc
/bin/busybox timeout 60 /ltp/rename04 > /output/rename04.out 2>&1; echo $? > /output/rename04.rc
/bin/busybox timeout 60 /ltp/rename05 > /output/rename05.out 2>&1; echo $? > /output/rename05.rc
/bin/busybox timeout 60 /ltp/rename06 > /output/rename06.out 2>&1; echo $? > /output/rename06.rc
/bin/busybox timeout 60 /ltp/rename07 > /output/rename07.out 2>&1; echo $? > /output/rename07.rc
/bin/busybox timeout 60 /ltp/rename08 > /output/rename08.out 2>&1; echo $? > /output/rename08.rc
/bin/busybox timeout 60 /ltp/rename09 > /output/rename09.out 2>&1; echo $? > /output/rename09.rc
/bin/busybox timeout 60 /ltp/rename10 > /output/rename10.out 2>&1; echo $? > /output/rename10.rc
/bin/busybox timeout 60 /ltp/rename11 > /output/rename11.out 2>&1; echo $? > /output/rename11.rc
/bin/busybox timeout 60 /ltp/rename12 > /output/rename12.out 2>&1; echo $? > /output/rename12.rc
/bin/busybox timeout 60 /ltp/rename13 > /output/rename13.out 2>&1; echo $? > /output/rename13.rc
/bin/busybox timeout 60 /ltp/rename14 > /output/rename14.out 2>&1; echo $? > /output/rename14.rc
/bin/busybox timeout 60 /ltp/rename15 > /output/rename15.out 2>&1; echo $? > /output/rename15.rc
/bin/busybox timeout 60 /ltp/rmdir01 > /output/rmdir01.out 2>&1; echo $? > /output/rmdir01.rc
/bin/busybox timeout 60 /ltp/rmdir02 > /output/rmdir02.out 2>&1; echo $? > /output/rmdir02.rc
/bin/busybox timeout 60 /ltp/rmdir03 > /output/rmdir03.out 2>&1; echo $? > /output/rmdir03.rc
/bin/busybox timeout 60 /ltp/sendfile02 > /output/sendfile02.out 2>&1; echo $? > /output/sendfile02.rc
/bin/busybox timeout 60 /ltp/sendfile03 > /output/sendfile03.out 2>&1; echo $? > /output/sendfile03.rc
/bin/busybox timeout 60 /ltp/sendfile04 > /output/sendfile04.out 2>&1; echo $? > /output/sendfile04.rc
/bin/busybox timeout 60 /ltp/sendfile05 > /output/sendfile05.out 2>&1; echo $? > /output/sendfile05.rc
/bin/busybox timeout 60 /ltp/sendfile06 > /output/sendfile06.out 2>&1; echo $? > /output/sendfile06.rc
/bin/busybox timeout 60 /ltp/sendfile07 > /output/sendfile07.out 2>&1; echo $? > /output/sendfile07.rc
/bin/busybox timeout 60 /ltp/sendfile08 > /output/sendfile08.out 2>&1; echo $? > /output/sendfile08.rc
/bin/busybox timeout 60 /ltp/sendfile09 > /output/sendfile09.out 2>&1; echo $? > /output/sendfile09.rc
/bin/busybox timeout 60 /ltp/sigaction01 > /output/sigaction01.out 2>&1; echo $? > /output/sigaction01.rc
/bin/busybox timeout 60 /ltp/sigaction02 > /output/sigaction02.out 2>&1; echo $? > /output/sigaction02.rc
/bin/busybox timeout 60 /ltp/stat01 > /output/stat01.out 2>&1; echo $? > /output/stat01.rc
/bin/busybox timeout 60 /ltp/stat02 > /output/stat02.out 2>&1; echo $? > /output/stat02.rc
/bin/busybox timeout 60 /ltp/stat03 > /output/stat03.out 2>&1; echo $? > /output/stat03.rc
/bin/busybox timeout 60 /ltp/stat04 > /output/stat04.out 2>&1; echo $? > /output/stat04.rc
/bin/busybox timeout 60 /ltp/statfs01 > /output/statfs01.out 2>&1; echo $? > /output/statfs01.rc
/bin/busybox timeout 60 /ltp/statfs02 > /output/statfs02.out 2>&1; echo $? > /output/statfs02.rc
/bin/busybox timeout 60 /ltp/statfs03 > /output/statfs03.out 2>&1; echo $? > /output/statfs03.rc
/bin/busybox timeout 60 /ltp/symlink02 > /output/symlink02.out 2>&1; echo $? > /output/symlink02.rc
/bin/busybox timeout 60 /ltp/symlink03 > /output/symlink03.out 2>&1; echo $? > /output/symlink03.rc
/bin/busybox timeout 60 /ltp/symlink04 > /output/symlink04.out 2>&1; echo $? > /output/symlink04.rc
/bin/busybox timeout 60 /ltp/truncate02 > /output/truncate02.out 2>&1; echo $? > /output/truncate02.rc
/bin/busybox timeout 60 /ltp/truncate03 > /output/truncate03.out 2>&1; echo $? > /output/truncate03.rc
/bin/busybox timeout 60 /ltp/umask01 > /output/umask01.out 2>&1; echo $? > /output/umask01.rc
/bin/busybox timeout 60 /ltp/uname01 > /output/uname01.out 2>&1; echo $? > /output/uname01.rc
/bin/busybox timeout 60 /ltp/uname02 > /output/uname02.out 2>&1; echo $? > /output/uname02.rc
/bin/busybox timeout 60 /ltp/unlink05 > /output/unlink05.out 2>&1; echo $? > /output/unlink05.rc
/bin/busybox timeout 60 /ltp/unlink07 > /output/unlink07.out 2>&1; echo $? > /output/unlink07.rc
/bin/busybox timeout 60 /ltp/unlink08 > /output/unlink08.out 2>&1; echo $? > /output/unlink08.rc
/bin/busybox timeout 60 /ltp/unlink09 > /output/unlink09.out 2>&1; echo $? > /output/unlink09.rc
/bin/busybox timeout 60 /ltp/unlink10 > /output/unlink10.out 2>&1; echo $? > /output/unlink10.rc
/bin/busybox timeout 60 /ltp/utime01 > /output/utime01.out 2>&1; echo $? > /output/utime01.rc
/bin/busybox timeout 60 /ltp/utime02 > /output/utime02.out 2>&1; echo $? > /output/utime02.rc
/bin/busybox timeout 60 /ltp/utime03 > /output/utime03.out 2>&1; echo $? > /output/utime03.rc
/bin/busybox timeout 60 /ltp/utime04 > /output/utime04.out 2>&1; echo $? > /output/utime04.rc
/bin/busybox timeout 60 /ltp/utime05 > /output/utime05.out 2>&1; echo $? > /output/utime05.rc
/bin/busybox timeout 60 /ltp/utime06 > /output/utime06.out 2>&1; echo $? > /output/utime06.rc
/bin/busybox timeout 60 /ltp/utime07 > /output/utime07.out 2>&1; echo $? > /output/utime07.rc
/bin/busybox timeout 60 /ltp/utimes01 > /output/utimes01.out 2>&1; echo $? > /output/utimes01.rc
/bin/busybox timeout 60 /ltp/write01 > /output/write01.out 2>&1; echo $? > /output/write01.rc
/bin/busybox timeout 60 /ltp/write02 > /output/write02.out 2>&1; echo $? > /output/write02.rc
/bin/busybox timeout 60 /ltp/write03 > /output/write03.out 2>&1; echo $? > /output/write03.rc
/bin/busybox timeout 60 /ltp/write04 > /output/write04.out 2>&1; echo $? > /output/write04.rc
/bin/busybox timeout 60 /ltp/write05 > /output/write05.out 2>&1; echo $? > /output/write05.rc
/bin/busybox timeout 60 /ltp/write06 > /output/write06.out 2>&1; echo $? > /output/write06.rc
/bin/busybox timeout 60 /ltp/writev01 > /output/writev01.out 2>&1; echo $? > /output/writev01.rc
/bin/busybox timeout 60 /ltp/writev02 > /output/writev02.out 2>&1; echo $? > /output/writev02.rc
/bin/busybox timeout 60 /ltp/writev03 > /output/writev03.out 2>&1; echo $? > /output/writev03.rc
/bin/busybox timeout 60 /ltp/writev05 > /output/writev05.out 2>&1; echo $? > /output/writev05.rc
/bin/busybox timeout 60 /ltp/writev06 > /output/writev06.out 2>&1; echo $? > /output/writev06.rc
/bin/busybox timeout 60 /ltp/writev07 > /output/writev07.out 2>&1; echo $? > /output/writev07.rc
echo CASE_CORRECTNESS_END > /dev/console
/bin/busybox dmesg > /output/dmesg

set +e
/bin/busybox touch /output/program-counts-stop
wait "$stats_pid"
echo $? > /output/program-counts.rc
/bin/busybox cat /proc/meminfo > /output/meminfo-after-apps
/bin/busybox cat /proc/stat > /output/contention-end.stat
echo CASE_APPLICATIONS_END > /dev/console
