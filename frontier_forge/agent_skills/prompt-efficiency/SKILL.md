---
name: prompt-efficiency
description: Reduce repeated context, model calls, and network fetches with measured budgets.
tags: budget,cost,token,connection,cache,efficient,latency
license: MIT
---

# Efficient agent operation
- Prefer deterministic tools and cached validated evidence to unnecessary LLM calls.
- Route work using short skill descriptions; load full instructions only for selected skills.
- Deduplicate sources and repeated phrases; use a fixed context budget.
- Record estimated input size and actual provider usage separately when available.
- Batch independent retrievals only within rate limits, and honor source TTLs.
- Never silently use a paid endpoint, repeat failed calls, or imply token estimates are billing figures.
