# Closed-input retention 2414

Question: retain unused bytes while making room for the remaining real-application windows. Kernel/images/apps and current runtime objects are unchanged. Existing parallel codec,24 workers;direct tool,make not invoked. CC/LD/AR {"CC": 0, "LD": 0, "AR": 0}.

Result: {"files": 740, "before_bytes": 1875148332, "after_bytes": 774623283, "volume_before": {"total_bytes": 539980652544, "available_bytes": 54489210880}, "volume_after": {"total_bytes": 539980652544, "available_bytes": 55589519360}}.

Every decoded byte remains in the retained files;codec indexes preserve source paths. Volume changes include concurrent guest output. This selects only the named closed inputs;no guest or compiler runs in the retention job.

Configuration and data: [`configuration.json.gz`](configuration.json.gz) preserves the submitted command and resources from [`request.json.gz](request.json.gz). The original completion record is [`receipt.json.gz](receipt.json.gz); the original numeric results are [`result.json.gz`](result.json.gz). These records belong to this directory; no current queue job was substituted and no command was rerun.
