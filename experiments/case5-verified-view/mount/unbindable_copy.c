/* 1ab8904ae61b ("namespace: carry T_UNBINDABLE through clone_mnt") reproducer.
 *
 * The patch's own three lines, in C:
 *   mount --make-unbindable /mnt
 *   unshare -m --propagation unchanged
 *   mount --bind /mnt /tmp/x
 *
 * In the frozen tree MS_UNBINDABLE sets T_UNBINDABLE in mount->mnt_t_flags
 * (namespace.c:5282; pnode.h:17) and clone_mnt() copies only mnt->mnt_flags
 * (namespace.c:1250). The namespace switch clones the tree with
 * CL_COPY_UNBINDABLE|CL_EXPIRE (:4257), which skips copy_tree()'s unbindable
 * check (:2163), so the clone's mnt_t_flags -- zero -- is the only carrier and
 * the clone is bindable. With the fix, __do_loopback() sees the bit and
 * returns EINVAL (:2978).
 *
 * Exit 0 = the bind succeeded, the clone lost T_UNBINDABLE (frozen text).
 * Exit 1 = EINVAL, the clone kept it (fixed text). Exit 3 = setup failure.
 */
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <sched.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mount.h>
#include <sys/stat.h>
#include <unistd.h>

static void write_file(const char *path, const char *text)
{
	int fd = open(path, O_WRONLY);

	if (fd < 0)
		return;
	if (write(fd, text, strlen(text)) < 0)
		perror("write");
	close(fd);
}

int main(void)
{
	const char *base = "/mnt", *target = "/tmp/unbindable-copy";
	int rc;

	/* A user namespace gives CAP_SYS_ADMIN; the uid map must exist before
	 * anything is created here, or the files carry an unmapped uid. */
	if (unshare(CLONE_NEWUSER)) {
		perror("unshare user");
		return 3;
	}
	write_file("/proc/self/setgroups", "deny");
	write_file("/proc/self/uid_map", "0 0 1\n");
	write_file("/proc/self/gid_map", "0 0 1\n");
	if (unshare(CLONE_NEWNS)) {
		perror("unshare sandbox");
		return 3;
	}
	/* Nothing below may propagate to the caller's namespace. */
	if (mount(NULL, "/", NULL, MS_REC | MS_PRIVATE, NULL)) {
		perror("make-rprivate");
		return 3;
	}
	if (mkdir(base, 0755) && errno != EEXIST) {
		perror("mkdir /mnt");
		return 3;
	}
	if (mkdir(target, 0755) && errno != EEXIST) {
		perror("mkdir target");
		return 3;
	}
	if (mount("tmpfs", base, "tmpfs", 0, NULL)) {
		perror("mount tmpfs");
		return 3;
	}
	/* line 1: mount --make-unbindable /mnt */
	if (mount(NULL, base, NULL, MS_UNBINDABLE, NULL)) {
		perror("make-unbindable");
		return 3;
	}
	/* line 2: unshare -m --propagation unchanged; the clone under test. */
	if (unshare(CLONE_NEWNS)) {
		perror("unshare clone");
		return 3;
	}
	/* line 3: mount --bind /mnt /tmp/x */
	errno = 0;
	rc = mount(base, target, NULL, MS_BIND, NULL);
	printf("RESULT unbindable_copy %s rc=%d errno=%d\n",
	       rc == 0 ? "bindable" : "refused", rc, errno);
	if (rc == 0)
		return 0;
	return errno == EINVAL ? 1 : 3;
}