"""
End-to-end ticket triage pipeline.

For each ticket: classify -> (if auto-resolvable category) retrieve + draft +
verify -> route to auto-resolve or human escalation based on a confidence
threshold. Non-auto-resolvable categories are always escalated, but with
classification and retrieved context pre-attached, which is the actual
time-saving mechanism for that portion of the queue.
"""

import csv
import os
import sys
import time

sys.path.insert(0, os.path.dirname(__file__))

from agents import classify_ticket, draft_response, verify_response
from retriever import KnowledgeBaseRetriever

AUTO_RESOLVE_CATEGORIES = {"account_access", "general_inquiry"}
CONFIDENCE_THRESHOLD = 0.7

DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "data")
KB_DIR = os.path.join(DATA_DIR, "knowledge_base")
RESULTS_DIR = os.path.join(os.path.dirname(__file__), "..", "results")


def process_ticket(ticket, retriever):
    category, urgency = classify_ticket(ticket["text"])

    outcome = {
        "ticket_id": ticket["ticket_id"],
        "text": ticket["text"],
        "true_category": ticket.get("true_category", ""),
        "predicted_category": category,
        "urgency": urgency,
    }

    if category not in AUTO_RESOLVE_CATEGORIES:
        outcome.update({
            "route": "escalated",
            "reason": "category not eligible for auto-resolution",
            "confidence": "",
            "draft_response": "",
        })
        return outcome

    retrieved = retriever.retrieve(ticket["text"], top_k=2)
    draft = draft_response(ticket["text"], retrieved)
    confidence, reason = verify_response(draft, retrieved)

    if confidence >= CONFIDENCE_THRESHOLD:
        route = "auto_resolved"
    else:
        route = "escalated"

    outcome.update({
        "route": route,
        "reason": reason,
        "confidence": confidence,
        "draft_response": draft,
    })
    return outcome


def run(input_csv, output_csv):
    retriever = KnowledgeBaseRetriever(KB_DIR)

    with open(input_csv, "r", encoding="utf-8") as f:
        tickets = list(csv.DictReader(f))

    results = []
    start = time.time()
    for ticket in tickets:
        result = process_ticket(ticket, retriever)
        results.append(result)
        print(f"[{result['route']:>13}] #{result['ticket_id']} -> {result['predicted_category']}")
    elapsed = time.time() - start

    os.makedirs(os.path.dirname(output_csv), exist_ok=True)
    fieldnames = ["ticket_id", "text", "true_category", "predicted_category", "urgency",
                  "route", "confidence", "reason", "draft_response"]
    with open(output_csv, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(results)

    print(f"\nProcessed {len(results)} tickets in {elapsed:.1f}s -> {output_csv}")
    return results


if __name__ == "__main__":
    run(
        input_csv=os.path.join(DATA_DIR, "tickets_test.csv"),
        output_csv=os.path.join(RESULTS_DIR, "pipeline_output.csv"),
    )
