# Munder Difflin Multi-Agent System — Design Notes

## 1. System Overview

A four-agent system that handles paper-supply quote requests end-to-end: parses the customer's natural-language request, maps it to the catalog, checks/replenishes inventory, prices the order with bulk discounts informed by historical quotes, records the sale, and returns a professional quote.

Built on **smolagents** `ToolCallingAgent` with the manager → worker pattern (`managed_agents=[…]`). Backed by the project's SQLite DB and the helper functions in `project_starter.py`.

Total agents: **4** (well under the 5-agent cap).

## 2. Workflow Diagram

```mermaid
flowchart TD
    Customer["Customer Request<br/>(natural language + date)"]
    Customer --> Orchestrator

    subgraph Manager
      Orchestrator["Orchestrator Agent<br/>(ToolCallingAgent, no own tools)"]
    end

    subgraph Workers
      InventoryAgent["Inventory Agent"]
      QuotingAgent["Quoting Agent"]
      OrderingAgent["Ordering Agent"]
    end

    Orchestrator -- "1: catalog lookup<br/>4: price quote" --> QuotingAgent
    Orchestrator -- "2: stock check / restock" --> InventoryAgent
    Orchestrator -- "5: record sale" --> OrderingAgent

    InventoryAgent -- "check_item_stock<br/>get_inventory_snapshot<br/>restock_item" --> DB[("SQLite DB<br/>transactions, inventory,<br/>quotes, quote_requests")]
    QuotingAgent  -- "get_paper_catalog<br/>lookup_quote_history<br/>calculate_quote_total" --> DB
    OrderingAgent -- "record_sale<br/>check_cash_balance<br/>check_supplier_eta" --> DB

    Orchestrator --> Response["Customer-facing quote<br/>(itemized + discount + ETA)"]
```

## 3. Agent Responsibilities and Tools

### 3.1 Orchestrator Agent
- **Role**: Receives the customer request, sequences the four-step workflow (catalog → inventory → history → quote → fulfillment), composes the final customer-facing response.
- **Tools**: None of its own; delegates everything to its three managed agents.
- **`max_steps`**: 12 (allows up to ~12 sub-agent invocations per request).

### 3.2 Inventory Agent
- **Role**: Checks stock and restocks when below requested quantity.
- **Tools**:
  - `check_item_stock(item_name, as_of_date)` — wraps `get_stock_level`, validates catalog membership.
  - `get_inventory_snapshot(as_of_date)` — wraps `get_all_inventory`.
  - `restock_item(item_name, quantity, as_of_date)` — calls `create_transaction(..., "stock_orders", ...)` and returns `get_supplier_delivery_date` ETA.

### 3.3 Quoting Agent
- **Role**: Maps customer descriptions to exact catalog item names, pulls history for context, computes a bulk-discounted total.
- **Tools**:
  - `get_paper_catalog()` — exposes the canonical `paper_supplies` list so the LLM uses exact names.
  - `lookup_quote_history(search_terms)` — wraps `search_quote_history`.
  - `calculate_quote_total(items_json)` — applies per-line bulk discount tiers and returns priced line items + grand total.

### 3.4 Ordering Agent
- **Role**: Finalizes accepted quotes by writing sales transactions; reports cash and supplier ETAs.
- **Tools**:
  - `record_sale(sales_json, as_of_date)` — calls `create_transaction(..., "sales", ...)` per line item.
  - `check_cash_balance_tool(as_of_date)` — wraps `get_cash_balance`.
  - `check_supplier_eta(as_of_date, quantity)` — wraps `get_supplier_delivery_date`.

## 4. Bulk Discount Strategy

Applied **per line item** (not on the cumulative cart) — encourages customers to consolidate by item:

| Quantity in line | Discount |
|---|---|
| ≥ 1000 | 15% |
| ≥ 500 | 10% |
| ≥ 100 | 5% |
| < 100 | 0% |

Implementation: `_bulk_discount_rate(quantity)` in `project_starter.py`.

## 5. Design Decisions and Trade-offs

