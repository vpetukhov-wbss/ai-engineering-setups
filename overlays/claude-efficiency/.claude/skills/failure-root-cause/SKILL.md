---
name: failure-root-cause
description: "Stop repeated Claude patch loops; isolate reproducible root cause before changing code."
---

# Root cause, not guess-and-patch
1. Capture *one* reproducible failure and the minimum relevant stack trace/log lines.
2. Distinguish environment/toolchain/config from the actual application defect.
3. State one causal hypothesis and the observable evidence that would confirm or disprove it.
4. Reproduce in the smallest targeted test or command. Make the smallest reversible change.
5. Re-run the failing check; then run the dependent regression gate.
6. If repeated repair hypotheses fail, stop guessing and change the investigation method. Continue when new evidence supports a fix; otherwise report the blocker, failing command, evidence and missing information. Do not hide failing tests or disable validation.
7. Never regenerate native Android/iOS projects, rewrite migrations, delete locks/branches, or change secrets as a 'fix' without explicit authorization.

