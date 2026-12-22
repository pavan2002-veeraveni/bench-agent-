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

runtime.py SHA-256: `5ea5f57b9c874a2ba200aaaaa7a3f92325d9d6d5de147b85fbcfdbb29e84cc8a`

- agent_data.py imports: runtime
- agent_files.py imports: runtime
- agent_logs.py imports: runtime
- agent_ops.py imports: runtime
