// SPDX-License-Identifier: GPL-2.0-only OR MIT
/* Real inode creation/publication; methods expose distinct scalar errors. */
#include <linux/module.h>
#include <linux/fs.h>
#include <linux/fs_context.h>
#include <linux/pagemap.h>

#define BODY __attribute__((__noinline__,optnone)) __visible
BODY int rt_component_getattr(struct mnt_idmap *idmap, const struct path *path,
                             struct kstat *stat, u32 mask, unsigned int flags)
{ return -ENOMSG; }
BODY int rt_component_setattr(struct mnt_idmap *idmap, struct dentry *dentry,
                             struct iattr *attributes)
{ return -EINVAL; }
static const struct inode_operations rt_component_inode_ops = {
 .getattr = rt_component_getattr, .setattr = rt_component_setattr,
};
static const struct file_operations leaf_ops = {.owner = THIS_MODULE};
static int create(struct mnt_idmap *idmap, struct inode *directory,
                  struct dentry *dentry, umode_t mode, bool exclusive)
{
 struct inode *inode = new_inode(directory->i_sb);
 if (!inode) return -ENOMEM;
 inode->i_ino = get_next_ino();
 inode_init_owner(idmap, inode, directory, S_IFREG|mode);
 simple_inode_init_ts(inode);
 inode->i_op = &rt_component_inode_ops;
 inode->i_fop = &leaf_ops;
 d_make_persistent(dentry, inode);
 return 0;
}
static const struct inode_operations directory_ops = {
 .lookup = simple_lookup, .create = create,
};
static int fill(struct super_block *super, struct fs_context *context)
{
 static const struct tree_descr empty[] = {{.name = ""}};
 int error = simple_fill_super(super, 0x7274696e, empty);
 if (!error) d_inode(super->s_root)->i_op = &directory_ops;
 return error;
}
static int tree(struct fs_context *context) { return get_tree_nodev(context, fill); }
static const struct fs_context_operations context_ops = {.get_tree = tree};
static int context(struct fs_context *context) { context->ops = &context_ops; return 0; }
static struct file_system_type filesystem = {
 .owner = THIS_MODULE, .name = "rt-component-inode",
 .init_fs_context = context, .kill_sb = kill_anon_super,
};
static int __init start(void) { return register_filesystem(&filesystem); }
static void __exit finish(void) { unregister_filesystem(&filesystem); }
module_init(start);module_exit(finish);
MODULE_LICENSE("GPL");
