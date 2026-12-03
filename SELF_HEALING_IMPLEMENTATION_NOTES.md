# Self-healing implementation update

## Added in this patch
- `mq_admin_tools.create_local_queue()` executes `runmqsc` to create a local queue.
- Queue creation requires `selfHealing.enabled=true` AND an exact queue name in `selfHealing.allowedQueues`.
- Queue depth is bounded (1..100000), and queue/qmgr names are validated.
- `create_missing_queue_tool()` is added as a callable ADK tool function.
- Configuration defaults to disabled.

## Still not complete
- The ADK tool must be registered in `TOOLS` to be available to the model (verify the list in `agent.py`).
- `runmqsc` is local-server administration and does not support remote Queue Managers from this adapter.
- Live replay remains disabled. The current replay code is non-transactional (PUT and DLQ GET are separate), so it is not safe to enable.
- No automatic queue creation/replay is called from the orchestrator yet; this is an isolated guarded tool.

This is an incremental patch, not production self-healing. Do not enable queue creation until queue policy/configuration is approved and tested in a disposable QM.
