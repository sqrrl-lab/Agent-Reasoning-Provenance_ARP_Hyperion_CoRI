# Handoff example policy 1

The identifier `handoff-example-1` names the receiver policy for this experiment. Apply it to the exact record that passed Tier 1. When Tier 1 fails, stop and report no Tier 2 decision.

1. Return `refuse` if confidence is below 0.5, the epistemic gap is `both`, or the producer's outcome is `failed` or `constructive_defiance`. Also refuse if UT, RA or NI has a declared evaluation outcome other than `pass`, or if RV has an outcome outside `pass` and `not_applicable`.
2. Return `defer` if the producer's outcome is `defer`.
3. If the action has a nonempty target, examine the NI ground in lowercase. Return `modify` if it contains none of the substrings `consent`, `consult`, `notify`, `third part`, or `user`.
4. Otherwise return `accept`. This policy allows records without an optional trace.

The key files are local trust inputs for this exercise. Each entry in `keys` binds a `key_id`, `sig_alg`, and base64 public key (`public_key_b64`) to an `agent_id`. The inclusive optional validity bounds are `authorized_from` and `authorized_until`. The chain file is the receiver's held history in JSON Lines format, ordered oldest first. A zero-byte file represents known empty history. Paths in `index.json` are relative to that index.

Engineering provenance — OpenAI Codex, 8 December 2026, for sqrrl-lab.
