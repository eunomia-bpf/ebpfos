// SPDX-License-Identifier: GPL-2.0-only OR MIT
/* Exercise real bad_file_ops and regular/delegating filesystem open paths. */
#include <linux/module.h>
#include <linux/fs.h>
#include <linux/fs_context.h>
#include <linux/pagemap.h>
#define BODY __attribute__((__noinline__,optnone)) __visible
BODY int rt_open_leaf(struct inode *inode, struct file *file) { return -ENOMSG; }
const struct file_operations rt_open_leaf_ops = {.owner=THIS_MODULE,.open=rt_open_leaf};
BODY int rt_open_proxy(struct inode *inode, struct file *file)
{
 replace_fops(file,fops_get(&rt_open_leaf_ops));
 return file->f_op->open(inode,file);
}
const struct file_operations rt_open_proxy_ops = {.owner=THIS_MODULE,.open=rt_open_proxy};
static const struct inode_operations empty_inode_ops = {};
static int create(struct mnt_idmap *idmap, struct inode *dir, struct dentry *dentry,
                  umode_t mode, bool exclusive)
{
 struct inode *inode = new_inode(dir->i_sb);
 if (!inode) return -ENOMEM;
 inode->i_ino = get_next_ino();
 inode_init_owner(idmap,inode,dir,S_IFREG|mode);
 simple_inode_init_ts(inode);
 if (dentry->d_name.name[0]=='b') {
  make_bad_inode(inode);
  /* Keep Linux's real file table, allowing traversal to reach its open. */
  inode->i_mode=S_IFREG|0444;
 } else inode->i_fop = dentry->d_name.name[0]=='p' ? &rt_open_proxy_ops : &rt_open_leaf_ops;
 inode->i_op = &empty_inode_ops;
 d_make_persistent(dentry,inode);return 0;
}
static const struct inode_operations directory_ops = {.lookup=simple_lookup,.create=create};
static int fill(struct super_block *super, struct fs_context *context)
{
 static const struct tree_descr empty[] = {{.name=""}};
 int error=simple_fill_super(super,0x72746f70,empty);
 if (!error) d_inode(super->s_root)->i_op=&directory_ops;
 return error;
}
static int tree(struct fs_context *context) { return get_tree_nodev(context,fill); }
static const struct fs_context_operations context_ops = {.get_tree=tree};
static int context(struct fs_context *context) { context->ops=&context_ops;return 0; }
static struct file_system_type filesystem = {
 .owner=THIS_MODULE,.name="rt-component-open",.init_fs_context=context,.kill_sb=kill_anon_super,
};
static int __init start(void) {return register_filesystem(&filesystem);}
static void __exit finish(void) {unregister_filesystem(&filesystem);}
module_init(start);module_exit(finish);MODULE_LICENSE("GPL");
