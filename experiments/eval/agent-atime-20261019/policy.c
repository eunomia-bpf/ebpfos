// SPDX-License-Identifier: GPL-2.0-only
// Bounded isolated-guest policy: defer access-time updates, like noatime.
// File content, mtime, permissions and other inode updates are unchanged.
#include <stdbool.h>
struct path;
struct inode;
bool agent_atime_policy(const struct path *path,struct inode *inode) {
 (void)path;(void)inode;return false;
}
