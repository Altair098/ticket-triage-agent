# Evaluation Report

- Classification accuracy on labeled test set: 79%
- Total tickets processed: 82
- Auto-resolved: 14 (17%)
- Escalated with pre-attached context: 68

## Handling time
- Baseline (manual triage, 4.0 min/ticket): 328.0 minutes total
- With pipeline: 143.0 minutes total
- Reduction: 56.4%

## Cost
- Baseline human-only cost: $196.80
- Pipeline cost (human time + LLM calls): $86.13
- Reduction: 56.2%
