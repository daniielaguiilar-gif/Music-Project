# Creative graph experiment

Reversible, dependency-free ECMAScript catalog-semantics experiment, not a production stack choice. Run `node experiments/creative-graph/checks.mjs` from the repository root using a modern Node runtime. The same class and test functions were executed in the ChatGPT JavaScript sandbox before commit: five check groups passed.

Demonstrates distinct asset identities referencing one blob token, immutable revisions, multiple-parent derivations, divergent branch heads, pinned project references, invalid reference rejection, and JSON snapshot round trip. Blob IDs are fixture tokens, not verified byte digests. No real media, file system writes, recording, synthesis, UI, disk crash recovery, concurrent writes, migration or native platform tests. Layer settings are captured as operation metadata; lock enforcement and DSP are not implemented. This experiment does not select a production language or close MP-004/MP-005.

See [acceptance scenarios](../../docs/ACCEPTANCE.md). Next compare a durable manifest and embedded database using deterministic WAV bytes and interrupted-write tests; compare platform packaging and native audio paths separately.
