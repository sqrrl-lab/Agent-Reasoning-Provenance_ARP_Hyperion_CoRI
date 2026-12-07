# Hyperion research artifacts

The September archive contains the CHRM host-security research daemon, its Cargo manifest (v0.2.0), a v0.3-era contract layer, earlier KDD variants and a derived-artifact record crediting Claude (Anthropic). The separate v0.4.0 text bundle specifies proposed local contracts, including post-quantum evidence and constraints on offline model training. The Python ARP package has its own record and verification contracts.

## Validate the schema collections

With the ARP Python environment active, run the following from the repository root.

```sh
python tools/check_contracts.py
```

The checker loads all twelve v0.4 schemas into a registry indexed by their declared URNs, resolves each reference, and validates the supplied decision fixture. It also checks the eight schemas in the Rust ZIP. The repeated hex digits and synthetic identifiers in the v0.4 example illustrate field formats. This check does not authenticate them.

## Reproduce the Rust checks

Use Linux, Git, Python 3.11 or later and a Rust toolchain managed by rustup. From the repository root, use a new output directory. The first Cargo run fetches the locked crates.

```sh
python tools/prepare_hyperion.py ../hyperion-review
cd ../hyperion-review
rustup toolchain install 1.98.1 --profile minimal
cargo +1.98.1 check --locked --all-targets
cargo +1.98.1 test --locked
```

The preparation tool verifies the original ZIP’s SHA-256 digest, copies its build inputs into a fresh directory and applies the review patch. The embedded Git repository, hooks, manuscripts and KDD lineage stay in the archive. The patch contains both source and Cargo dependency changes. The label “review” identifies an engineering derivative. Designating a canonical Hyperion runtime remains a maintainer decision.

The derivative withholds decisions when model scores are invalid. SQLite commits each decision with a queued JSONL export. A single committed byte offset lets an interrupted export resume. Operator resolutions retain the originating decision’s recorded KDD result. Existing records keep their historical values. For preexisting installations, the exporter treats the existing JSONL bytes as its starting point. Historical gaps require a separate reconciliation.

The model uses the same binary cross-entropy objective evaluated directly in logit space. Startup training rejects non-finite loss. The runtime binds its control socket before starting sensors. A separate startup check disables process collection and the network proxy, watches a temporary fixture directory, and checks corresponding SQLite and JSONL evidence. On Linux with Unix-domain sockets available, build the binary with `cargo +1.98.1 build --locked` and run `python tools/smoke_hyperion.py ../hyperion-review/target/debug/chrm` from the repository root. The tests use synthetic data and temporary storage. Live host sensors, model calibration, authorization of real operators, model training promotion and production deployment remain outside its validation scope. See the audit report for lockfile advisories and other limits.

Engineering documentation prepared by OpenAI Codex, 7 December 2026, for the CoRI / CHRM-HyperionAI Project.
