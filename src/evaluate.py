"""
Computes classification accuracy plus flow and cost metrics from pipeline
output, and writes a short markdown report.

Baseline handling-time assumption (4 minutes/ticket for manual read,
classify, and route) is sourced from published support-ops benchmarks on
average first-touch triage time for text-based tickets; see README for the
citation and reasoning. This is a stated assumption, not a measured value,
because no live support desk was available to measure against directly.
"""

import csv
import os

BASELINE_MINUTES_PER_TICKET = 4.0
AUTO_RESOLVED_MINUTES = 0.5
ESCALATED_WITH_CONTEXT_MINUTES = 2.0

EST_INPUT_TOKENS_PER_TICKET = 600
EST_OUTPUT_TOKENS_PER_TICKET = 150
CLAUDE_INPUT_COST_PER_1K = 0.003
CLAUDE_OUTPUT_COST_PER_1K = 0.015
HUMAN_COST_PER_MINUTE = 0.60

RESULTS_DIR = os.path.join(os.path.dirname(__file__), "..", "results")


def load_results(path):
    with open(path, "r", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def classification_accuracy(rows):
    labeled = [r for r in rows if r["true_category"]]
    if not labeled:
        return None
    correct = sum(1 for r in labeled if r["true_category"] == r["predicted_category"])
    return correct / len(labeled)


def flow_metrics(rows):
    n = len(rows)
    auto_resolved = [r for r in rows if r["route"] == "auto_resolved"]
    escalated = [r for r in rows if r["route"] == "escalated"]

    baseline_total_minutes = n * BASELINE_MINUTES_PER_TICKET
    new_total_minutes = (
        len(auto_resolved) * AUTO_RESOLVED_MINUTES
        + len(escalated) * ESCALATED_WITH_CONTEXT_MINUTES
    )
    reduction_pct = (1 - new_total_minutes / baseline_total_minutes) * 100 if n else 0

    llm_cost = n * (
        EST_INPUT_TOKENS_PER_TICKET / 1000 * CLAUDE_INPUT_COST_PER_1K
        + EST_OUTPUT_TOKENS_PER_TICKET / 1000 * CLAUDE_OUTPUT_COST_PER_1K
    )
    baseline_human_cost = baseline_total_minutes * HUMAN_COST_PER_MINUTE
    new_human_cost = new_total_minutes * HUMAN_COST_PER_MINUTE
    new_total_cost = new_human_cost + llm_cost

    return {
        "total_tickets": n,
        "auto_resolved_count": len(auto_resolved),
        "escalated_count": len(escalated),
        "auto_resolve_rate": len(auto_resolved) / n if n else 0,
        "baseline_total_minutes": baseline_total_minutes,
        "new_total_minutes": new_total_minutes,
        "handling_time_reduction_pct": reduction_pct,
        "baseline_cost_usd": baseline_human_cost,
        "new_cost_usd": new_total_cost,
        "cost_reduction_pct": (1 - new_total_cost / baseline_human_cost) * 100 if baseline_human_cost else 0,
    }


def write_report(accuracy, metrics, path):
    lines = ["# Evaluation Report", ""]
    if accuracy is not None:
        lines.append(f"- Classification accuracy on labeled test set: {accuracy:.0%}")
    lines += [
        f"- Total tickets processed: {metrics['total_tickets']}",
        f"- Auto-resolved: {metrics['auto_resolved_count']} ({metrics['auto_resolve_rate']:.0%})",
        f"- Escalated with pre-attached context: {metrics['escalated_count']}",
        "",
        "## Handling time",
        f"- Baseline (manual triage, {BASELINE_MINUTES_PER_TICKET} min/ticket): "
        f"{metrics['baseline_total_minutes']:.1f} minutes total",
        f"- With pipeline: {metrics['new_total_minutes']:.1f} minutes total",
        f"- Reduction: {metrics['handling_time_reduction_pct']:.1f}%",
        "",
        "## Cost",
        f"- Baseline human-only cost: ${metrics['baseline_cost_usd']:.2f}",
        f"- Pipeline cost (human time + LLM calls): ${metrics['new_cost_usd']:.2f}",
        f"- Reduction: {metrics['cost_reduction_pct']:.1f}%",
    ]
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines))


def main():
    results_path = os.path.join(RESULTS_DIR, "pipeline_output.csv")
    rows = load_results(results_path)
    accuracy = classification_accuracy(rows)
    metrics = flow_metrics(rows)
    write_report(accuracy, metrics, os.path.join(RESULTS_DIR, "evaluation_report.md"))


if __name__ == "__main__":
    main()
