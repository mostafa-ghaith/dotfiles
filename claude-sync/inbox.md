# Instruction inbox

One entry per line, appended by agents per docs/self-improvement.md; reviewed with /tune-setup.

- [ ] Never ask him item-level domain picks (a classification, an item's identity); decide with evidence or park the item with a question for domain experts. — why: he is the engineer, not the estimator — target: global — src: 2026-12-06 "Do you think I know the answers to your questions??"
- [ ] Brief fan-out agents to do the work themselves (no subagents) and size scopes so one agent finishes alone; save reports to files. — why: parents hand back before children finish — target: docs/orchestration.md — src: 2026-10-15 memory nested-agents-hand-back-early
- [ ] Commit before delegating a review; review agents have write tools and may revert files you are editing. — why: edits silently vanished during a review — target: docs/orchestration.md — src: 2026-08-11 memory review-subagents-mutate-the-worktree
- [ ] In a PR or report, list every acceptance criterion with its status; say which can't be built and where they went. — why: an omitted criterion reads as met — target: docs/reporting.md — src: 2026-08-18 "did you do what was asked?"
- [ ] Record findings as comments on the owning ticket or edits to the spec/ADR, not new issues. — why: new issues add triage he didn't ask for — target: global (merge into "Finish work now") — src: 2026-08-20 "I do not want you to file issues"
- [ ] Shared-machine hazards (stale clones, gh rate limits, shared scratchpad, orphaned process groups, use `date -u`). — why: each symptom points at the wrong cause — target: repo:keplon-local docs/agents/worktrees.md — src: memory multi-agent-machine-hazards
- [ ] Verify what runs on staging by the image tag (`staging-<sha>`) and `git merge-base --is-ancestor`, not merged PRs. — why: merged PRs and live OpenAPI mislead — target: repo:keplon-local docs/agents/deploy-and-secrets.md — src: memory verify-deployed-commit-by-image-tag
- [ ] Re-test, then document: browser-pane clicks don't activate React in edecs-front; verify rendering there, hand interaction to a human. — why: dated, tool-specific — target: repo:keplon-frontend docs/verification.md — src: memory browser-clicks-dont-reach-react
