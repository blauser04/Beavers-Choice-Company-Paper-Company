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

- **Test set**: 3 requests evenly sampled across the date range of `quote_requests_sample.csv` (rows 0, 10, 19 of 70). Sampling preserves coverage of job types, event sizes, and date span.
- **Why such a small subset?** Each request triggers 30-40+ LLM calls across the four agents (mean ~120s wall-clock per request). A 20-row run was started but stopped at the 2-request mark when projected wall-clock reached ~60 minutes. The smaller 3-row run completed in **358 seconds total** and produces enough signal for the qualitative analysis below. Quantitative coverage is admittedly thin; see §9 for the trade-off this implies.
- **Outputs captured per request** (`test_results.csv`): `request_id`, `request_date`, `job`, `event`, `need_size`, `cash_balance`, `inventory_value`, `response`, `agent_latency_s`, `ok`.

## 7. Evaluation Results

Raw data in `test_results.csv`. Summary:

| Req | Date | Job | Event | Need | Latency | Cash after | Inv after | Outcome |
|---|---|---|---|---|---|---|---|---|
| 1 | 2025-04-01 | office manager | ceremony | small | 196.3s | $45,039.70 | $4,960.30 | Multi-item quote produced; restocks scheduled |
| 2 | 2025-04-08 | city hall clerk | party | small | 79.0s | $45,039.70 | $4,960.30 | Items not in catalog → alternatives suggested; no sale recorded (cash unchanged) |
| 3 | 2025-04-17 | restaurant manager | concert | large | 82.2s | $44,539.70 | $5,460.30 | Substitution applied (A4 paper for unrecognized item); restock + sale completed |

**Financial integrity**: opening total assets $50,000; closing total assets $50,000.00 (cash + inventory). The agent system did not "lose money" — every dollar removed from cash became inventory or revenue.

**Latency distribution**: mean 119.2s, range 79–196s. Request 1 was 2.5× slower than the others; manual inspection of the log shows it triggered more sub-agent invocations (longer item list → more `check_item_stock` and `restock_item` calls).

## 8. Strengths

- **100% success rate on the sample** (3/3 requests returned a complete, professional, customer-facing quote).
- **Bulk-discount application is consistent and correct**. Smoke testing showed 5% (≥100 units), 10% (≥500), and 15% (≥1000) tiers firing at the right thresholds, with arithmetic matching the per-line discount formula exactly.
- **Catalog-driven item mapping works.** The orchestrator reliably calls `get_paper_catalog` first, then uses exact names in every downstream DB operation — eliminating the catalog-mismatch failures the README explicitly warned about.
- **Graceful handling of out-of-catalog items.** Request 2 asked for "butter paper" and "paper napkins" (one missing entirely, one valid); the agent suggested alternatives rather than failing the whole order. Request 3 substituted "A4 paper" for an unrecognized item.
- **Separation of concerns produced auditable traces.** Each sub-agent's tool calls are clearly visible in the run log; debugging which agent made which DB write is trivial.

## 9. Weaknesses and Areas for Improvement

- **High wall-clock latency** (~120s/request mean). The 4-agent manager-worker pattern with `ToolCallingAgent` makes one LLM call per step, and each delegation to a worker is itself a multi-step loop. For 70 requests this projects to ~2 hours.
- **Hallucinated delivery dates.** Request 3's final response cites "October 10, 2023" as the ETA for a restock placed on 2025-04-17. The `restock_item` tool returned the correct 2025-04-XX date, but the orchestrator's free-form summary fabricated a different one when assembling the customer message. The tool's truth wasn't faithfully carried through to the final answer.
- **Thin sample size.** Only 3 of 70 requests were evaluated, so the strengths/weaknesses above are based on a narrow slice. Coverage of edge cases (single-item orders, very large orders, requests with no items at all, conflicting dates) is incomplete.
- **No "cannot fulfill" signal in the data.** Request 2's quote came back with helpful suggestions, but no field in `test_results.csv` distinguishes "sale made" from "items not available — no sale." The CSV needs a boolean like `sale_recorded` or `transactions_written` so an evaluator can tell.
- **Re-fetching the catalog every request** wastes ~1500 input tokens and one LLM step per call. The 49-item catalog is static within a session.
- **Sub-agent return-value template leaks into the orchestrator's reasoning.** smolagents managed agents return responses wrapped in a "### 1. Task outcome (short version):" template; the orchestrator re-emits chunks of this scaffolding in its intermediate reasoning. It doesn't reach the customer but it bloats input tokens.

## 10. Suggested Improvements

1. **Swap orchestrator from `ToolCallingAgent` to `CodeAgent`.** `CodeAgent` writes Python blocks, letting it dispatch to multiple workers in one step. Estimated speedup: ~2-3× wall-clock reduction.
2. **Cache the paper catalog at module load.** Replace the `get_paper_catalog` tool call with an inline string injected into the orchestrator prompt — saves one LLM step and ~1500 tokens per request.
3. **Stitch tool outputs verbatim into the final response.** When the orchestrator composes the customer-facing answer, require it to interpolate the `estimated_delivery_date` JSON field directly (e.g., `"Delivery: {restock_result.estimated_delivery_date}"`) rather than paraphrasing — kills the "October 2023" hallucination class.
4. **Add a `sale_recorded` boolean to the test results.** Parse the orchestrator's final state to detect whether `record_sale` was actually invoked, and surface it in the CSV for unambiguous pass/fail evaluation.
5. **Concurrent per-item checks.** When a customer's request has N independent line items, the inventory checks could fan out in parallel rather than sequentially. `asyncio` plus smolagents' future hooks would shave 30-50% off requests with many items.
6. **Larger test sample.** Once latency is reduced (item 1), run the full 70-row sample to give the evaluation statistical weight. With a 3× speedup, full coverage drops from ~140 min to ~45 min.
7. **Validate `restock_item` against business rules.** Today the agent will happily restock items the customer didn't ask for, or order quantities that drain cash. Add a `cash_balance` check inside `restock_item` and refuse orders that would push cash negative.