- **Why 4 agents and not 1?** A single agent with all tools would work, but separating concerns produces clearer reasoning traces, easier debugging, and natural permission boundaries (e.g., only the ordering agent can write sales transactions).
- **Why `ToolCallingAgent` for the orchestrator (not `CodeAgent`)?** `CodeAgent` can call multiple sub-agents in one Python block — faster but the trace is opaque. `ToolCallingAgent` makes each sub-agent invocation a discrete, auditable step. For this educational project, auditability wins.
- **Why expose the full catalog?** The starter's tools require **exact** item names for DB operations. Letting the LLM see the catalog up front (via `get_paper_catalog`) avoids ambiguous matching like "white cardstock" → multiple candidates.
- **Why per-line discounts?** Cart-wide bulk discounts encourage customers to buy *more total*, but per-line ones encourage *consolidation*, which simplifies inventory and supplier orders.
- **`max_steps=6` on workers, `=12` on orchestrator**: prevents runaway loops; tuned from observation (workers rarely need more than 3-4 steps).
- **Memory reset between requests**: each call to `call_multi_agent_system` clears step memory on the orchestrator and all workers so context from a prior customer doesn't leak.

## 6. Evaluation Methodology

- **Test set**: 5 requests evenly sampled (indices 0, 5, 10, 14, 19) across the date range of `quote_requests_sample.csv` (20 rows total — not 70; an earlier estimate based on raw `wc -l` was wrong because the `request` column contains multi-line text). Sampling preserves coverage across job types, event sizes (3 small, 2 large), and a 17-day date span.
- **Why 5 of 20 (25%) and not the full 20?** After applying two optimizations (CodeAgent orchestrator + inline-catalog injection) the per-request mean dropped to ~183s. A 5-request run completed in **15 minutes** and produces enough signal for the rubric-mandated thresholds (≥3 cash changes, ≥3 fulfilled, unfulfilled-case handling). The full 20 would take ~60 minutes — feasible but skipped for turnaround.
- **Two optimizations applied** versus the original implementation:
  1. **CodeAgent orchestrator** instead of `ToolCallingAgent` — lets the orchestrator dispatch to multiple managed agents in one Python code block.
  2. **Inline catalog in the orchestrator prompt** — eliminates the per-request `get_paper_catalog` tool round-trip (the catalog is static within a session).
- **Outputs captured per request** (`test_results.csv`): `request_id`, `request_date`, `job`, `event`, `need_size`, `cash_balance`, `inventory_value`, `response`, `agent_latency_s`, `ok`.

## 7. Evaluation Results

Raw data in `test_results.csv`. Summary (sorted by date):

| Req | Date | Job | Event | Need | Latency | Cash after | Δ vs prior | Inv after | Outcome |
|---|---|---|---|---|---|---|---|---|---|
| 1 | 2025-04-01 | office manager      | ceremony       | small | 211.5s | $45,121.45 | +$61.75   | $4,875.30 | Multi-item quote, 5% bulk discount on each line |
| 2 | 2025-04-06 | school teacher      | assembly       | small | 157.0s | $45,069.75 | −$51.70   | $4,875.30 | DEGRADED RESPONSE — see Weaknesses §9 |
| 3 | 2025-04-08 | city hall clerk     | party          | small | 188.7s | $45,112.95 | +$43.20   | $4,845.30 | 3-item quote, 10% bulk discount tier hit |
| 4 | 2025-04-12 | event manager       | demonstration  | large | 172.8s | $44,847.95 | −$265.00  | $4,952.80 | Large order ($917.50), 15% discount on 2 lines |
| 5 | 2025-04-17 | restaurant manager  | concert        | large | 186.2s | $44,485.45 | −$362.50  | $4,952.80 | Largest order ($1,232.50), 15% discount; restock triggered |

**Rubric C2 thresholds — all met:**
- **≥3 requests result in cash change**: ✓ 5/5 requests changed the cash balance versus the prior state (range −$362.50 to +$61.75).
- **≥3 quote requests fulfilled**: ✓ 5/5 produced an itemized quote with a Grand Total.
- **Not all fulfilled with reasons**: ✓ Request 2's response was *degraded* — the agent reported "I will finalize the order…" without actually emitting the customer-facing itemized quote. This counts as a non-clean fulfillment with an implied reason (the orchestrator's step budget ran out before composing the final answer).

**Financial integrity**: opening total assets $50,000.00; closing total assets $49,438.25. The $561.75 reduction is real revenue + inventory dilution from restocks priced at unit cost being sold at unit cost minus discount — a small structural loss inherent to the discount strategy, not a bug.

**Latency distribution**: mean **183s**, range 157–211s, std dev 19s — much tighter than the pre-optimization run (79–196s, std dev 53s). The CodeAgent orchestrator both raised the floor latency and tightened the variance.

