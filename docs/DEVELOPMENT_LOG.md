# Development log

Append dated entries in chronological order. Record the outcome, verification, open issues, and links to relevant work. Add a later entry when a result changes.

## 2026-11-25 — Development foundation

- Recorded product requirements for original preservation, independent assets, branching creative history, platform coverage, and local-first operation.
- Established development instructions, preliminary module boundaries, a staged roadmap, and task and decision registers.
- Scoped this increment to documentation. Initial implementation work begins with MP-001 through MP-003 in the [Backlog](BACKLOG.md).

## 2026-11-25 — Direct ChatGPT development: discovery and creative graph experiment

- Owner selected the main ChatGPT conversation as the primary development workspace; GitHub remains the durable shared source of truth. Codex is optional for specialized execution.
- Added workflow vocabulary, mobile and desktop evaluation matrix, and 14 platform-neutral acceptance scenarios in [Creative workflows](CREATIVE_WORKFLOWS.md), [Platforms](PLATFORMS.md), and [Acceptance](ACCEPTANCE.md).
- Implemented a reversible [creative graph experiment](../experiments/creative-graph/README.md) with five check groups executed successfully against the same class and test functions in a JavaScript sandbox. No claim of Node CI, device or file-system testing.
- Preserved existing foundation branch and opened a separate discovery branch based on it. No production framework selected. Next investigate actual media byte integrity, atomic save/recovery, portable export, and candidate stacks in parallel.
