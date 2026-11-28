/* Keep resolved decisions and their generation leases until guest shutdown.
 * The retained2272 trace places the earlier malformed new_slab PCP unlink
 * between two page returns through operations_for_object's decision put.
 * Retaining only ptview mappings did not remove that release path. This
 * lifetime intervention covers every caller of the shared put operation;
 * its publication result must establish whether it removes the blocker.
 */
void ebpfos_rule_decision_put(struct ebpfos_rule_decision *decision)
{
 (void)decision;
}
