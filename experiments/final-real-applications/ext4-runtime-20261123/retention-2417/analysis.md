# Closed-input retention 2417

Question: retain unused bytes while making room for the remaining real-application windows. Kernel/images/apps and current runtime objects are unchanged. Existing parallel codec,24 workers;direct tool,make not invoked. CC/LD/AR {"CC": 0, "LD": 0, "AR": 0}.

Result: {"files": 0, "before_bytes": 0, "after_bytes": 0, "volume_before": {"total_bytes": 539980652544, "available_bytes": 56373661696}, "volume_after": {"total_bytes": 539980652544, "available_bytes": 56373661696}}.

Every decoded byte remains in the retained files;codec indexes preserve source paths. Volume changes include concurrent guest output. This job selected zero files because the successful guest had already retired its regenerable launch payload;captured raw output remains.
