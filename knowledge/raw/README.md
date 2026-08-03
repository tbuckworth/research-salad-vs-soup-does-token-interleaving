# Raw source layer

Files in this directory are immutable source snapshots. Do not edit a snapshot
after it has been registered. If an external source changes, add a new file and
a new manifest entry.

Finalized project runs under `../../output/` are also primary sources for this
wiki. They remain in place because duplicating their raw logs, JSONL cells,
metrics, code, and hashes would add tens of megabytes without improving
provenance.

See [source-manifest.md](source-manifest.md) for the complete register.
