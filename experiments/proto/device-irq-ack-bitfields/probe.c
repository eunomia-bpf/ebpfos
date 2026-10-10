// SPDX-License-Identifier: GPL-2.0
/* Native diagnostic: interrupt acknowledgment is a command, not stored bits. */
#include <linux/module.h>
#include <linux/pci.h>
#include <linux/ktime.h>

#define IRQ_STATUS 0x24
#define IRQ_RAISE 0x60
#define IRQ_ACK 0x64
#define TARGET 0x100
#define OTHER 0x1
#define BOTH (TARGET | OTHER)
#define TRIALS 32
static struct pci_dev *pdev;
static void __iomem *mmio;

static int __init start(void)
{
 unsigned int mode, trial, completed = 0, failures = 0;
 unsigned int correct = 0, target_failures = 0, unrelated_losses = 0;
 const u32 expected[] = { OTHER, TARGET, 0, BOTH, TARGET };
 bool enabled = false, region = false;
 u16 pci_command;
 int error = 0;
 pdev = pci_get_device(0x1234, 0x11e8, NULL);
 if (!pdev) { error = -ENODEV; goto done; }
 error = pci_enable_device_mem(pdev);
 if (error) goto done;
 enabled = true; pci_intx(pdev, 0);
 error = pci_request_region(pdev, 0, "px3-device-irq-ack");
 if (error) goto done;
 region = true;
 mmio = pci_iomap(pdev, 0, 0);
 if (!mmio) { error = -ENOMEM; goto done; }
 if (readl(mmio) != 0x010000ed) { error = -EINVAL; goto done; }
 error = pci_read_config_word(pdev, PCI_COMMAND, &pci_command);
 if (error) goto done;
 if (!(pci_command & PCI_COMMAND_INTX_DISABLE)) { error = -EINVAL; goto done; }
 writel(BOTH, mmio + IRQ_ACK);
 pr_info("PX3_IRQACK_DEVICE vendor=%u device=%u identity=%u bar=%llu bar_bytes=%llu online_cpus=%u pci_command=%u\n",
         pdev->vendor, pdev->device, readl(mmio),
         (u64)pci_resource_start(pdev, 0), (u64)pci_resource_len(pdev, 0),
         num_online_cpus(), pci_command);
 for (mode = 0; mode < ARRAY_SIZE(expected); ++mode)
  for (trial = 0; trial < TRIALS; ++trial) {
   u32 initial, pending, operand = 0, value, after, cleaned, ack_before, ack_after;
   unsigned int pc_original, irq_original, pc_during, irq_during, cpu, context_errors = 0;
   unsigned int target_remains, other_remaining, unrelated_cleared;
   unsigned long flags;
   u64 begin, scope_ns;
   initial = readl(mmio + IRQ_STATUS);
   /* Set two real device status bits without starting factorial work or DMA. */
   writel(BOTH, mmio + IRQ_RAISE);
   pending = readl(mmio + IRQ_STATUS); ack_before = readl(mmio + IRQ_ACK);
   pc_original = preempt_count(); irq_original = irqs_disabled();
   preempt_disable(); local_irq_save(flags);
   pc_during = preempt_count(); irq_during = irqs_disabled(); cpu = raw_smp_processor_id();
   begin = ktime_get_ns();
   switch (mode) {
   case 0: value = TARGET; break; /* Source-defined selective acknowledgment. */
   case 1: operand = readl(mmio + IRQ_STATUS); value = operand & ~TARGET; break;
   case 2: operand = readl(mmio + IRQ_STATUS); value = operand | TARGET; break;
   case 3: value = 0; break; /* Zero stores do not clear pending status. */
   default: operand = readl(mmio + IRQ_ACK); value = operand & ~TARGET; break;
   }
   writel(value, mmio + IRQ_ACK); after = readl(mmio + IRQ_STATUS);
   scope_ns = ktime_get_ns() - begin;
   context_errors += pc_during != preempt_count() || !irqs_disabled() ||
                     cpu != raw_smp_processor_id();
   local_irq_restore(flags); preempt_enable();
   context_errors += pc_original != preempt_count() || irq_original != irqs_disabled();
   ack_after = readl(mmio + IRQ_ACK);
   target_remains = !!(after & TARGET); other_remaining = !!(after & OTHER);
   unrelated_cleared = !other_remaining;
   correct += after == OTHER; target_failures += target_remains;
   unrelated_losses += unrelated_cleared;
   /* Restore the empty device status before the next case or module removal. */
   writel(BOTH, mmio + IRQ_ACK); cleaned = readl(mmio + IRQ_STATUS);
   failures += !!(initial || pending != BOTH || ack_before != ~0U || ack_after != ~0U ||
                 after != expected[mode] || cleaned || context_errors);
   ++completed;
   pr_info("PX3_IRQACK_CASE mode=%u trial=%u status_initial=%u status_pending=%u ack_read_before=%u operand=%u write_value=%u status_after=%u ack_read_after=%u status_cleaned=%u expected_after=%u target_remains=%u other_remaining=%u unrelated_cleared=%u context_errors=%u pc_during=%u irq_during=%u cpu=%u scope_ns=%llu\n",
           mode, trial, initial, pending, ack_before, operand, value, after, ack_after,
           cleaned, expected[mode], target_remains, other_remaining, unrelated_cleared,
           context_errors, pc_during, irq_during, cpu, scope_ns);
  }
done:
 if (mmio) { writel(BOTH, mmio + IRQ_ACK); pci_iounmap(pdev, mmio); }
 if (region) pci_release_region(pdev, 0);
 if (enabled) pci_disable_device(pdev);
 if (pdev) pci_dev_put(pdev);
 pr_info("PX3_IRQACK_RESULT trials=%u correct_acks=%u failed_target_acks=%u unrelated_losses=%u failures=%u error=%d\n",
         completed, correct, target_failures, unrelated_losses, failures, error);
 return error ? error : failures ? -EINVAL : 0;
}
static void __exit finish(void) { }
module_init(start);
module_exit(finish);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Prototype: device interrupt acknowledgment versus bit-field updates");