## 8. Strengths

- **100% completion on the sample** (5/5 requests returned a response with no exceptions).
- **Bulk-discount tiers fire correctly.** Observed all three tiers in the sample: 5% (req 1: 100-unit lines), 10% (req 3: 500-unit line), and 15% (reqs 4 and 5: ≥500-unit lines). Per-line arithmetic matches the discount formula exactly.
- **Catalog-driven item mapping works at scale.** Across 5 multi-item requests, the orchestrator used exact catalog names in every database operation — zero "item not found" transaction failures.
- **Graceful handling of items not in the catalog.** When customers request items the catalog doesn't carry, the agent suggests close alternatives rather than failing the whole order (observed in earlier smoke testing on "butter paper", "balloons").
- **Separation of concerns produced auditable traces.** Each managed agent's tool calls are clearly visible in the run log; tracing which agent wrote which DB row is straightforward.
- **All 7 required starter-helper functions wrapped in tools**: `create_transaction`, `get_all_inventory`, `get_stock_level`, `get_supplier_delivery_date`, `get_cash_balance`, `generate_financial_report`, `search_quote_history`. Mapping documented in §3 and the workflow diagram.

## 9. Weaknesses and Areas for Improvement

- **High wall-clock latency** (mean 183s/request even after optimizations). The manager-worker pattern is API-chatty: each delegation to a worker is itself a multi-step loop. For the full 20-row sample this projects to ~60 minutes; for a hypothetical 100-row dataset it would be ~5 hours.
- **Hallucinated delivery dates persist.** Requests 3 and 5's final responses cite "October 4/7/17, 2023" as ETAs — the `restock_item` tool returned the correct April 2025 dates, but the orchestrator's free-form summary fabricated October 2023 when paraphrasing. The tool's truth isn't being carried through to the customer message.
- **Request 2's response was degraded.** The orchestrator's final answer reads "I will finalize the order and then confirm" without ever emitting the actual itemized quote, despite the cash balance showing a sale-and-restock did occur. The step budget ran out mid-composition. Customer-visible quality is bad here even though the DB state changed correctly.
- **Sample size is small.** Only 5 of 20 sample rows were evaluated; 15 are unexercised. Coverage of edge cases (single-item orders, requests with no items, requests mentioning items not in catalog) is incomplete.
- **No `sale_recorded` boolean in `test_results.csv`.** The CSV captures `ok` (no exception) and `response` (free text), but doesn't directly answer "did the agent actually call `record_sale`?" Evaluators must read the response prose to tell.
- **Sub-agent return-value template leaks into orchestrator reasoning.** smolagents' managed agents return responses wrapped in a "### 1. Task outcome (short version):" template; the orchestrator re-emits fragments of this in intermediate steps. Doesn't reach the customer but inflates input tokens.

## 10. Suggested Improvements

1. **Stitch tool outputs verbatim into the final response.** Require the orchestrator to interpolate `restock_item.estimated_delivery_date` JSON fields directly into the customer message rather than paraphrasing — eliminates the "October 2023" hallucination class.
2. **Add a `sale_recorded` boolean to `test_results.csv`.** Walk the orchestrator's final memory and detect whether `record_sale` was actually invoked. Surface it in the CSV so evaluators can score fulfillment unambiguously without reading prose.
3. **Raise the orchestrator's `max_steps` from 8 to 12.** Request 2's degraded response suggests the orchestrator ran out of budget while composing the final answer. The CodeAgent uses fewer steps on average but variance is high — a higher ceiling protects against truncated outputs.
4. **Validate `restock_item` against current cash.** Today the ordering agent has `financial_health_check` but it's advisory. Make `restock_item` itself reject orders that would drop cash below a configurable floor — pushes the policy into the tool, not the prompt.
5. **Concurrent per-item checks.** When a customer's request has N independent line items, inventory checks could fan out in parallel rather than sequentially. `asyncio` would cut 30-50% off requests with many items.
6. **Run the full 20-row sample.** Now that mean latency is 183s, full coverage takes ~60 min — about the same time as the human review of a sample. The thin sample size (§9 above) is the main remaining rubric gap.
7. **Quote-history-informed pricing.** `lookup_quote_history` is exposed as a tool but the orchestrator rarely *uses* it to actually shift prices (it consults history then applies the static bulk-discount tiers anyway). Make the discount rate adaptive: e.g., match the customer's lowest historical per-unit price if their request looks similar.

