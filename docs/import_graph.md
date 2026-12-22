# Shared runtime evidence

```mermaid
graph LR
  agent_data --> runtime
  agent_files --> runtime
  agent_logs --> runtime
  agent_ops --> runtime
  bench --> agent_data
  bench --> agent_files
  bench --> agent_logs
  bench --> agent_ops
  bench --> runtime
```

runtime.py SHA-256: `0f07c6be835e161e2ebec2e24753aa4095f22f317e46d49af4f8602446449bd0`

- agent_data.py imports: runtime
- agent_files.py imports: runtime
- agent_logs.py imports: runtime
- agent_ops.py imports: runtime
