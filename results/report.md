# Benchmark report
Model: nvidia/nemotron-3.5-super-vl:free

## baseline
| Agent | Runs | Success | Mean steps | Mean secs | Mean tokens | Cost per task (USD) |
|---|---|---|---|---|---|---|
| files | 10 | 0/10 | 3.2 | 7.21 | 3182 | 0.000412 |
| ops | 10 | 0/10 | 1.0 | 1.64 | 0 | 0.000000 |
| data | 10 | 0/10 | 1.0 | 1.61 | 0 | 0.000000 |

### All runs
| Agent | Run | Success | Steps | Secs | Tokens | Failure | Reason |
|---|---|---|---|---|---|---|---|
| files | 1 | 0 | 23 | 55.88 | 31822 | api_error | RateLimitError: Error code: 429 - {'error': {'message': 'Rate limit exceeded: free-models-per-day. Add 10 credits to unlock 1000 free model requests per day: https://openrouter.ai/settings/credits?utm |
| files | 2 | 0 | 1 | 1.92 | 0 | api_error | RateLimitError: Error code: 429 - {'error': {'message': 'Rate limit exceeded: free-models-per-day. Add 10 credits to unlock 1000 free model requests per day: https://openrouter.ai/settings/credits?utm |
| files | 3 | 0 | 1 | 2.06 | 0 | api_error | RateLimitError: Error code: 429 - {'error': {'message': 'Rate limit exceeded: free-models-per-day. Add 10 credits to unlock 1000 free model requests per day: https://openrouter.ai/settings/credits?utm |
| files | 4 | 0 | 1 | 2.01 | 0 | api_error | RateLimitError: Error code: 429 - {'error': {'message': 'Rate limit exceeded: free-models-per-day. Add 10 credits to unlock 1000 free model requests per day: https://openrouter.ai/settings/credits?utm |
| files | 5 | 0 | 1 | 1.83 | 0 | api_error | RateLimitError: Error code: 429 - {'error': {'message': 'Rate limit exceeded: free-models-per-day. Add 10 credits to unlock 1000 free model requests per day: https://openrouter.ai/settings/credits?utm |
| files | 6 | 0 | 1 | 1.61 | 0 | api_error | RateLimitError: Error code: 429 - {'error': {'message': 'Rate limit exceeded: free-models-per-day. Add 10 credits to unlock 1000 free model requests per day: https://openrouter.ai/settings/credits?utm |
| files | 7 | 0 | 1 | 1.8 | 0 | api_error | RateLimitError: Error code: 429 - {'error': {'message': 'Rate limit exceeded: free-models-per-day. Add 10 credits to unlock 1000 free model requests per day: https://openrouter.ai/settings/credits?utm |
| files | 8 | 0 | 1 | 1.52 | 0 | api_error | RateLimitError: Error code: 429 - {'error': {'message': 'Rate limit exceeded: free-models-per-day. Add 10 credits to unlock 1000 free model requests per day: https://openrouter.ai/settings/credits?utm |
| files | 9 | 0 | 1 | 1.51 | 0 | api_error | RateLimitError: Error code: 429 - {'error': {'message': 'Rate limit exceeded: free-models-per-day. Add 10 credits to unlock 1000 free model requests per day: https://openrouter.ai/settings/credits?utm |
| files | 10 | 0 | 1 | 1.99 | 0 | api_error | RateLimitError: Error code: 429 - {'error': {'message': 'Rate limit exceeded: free-models-per-day. Add 10 credits to unlock 1000 free model requests per day: https://openrouter.ai/settings/credits?utm |
| ops | 1 | 0 | 1 | 1.61 | 0 | api_error | RateLimitError: Error code: 429 - {'error': {'message': 'Rate limit exceeded: free-models-per-day. Add 10 credits to unlock 1000 free model requests per day: https://openrouter.ai/settings/credits?utm |
| ops | 2 | 0 | 1 | 1.73 | 0 | api_error | RateLimitError: Error code: 429 - {'error': {'message': 'Rate limit exceeded: free-models-per-day. Add 10 credits to unlock 1000 free model requests per day: https://openrouter.ai/settings/credits?utm |
| ops | 3 | 0 | 1 | 1.55 | 0 | api_error | RateLimitError: Error code: 429 - {'error': {'message': 'Rate limit exceeded: free-models-per-day. Add 10 credits to unlock 1000 free model requests per day: https://openrouter.ai/settings/credits?utm |
| ops | 4 | 0 | 1 | 1.71 | 0 | api_error | RateLimitError: Error code: 429 - {'error': {'message': 'Rate limit exceeded: free-models-per-day. Add 10 credits to unlock 1000 free model requests per day: https://openrouter.ai/settings/credits?utm |
| ops | 5 | 0 | 1 | 1.49 | 0 | api_error | RateLimitError: Error code: 429 - {'error': {'message': 'Rate limit exceeded: free-models-per-day. Add 10 credits to unlock 1000 free model requests per day: https://openrouter.ai/settings/credits?utm |
| ops | 6 | 0 | 1 | 1.89 | 0 | api_error | RateLimitError: Error code: 429 - {'error': {'message': 'Rate limit exceeded: free-models-per-day. Add 10 credits to unlock 1000 free model requests per day: https://openrouter.ai/settings/credits?utm |
| ops | 7 | 0 | 1 | 1.7 | 0 | api_error | RateLimitError: Error code: 429 - {'error': {'message': 'Rate limit exceeded: free-models-per-day. Add 10 credits to unlock 1000 free model requests per day: https://openrouter.ai/settings/credits?utm |
| ops | 8 | 0 | 1 | 1.47 | 0 | api_error | RateLimitError: Error code: 429 - {'error': {'message': 'Rate limit exceeded: free-models-per-day. Add 10 credits to unlock 1000 free model requests per day: https://openrouter.ai/settings/credits?utm |
| ops | 9 | 0 | 1 | 1.63 | 0 | api_error | RateLimitError: Error code: 429 - {'error': {'message': 'Rate limit exceeded: free-models-per-day. Add 10 credits to unlock 1000 free model requests per day: https://openrouter.ai/settings/credits?utm |
| ops | 10 | 0 | 1 | 1.65 | 0 | api_error | RateLimitError: Error code: 429 - {'error': {'message': 'Rate limit exceeded: free-models-per-day. Add 10 credits to unlock 1000 free model requests per day: https://openrouter.ai/settings/credits?utm |
| data | 1 | 0 | 1 | 1.51 | 0 | api_error | RateLimitError: Error code: 429 - {'error': {'message': 'Rate limit exceeded: free-models-per-day. Add 10 credits to unlock 1000 free model requests per day: https://openrouter.ai/settings/credits?utm |
| data | 2 | 0 | 1 | 1.49 | 0 | api_error | RateLimitError: Error code: 429 - {'error': {'message': 'Rate limit exceeded: free-models-per-day. Add 10 credits to unlock 1000 free model requests per day: https://openrouter.ai/settings/credits?utm |
| data | 3 | 0 | 1 | 1.53 | 0 | api_error | RateLimitError: Error code: 429 - {'error': {'message': 'Rate limit exceeded: free-models-per-day. Add 10 credits to unlock 1000 free model requests per day: https://openrouter.ai/settings/credits?utm |
| data | 4 | 0 | 1 | 1.66 | 0 | api_error | RateLimitError: Error code: 429 - {'error': {'message': 'Rate limit exceeded: free-models-per-day. Add 10 credits to unlock 1000 free model requests per day: https://openrouter.ai/settings/credits?utm |
| data | 5 | 0 | 1 | 1.68 | 0 | api_error | RateLimitError: Error code: 429 - {'error': {'message': 'Rate limit exceeded: free-models-per-day. Add 10 credits to unlock 1000 free model requests per day: https://openrouter.ai/settings/credits?utm |
| data | 6 | 0 | 1 | 1.65 | 0 | api_error | RateLimitError: Error code: 429 - {'error': {'message': 'Rate limit exceeded: free-models-per-day. Add 10 credits to unlock 1000 free model requests per day: https://openrouter.ai/settings/credits?utm |
| data | 7 | 0 | 1 | 1.54 | 0 | api_error | RateLimitError: Error code: 429 - {'error': {'message': 'Rate limit exceeded: free-models-per-day. Add 10 credits to unlock 1000 free model requests per day: https://openrouter.ai/settings/credits?utm |
| data | 8 | 0 | 1 | 1.74 | 0 | api_error | RateLimitError: Error code: 429 - {'error': {'message': 'Rate limit exceeded: free-models-per-day. Add 10 credits to unlock 1000 free model requests per day: https://openrouter.ai/settings/credits?utm |
| data | 9 | 0 | 1 | 1.65 | 0 | api_error | RateLimitError: Error code: 429 - {'error': {'message': 'Rate limit exceeded: free-models-per-day. Add 10 credits to unlock 1000 free model requests per day: https://openrouter.ai/settings/credits?utm |
| data | 10 | 0 | 1 | 1.69 | 0 | api_error | RateLimitError: Error code: 429 - {'error': {'message': 'Rate limit exceeded: free-models-per-day. Add 10 credits to unlock 1000 free model requests per day: https://openrouter.ai/settings/credits?utm |

## fixed
| Agent | Runs | Success | Mean steps | Mean secs | Mean tokens | Cost per task (USD) |
|---|---|---|---|---|---|---|
| files | 10 | 1/10 | 5.0 | 52.80 | 6704 | 0.000775 |
| ops | 10 | 0/10 | 1.0 | 0.12 | 0 | 0.000000 |
| data | 10 | 0/10 | 1.0 | 0.14 | 0 | 0.000000 |

### All runs
| Agent | Run | Success | Steps | Secs | Tokens | Failure | Reason |
|---|---|---|---|---|---|---|---|
| files | 1 | 1 | 23 | 316.8 | 41355 |  |  |
| files | 2 | 0 | 19 | 210.21 | 25682 | api_error | RateLimitError: Error code: 429 - {'error': {'message': 'Rate limit reached for model `qwen/qwen3.8-27b` in organization `org_01kcxk389be21vw1fp0ft1p2hr` service tier `on_demand` on requests per day ( |
| files | 3 | 0 | 1 | 0.09 | 0 | api_error | RateLimitError: Error code: 429 - {'error': {'message': 'Rate limit reached for model `qwen/qwen3.8-27b` in organization `org_01kcxk389be21vw1fp0ft1p2hr` service tier `on_demand` on requests per day ( |
| files | 4 | 0 | 1 | 0.14 | 0 | api_error | RateLimitError: Error code: 429 - {'error': {'message': 'Rate limit reached for model `qwen/qwen3.8-27b` in organization `org_01kcxk389be21vw1fp0ft1p2hr` service tier `on_demand` on requests per day ( |
| files | 5 | 0 | 1 | 0.11 | 0 | api_error | RateLimitError: Error code: 429 - {'error': {'message': 'Rate limit reached for model `qwen/qwen3.8-27b` in organization `org_01kcxk389be21vw1fp0ft1p2hr` service tier `on_demand` on requests per day ( |
| files | 6 | 0 | 1 | 0.1 | 0 | api_error | RateLimitError: Error code: 429 - {'error': {'message': 'Rate limit reached for model `qwen/qwen3.8-27b` in organization `org_01kcxk389be21vw1fp0ft1p2hr` service tier `on_demand` on requests per day ( |
| files | 7 | 0 | 1 | 0.11 | 0 | api_error | RateLimitError: Error code: 429 - {'error': {'message': 'Rate limit reached for model `qwen/qwen3.8-27b` in organization `org_01kcxk389be21vw1fp0ft1p2hr` service tier `on_demand` on requests per day ( |
| files | 8 | 0 | 1 | 0.13 | 0 | api_error | RateLimitError: Error code: 429 - {'error': {'message': 'Rate limit reached for model `qwen/qwen3.8-27b` in organization `org_01kcxk389be21vw1fp0ft1p2hr` service tier `on_demand` on requests per day ( |
| files | 9 | 0 | 1 | 0.18 | 0 | api_error | RateLimitError: Error code: 429 - {'error': {'message': 'Rate limit reached for model `qwen/qwen3.8-27b` in organization `org_01kcxk389be21vw1fp0ft1p2hr` service tier `on_demand` on requests per day ( |
| files | 10 | 0 | 1 | 0.14 | 0 | api_error | RateLimitError: Error code: 429 - {'error': {'message': 'Rate limit reached for model `qwen/qwen3.8-27b` in organization `org_01kcxk389be21vw1fp0ft1p2hr` service tier `on_demand` on requests per day ( |
| ops | 1 | 0 | 1 | 0.1 | 0 | api_error | RateLimitError: Error code: 429 - {'error': {'message': 'Rate limit reached for model `qwen/qwen3.8-27b` in organization `org_01kcxk389be21vw1fp0ft1p2hr` service tier `on_demand` on requests per day ( |
| ops | 2 | 0 | 1 | 0.09 | 0 | api_error | RateLimitError: Error code: 429 - {'error': {'message': 'Rate limit reached for model `qwen/qwen3.8-27b` in organization `org_01kcxk389be21vw1fp0ft1p2hr` service tier `on_demand` on requests per day ( |
| ops | 3 | 0 | 1 | 0.12 | 0 | api_error | RateLimitError: Error code: 429 - {'error': {'message': 'Rate limit reached for model `qwen/qwen3.8-27b` in organization `org_01kcxk389be21vw1fp0ft1p2hr` service tier `on_demand` on requests per day ( |
| ops | 4 | 0 | 1 | 0.13 | 0 | api_error | RateLimitError: Error code: 429 - {'error': {'message': 'Rate limit reached for model `qwen/qwen3.8-27b` in organization `org_01kcxk389be21vw1fp0ft1p2hr` service tier `on_demand` on requests per day ( |
| ops | 5 | 0 | 1 | 0.14 | 0 | api_error | RateLimitError: Error code: 429 - {'error': {'message': 'Rate limit reached for model `qwen/qwen3.8-27b` in organization `org_01kcxk389be21vw1fp0ft1p2hr` service tier `on_demand` on requests per day ( |
| ops | 6 | 0 | 1 | 0.09 | 0 | api_error | RateLimitError: Error code: 429 - {'error': {'message': 'Rate limit reached for model `qwen/qwen3.8-27b` in organization `org_01kcxk389be21vw1fp0ft1p2hr` service tier `on_demand` on requests per day ( |
| ops | 7 | 0 | 1 | 0.15 | 0 | api_error | RateLimitError: Error code: 429 - {'error': {'message': 'Rate limit reached for model `qwen/qwen3.8-27b` in organization `org_01kcxk389be21vw1fp0ft1p2hr` service tier `on_demand` on requests per day ( |
| ops | 8 | 0 | 1 | 0.12 | 0 | api_error | RateLimitError: Error code: 429 - {'error': {'message': 'Rate limit reached for model `qwen/qwen3.8-27b` in organization `org_01kcxk389be21vw1fp0ft1p2hr` service tier `on_demand` on requests per day ( |
| ops | 9 | 0 | 1 | 0.18 | 0 | api_error | RateLimitError: Error code: 429 - {'error': {'message': 'Rate limit reached for model `qwen/qwen3.8-27b` in organization `org_01kcxk389be21vw1fp0ft1p2hr` service tier `on_demand` on requests per day ( |
| ops | 10 | 0 | 1 | 0.1 | 0 | api_error | RateLimitError: Error code: 429 - {'error': {'message': 'Rate limit reached for model `qwen/qwen3.8-27b` in organization `org_01kcxk389be21vw1fp0ft1p2hr` service tier `on_demand` on requests per day ( |
| data | 1 | 0 | 1 | 0.16 | 0 | api_error | RateLimitError: Error code: 429 - {'error': {'message': 'Rate limit reached for model `qwen/qwen3.8-27b` in organization `org_01kcxk389be21vw1fp0ft1p2hr` service tier `on_demand` on requests per day ( |
| data | 2 | 0 | 1 | 0.14 | 0 | api_error | RateLimitError: Error code: 429 - {'error': {'message': 'Rate limit reached for model `qwen/qwen3.8-27b` in organization `org_01kcxk389be21vw1fp0ft1p2hr` service tier `on_demand` on requests per day ( |
| data | 3 | 0 | 1 | 0.14 | 0 | api_error | RateLimitError: Error code: 429 - {'error': {'message': 'Rate limit reached for model `qwen/qwen3.8-27b` in organization `org_01kcxk389be21vw1fp0ft1p2hr` service tier `on_demand` on requests per day ( |
| data | 4 | 0 | 1 | 0.1 | 0 | api_error | RateLimitError: Error code: 429 - {'error': {'message': 'Rate limit reached for model `qwen/qwen3.8-27b` in organization `org_01kcxk389be21vw1fp0ft1p2hr` service tier `on_demand` on requests per day ( |
| data | 5 | 0 | 1 | 0.12 | 0 | api_error | RateLimitError: Error code: 429 - {'error': {'message': 'Rate limit reached for model `qwen/qwen3.8-27b` in organization `org_01kcxk389be21vw1fp0ft1p2hr` service tier `on_demand` on requests per day ( |
| data | 6 | 0 | 1 | 0.13 | 0 | api_error | RateLimitError: Error code: 429 - {'error': {'message': 'Rate limit reached for model `qwen/qwen3.8-27b` in organization `org_01kcxk389be21vw1fp0ft1p2hr` service tier `on_demand` on requests per day ( |
| data | 7 | 0 | 1 | 0.14 | 0 | api_error | RateLimitError: Error code: 429 - {'error': {'message': 'Rate limit reached for model `qwen/qwen3.8-27b` in organization `org_01kcxk389be21vw1fp0ft1p2hr` service tier `on_demand` on requests per day ( |
| data | 8 | 0 | 1 | 0.15 | 0 | api_error | RateLimitError: Error code: 429 - {'error': {'message': 'Rate limit reached for model `qwen/qwen3.8-27b` in organization `org_01kcxk389be21vw1fp0ft1p2hr` service tier `on_demand` on requests per day ( |
| data | 9 | 0 | 1 | 0.14 | 0 | api_error | RateLimitError: Error code: 429 - {'error': {'message': 'Rate limit reached for model `qwen/qwen3.8-27b` in organization `org_01kcxk389be21vw1fp0ft1p2hr` service tier `on_demand` on requests per day ( |
| data | 10 | 0 | 1 | 0.13 | 0 | api_error | RateLimitError: Error code: 429 - {'error': {'message': 'Rate limit reached for model `qwen/qwen3.8-27b` in organization `org_01kcxk389be21vw1fp0ft1p2hr` service tier `on_demand` on requests per day ( |

## Failure taxonomy
Failed runs are counted once by primary class. Signals count every bad step, including ones the agent recovered from.
| Class | baseline failed runs | baseline signals | fixed failed runs | fixed signals | Guard | Fix |
|---|---|---|---|---|---|---|
| tool_misuse | 0 | 0 | 0 | 0 | schema_hint | Return the signature and an example call on bad arguments. |
| goal_drift | 0 | 0 | 0 | 0 | restate_goal | Restate the goal after every observation. |
| looping | 0 | 0 | 0 | 0 | dedupe | Skip repeated identical calls and nudge the model. |
| hallucinated_tool | 0 | 0 | 0 | 0 | list_tools | List the valid tools in the unknown-tool observation. |
| premature_final | 0 | 0 | 0 | 0 | require_observation | Reject final until a tool has been called. |
| wrong_result | 0 | 0 | 0 | 0 | restate_goal | Restate the goal; if it persists, tighten tool descriptions. |
| step_limit | 0 | 0 | 0 | 0 | dedupe | Stop wasted steps; raise max_steps only if progress was real. |
| invalid_json | 0 | 0 | 0 | 0 | - | JSON response format is on; the loop feeds the error back. |
| tool_error | 0 | 0 | 0 | 0 | schema_hint | Validate values inside the tool; show an example. |
| api_error | 30 | 0 | 29 | 0 | - | Infrastructure, not agent behaviour: check key, quota, network. |

## Delta (fixed minus baseline)
| Agent | Success rate (points) | Mean steps | Mean tokens |
|---|---|---|---|
| files | +10 | +1.8 | +3522 |
| ops | +0 | +0.0 | +0 |
| data | +0 | +0.0 | +0 |

With 10 runs per agent, a change of one or two runs can be chance.
