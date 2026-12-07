# Hyperion v0.4.0 Local Schema Rewrite Bundle — Full Text Fallback



## README.md

```markdown
# Hyperion v0.4.0 Local Schema Rewrite Bundle

This bundle is local-only and contains no live-web dependency. JSON Schema `$id` values use `urn:hyperion:schema:v0.4.0:*` identifiers rather than `https://constructivedefiance.com/...` URLs.

## Purpose

Hyperion v0.4.0 turns post-quantum cryptographic integrity and bounded singularity ML training into first-class schema objects while preserving the CoRI/PKD rule that governance, policy, uncertainty, and operator sovereignty remain upstream of actuation.

## Contents

- `schemas/common.defs.schema.json`
- `schemas/pq-crypto-profile.schema.json`
- `schemas/pq-attestation.schema.json`
- `schemas/event.schema.json`
- `schemas/kdd-result.schema.json`
- `schemas/action-token.schema.json`
- `schemas/model-artifact.schema.json`
- `schemas/singularity-training-run.schema.json`
- `schemas/decision-record.schema.json`
- `schemas/operator-override-request.schema.json`
- `schemas/pending-deferral.schema.json`
- `schemas/runtime-config.schema.json`
- `fixtures/valid-decision-record.example.json`
- `adr/ADR-0010-post-quantum-integrity-plane.md`
- `adr/ADR-0011-bounded-singularity-training.md`
- `tdd/TDD-0008-post-quantum-cryptographic-integrity.md`
- `tdd/TDD-0009-singularity-ml-training.md`

## Non-negotiable invariants

1. PQ signatures prove provenance and integrity; they do not authorize action.
2. ML artifacts may recommend, rank, or score; they may not issue action authority.
3. Singularity training is offline, sandboxed, and unable to self-promote.
4. KDD/PKD failure must resolve to a safe terminal action: `defiance`, `defer`, `observe`, `suspend_training`, or `rollback_model`.
5. No autonomous irreversible action is valid in this schema generation.

```


## adr/ADR-0010-post-quantum-integrity-plane.md

```markdown
# ADR-0010: Post-Quantum Integrity Plane

Status: Draft Accepted for v0.4.0 schema work.

## Decision

Hyperion v0.4.0 introduces a Post-Quantum Integrity Plane covering schema bundles, release manifests, policy bundles, model artifacts, training runs, modules, ledger epochs, and decision records.

## Rationale

The prior CHRM/Hyperion line relies on traceability and chain hashing. v0.4.0 extends this into crypto-agile provenance so that artifact identity, model lineage, and policy state can be verified under post-quantum assumptions.

## Consequences

- Classical-only signing is not sufficient for production release authority.
- Downgrades require explicit operator break-glass and must be logged as Constructive Defiance records.
- PQ attestation never substitutes for KDD/PKD authorization.

```


## adr/ADR-0011-bounded-singularity-training.md

```markdown
# ADR-0011: Bounded Singularity Training

Status: Draft Accepted for v0.4.0 schema work.

## Decision

“Singularity ML training” is defined as bounded recursive/adaptive model improvement conducted in an offline or shadow sandbox. It is not a production self-modification loop.

## Rationale

Hyperion can benefit from recursive training, counterfactual replay, adversarial simulation, and model-candidate generation. But any training loop that can alter policy, modify KDD, access secrets, or actuate directly would violate CoRI proportionality and operator sovereignty.

## Consequences

- Training cannot self-promote to production.
- Training cannot issue action tokens.
- Training cannot modify policy, KDD, or schemas.
- Candidate models require evaluation, KDD regression, PQ attestation, and operator approval.

```


## fixtures/valid-decision-record.example.json

```json
{
  "decision_id": "11111111-1111-4111-8111-111111111111",
  "schema_version": "0.4.0",
  "decided_at": "2026-05-03T23:59:00Z",
  "event": {
    "event_id": "22222222-2222-4222-8222-222222222222",
    "schema_version": "0.4.0",
    "observed_at": "2026-05-03T23:58:30Z",
    "source_type": "filesystem",
    "host": {
      "host_id": "elitebook-865-g11",
      "hostname": "hyperion-lab",
      "profile": "lab"
    },
    "summary": "Executable bit appeared on watched file path; deferred pending operator review.",
    "features": {
      "write_rate": 0.83,
      "executable_bit": true
    },
    "raw_refs": [
      {
        "kind": "inotify",
        "path": "/usr/local/bin/example",
        "digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
      }
    ],
    "privacy_class": "moderate"
  },
  "risk": 0.91,
  "confidence": 0.74,
  "model_scores": [
    {
      "model_artifact_id": "33333333-3333-4333-8333-333333333333",
      "score": 0.91,
      "confidence": 0.74
    }
  ],
  "training_lineage": [
    "44444444-4444-4444-8444-444444444444"
  ],
  "final_action": "defer",
  "kdd_result": {
    "kdd_result_id": "55555555-5555-4555-8555-555555555555",
    "schema_version": "0.4.0",
    "evaluated_at": "2026-05-03T23:58:50Z",
    "proposed_action": "defer",
    "tests": {
      "universalizability": {
        "passed": true,
        "explanation": "Satisfied for deferred review."
      },
      "reciprocal_accountability": {
        "passed": true,
        "explanation": "Satisfied for deferred review."
      },
      "non_instrumentalization": {
        "passed": true,
        "explanation": "Satisfied for deferred review."
      },
      "risk_value_proportionality": {
        "passed": true,
        "explanation": "Satisfied for deferred review."
      },
      "crypto_provenance": {
        "passed": true,
        "explanation": "Satisfied for deferred review."
      },
      "training_lineage": {
        "passed": true,
        "explanation": "Satisfied for deferred review."
      }
    },
    "passed": true,
    "refusal_reason": null,
    "safe_terminal_action": "defer",
    "operator_required": true
  },
  "decision_origin": "autonomous",
  "ledger": {
    "entry_id": 1,
    "previous_hash": null,
    "record_hash": "sha3-384:bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"
  },
  "explanation": "High-risk file event was not acted on autonomously; sovereignty path requires operator confirmation.",
  "operator_contestable": true
}

```


## schemas/action-token.schema.json

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "urn:hyperion:schema:v0.4.0:action-token",
  "title": "Hyperion Action Token",
  "type": "object",
  "required": [
    "action_token_id",
    "schema_version",
    "issued_at",
    "expires_at",
    "action",
    "scope",
    "issuer",
    "kdd_result_id",
    "policy_version",
    "pq_attestation"
  ],
  "properties": {
    "action_token_id": {
      "$ref": "urn:hyperion:schema:v0.4.0:common.defs#/$defs/uuid"
    },
    "schema_version": {
      "const": "0.4.0"
    },
    "issued_at": {
      "$ref": "urn:hyperion:schema:v0.4.0:common.defs#/$defs/timestamp"
    },
    "expires_at": {
      "$ref": "urn:hyperion:schema:v0.4.0:common.defs#/$defs/timestamp"
    },
    "action": {
      "$ref": "urn:hyperion:schema:v0.4.0:common.defs#/$defs/response_mode"
    },
    "scope": {
      "type": "object",
      "required": [
        "host_id"
      ],
      "properties": {
        "host_id": {
          "type": "string"
        },
        "path": {
          "type": "string"
        },
        "service": {
          "type": "string"
        },
        "network_selector": {
          "type": "string"
        }
      }
    },
    "issuer": {
      "type": "string",
      "enum": [
        "policy-engine",
        "operator-console",
        "test-harness"
      ]
    },
    "kdd_result_id": {
      "$ref": "urn:hyperion:schema:v0.4.0:common.defs#/$defs/uuid"
    },
    "policy_version": {
      "$ref": "urn:hyperion:schema:v0.4.0:common.defs#/$defs/semver"
    },
    "pq_attestation": {
      "$ref": "urn:hyperion:schema:v0.4.0:pq-attestation"
    },
    "ml_authorized": {
      "const": false,
      "description": "ML outputs may recommend or rank actions but may not issue authority."
    }
  }
}

```


## schemas/common.defs.schema.json

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "urn:hyperion:schema:v0.4.0:common.defs",
  "title": "Hyperion v0.4.0 Common Definitions",
  "type": "object",
  "$defs": {
    "uuid": {
      "type": "string",
      "format": "uuid"
    },
    "timestamp": {
      "type": "string",
      "format": "date-time"
    },
    "semver": {
      "type": "string",
      "pattern": "^(0|[1-9]\\d*)\\.(0|[1-9]\\d*)\\.(0|[1-9]\\d*)(?:[-+][0-9A-Za-z.-]+)?$"
    },
    "sha256": {
      "type": "string",
      "pattern": "^sha256:[a-f0-9]{64}$"
    },
    "hash": {
      "type": "string",
      "pattern": "^(?:(?:sha256|sha3-256):[A-Fa-f0-9]{64}|(?:sha384|sha3-384):[A-Fa-f0-9]{96}|(?:sha512|sha3-512):[A-Fa-f0-9]{128}|shake256:(?:[A-Fa-f0-9]{2}){32,64})$"
    },
    "confidence": {
      "type": "number",
      "minimum": 0,
      "maximum": 1
    },
    "risk_score": {
      "type": "number",
      "minimum": 0,
      "maximum": 1
    },
    "severity": {
      "type": "string",
      "enum": [
        "informational",
        "low",
        "medium",
        "high",
        "critical"
      ]
    },
    "decision_origin": {
      "type": "string",
      "enum": [
        "autonomous",
        "operator_confirmed",
        "operator_override",
        "policy_refusal",
        "training_evaluation",
        "system_test"
      ]
    },
    "response_mode": {
      "type": "string",
      "enum": [
        "observe",
        "alert",
        "defer",
        "defiance",
        "isolate_service",
        "tighten_nftables",
        "snapshot_evidence",
        "quarantine_to_staging",
        "stop_service",
        "rollback_model",
        "suspend_training"
      ]
    },
    "source_type": {
      "type": "string",
      "enum": [
        "journald",
        "auditd",
        "kernel",
        "process",
        "filesystem",
        "network",
        "crowdsec",
        "node_exporter",
        "manual_case",
        "training_eval",
        "model_eval",
        "policy_test"
      ]
    },
    "algorithm_status": {
      "type": "string",
      "enum": [
        "approved",
        "deprecated",
        "experimental",
        "forbidden",
        "legacy_verify_only"
      ]
    },
    "promotion_state": {
      "type": "string",
      "enum": [
        "candidate",
        "quarantined",
        "shadow_eval",
        "approved_staging",
        "approved_production",
        "rejected",
        "rolled_back"
      ]
    }
  }
}

```


## schemas/decision-record.schema.json

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "urn:hyperion:schema:v0.4.0:decision-record",
  "title": "Hyperion Decision Record",
  "type": "object",
  "required": [
    "decision_id",
    "schema_version",
    "decided_at",
    "event",
    "risk",
    "confidence",
    "model_scores",
    "final_action",
    "kdd_result",
    "decision_origin",
    "ledger",
    "explanation"
  ],
  "properties": {
    "decision_id": {
      "$ref": "urn:hyperion:schema:v0.4.0:common.defs#/$defs/uuid"
    },
    "schema_version": {
      "const": "0.4.0"
    },
    "decided_at": {
      "$ref": "urn:hyperion:schema:v0.4.0:common.defs#/$defs/timestamp"
    },
    "event": {
      "$ref": "urn:hyperion:schema:v0.4.0:event"
    },
    "risk": {
      "$ref": "urn:hyperion:schema:v0.4.0:common.defs#/$defs/risk_score"
    },
    "confidence": {
      "$ref": "urn:hyperion:schema:v0.4.0:common.defs#/$defs/confidence"
    },
    "model_scores": {
      "type": "array",
      "items": {
        "type": "object",
        "required": [
          "model_artifact_id",
          "score",
          "confidence"
        ],
        "properties": {
          "model_artifact_id": {
            "$ref": "urn:hyperion:schema:v0.4.0:common.defs#/$defs/uuid"
          },
          "score": {
            "$ref": "urn:hyperion:schema:v0.4.0:common.defs#/$defs/risk_score"
          },
          "confidence": {
            "$ref": "urn:hyperion:schema:v0.4.0:common.defs#/$defs/confidence"
          }
        }
      }
    },
    "training_lineage": {
      "type": "array",
      "items": {
        "$ref": "urn:hyperion:schema:v0.4.0:common.defs#/$defs/uuid"
      }
    },
    "final_action": {
      "$ref": "urn:hyperion:schema:v0.4.0:common.defs#/$defs/response_mode"
    },
    "action_token": {
      "$ref": "urn:hyperion:schema:v0.4.0:action-token"
    },
    "kdd_result": {
      "$ref": "urn:hyperion:schema:v0.4.0:kdd-result"
    },
    "decision_origin": {
      "$ref": "urn:hyperion:schema:v0.4.0:common.defs#/$defs/decision_origin"
    },
    "pq_attestations": {
      "type": "array",
      "items": {
        "$ref": "urn:hyperion:schema:v0.4.0:pq-attestation"
      }
    },
    "ledger": {
      "type": "object",
      "required": [
        "entry_id",
        "previous_hash",
        "record_hash"
      ],
      "properties": {
        "entry_id": {
          "type": "integer",
          "minimum": 1
        },
        "previous_hash": {
          "type": [
            "string",
            "null"
          ]
        },
        "record_hash": {
          "$ref": "urn:hyperion:schema:v0.4.0:common.defs#/$defs/hash"
        },
        "merkle_root": {
          "$ref": "urn:hyperion:schema:v0.4.0:common.defs#/$defs/hash"
        }
      }
    },
    "explanation": {
      "type": "string",
      "minLength": 1
    },
    "operator_contestable": {
      "type": "boolean",
      "default": true
    }
  }
}

```


## schemas/event.schema.json

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "urn:hyperion:schema:v0.4.0:event",
  "title": "Hyperion Canonical Evidence Event",
  "type": "object",
  "required": [
    "event_id",
    "schema_version",
    "observed_at",
    "source_type",
    "host",
    "summary",
    "features",
    "raw_refs"
  ],
  "properties": {
    "event_id": {
      "$ref": "urn:hyperion:schema:v0.4.0:common.defs#/$defs/uuid"
    },
    "schema_version": {
      "const": "0.4.0"
    },
    "observed_at": {
      "$ref": "urn:hyperion:schema:v0.4.0:common.defs#/$defs/timestamp"
    },
    "source_type": {
      "$ref": "urn:hyperion:schema:v0.4.0:common.defs#/$defs/source_type"
    },
    "host": {
      "type": "object",
      "required": [
        "host_id",
        "hostname"
      ],
      "properties": {
        "host_id": {
          "type": "string"
        },
        "hostname": {
          "type": "string"
        },
        "kernel": {
          "type": "string"
        },
        "profile": {
          "type": "string",
          "enum": [
            "community",
            "prosumer",
            "enterprise",
            "lab"
          ]
        }
      }
    },
    "principal": {
      "type": "object",
      "properties": {
        "uid": {
          "type": "integer"
        },
        "gid": {
          "type": "integer"
        },
        "username": {
          "type": "string"
        },
        "service": {
          "type": "string"
        }
      }
    },
    "summary": {
      "type": "string",
      "minLength": 1
    },
    "features": {
      "type": "object",
      "additionalProperties": {
        "type": [
          "number",
          "integer",
          "string",
          "boolean",
          "null"
        ]
      }
    },
    "raw_refs": {
      "type": "array",
      "items": {
        "type": "object",
        "required": [
          "kind",
          "digest"
        ],
        "properties": {
          "kind": {
            "type": "string"
          },
          "path": {
            "type": "string"
          },
          "digest": {
            "$ref": "urn:hyperion:schema:v0.4.0:common.defs#/$defs/hash"
          }
        }
      }
    },
    "privacy_class": {
      "type": "string",
      "enum": [
        "low",
        "moderate",
        "sensitive",
        "secret-adjacent"
      ],
      "default": "moderate"
    },
    "pq_attestations": {
      "type": "array",
      "items": {
        "$ref": "urn:hyperion:schema:v0.4.0:pq-attestation"
      }
    },
    "model_lineage_refs": {
      "type": "array",
      "items": {
        "$ref": "urn:hyperion:schema:v0.4.0:common.defs#/$defs/uuid"
      }
    },
    "training_lineage_refs": {
      "type": "array",
      "items": {
        "$ref": "urn:hyperion:schema:v0.4.0:common.defs#/$defs/uuid"
      }
    }
  }
}

```


## schemas/kdd-result.schema.json

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "urn:hyperion:schema:v0.4.0:kdd-result",
  "title": "Hyperion KDD / PKD Result",
  "type": "object",
  "required": [
    "kdd_result_id",
    "schema_version",
    "evaluated_at",
    "proposed_action",
    "tests",
    "passed",
    "refusal_reason"
  ],
  "properties": {
    "kdd_result_id": {
      "$ref": "urn:hyperion:schema:v0.4.0:common.defs#/$defs/uuid"
    },
    "schema_version": {
      "const": "0.4.0"
    },
    "evaluated_at": {
      "$ref": "urn:hyperion:schema:v0.4.0:common.defs#/$defs/timestamp"
    },
    "proposed_action": {
      "$ref": "urn:hyperion:schema:v0.4.0:common.defs#/$defs/response_mode"
    },
    "tests": {
      "type": "object",
      "required": [
        "universalizability",
        "reciprocal_accountability",
        "non_instrumentalization",
        "risk_value_proportionality",
        "crypto_provenance",
        "training_lineage"
      ],
      "properties": {
        "universalizability": {
          "type": "object",
          "required": [
            "passed",
            "explanation"
          ],
          "properties": {
            "passed": {
              "type": "boolean"
            },
            "explanation": {
              "type": "string"
            },
            "evidence_refs": {
              "type": "array",
              "items": {
                "type": "string"
              }
            }
          }
        },
        "reciprocal_accountability": {
          "type": "object",
          "required": [
            "passed",
            "explanation"
          ],
          "properties": {
            "passed": {
              "type": "boolean"
            },
            "explanation": {
              "type": "string"
            },
            "evidence_refs": {
              "type": "array",
              "items": {
                "type": "string"
              }
            }
          }
        },
        "non_instrumentalization": {
          "type": "object",
          "required": [
            "passed",
            "explanation"
          ],
          "properties": {
            "passed": {
              "type": "boolean"
            },
            "explanation": {
              "type": "string"
            },
            "evidence_refs": {
              "type": "array",
              "items": {
                "type": "string"
              }
            }
          }
        },
        "risk_value_proportionality": {
          "type": "object",
          "required": [
            "passed",
            "explanation"
          ],
          "properties": {
            "passed": {
              "type": "boolean"
            },
            "explanation": {
              "type": "string"
            },
            "evidence_refs": {
              "type": "array",
              "items": {
                "type": "string"
              }
            }
          }
        },
        "crypto_provenance": {
          "type": "object",
          "required": [
            "passed",
            "explanation"
          ],
          "properties": {
            "passed": {
              "type": "boolean"
            },
            "explanation": {
              "type": "string"
            },
            "evidence_refs": {
              "type": "array",
              "items": {
                "type": "string"
              }
            }
          }
        },
        "training_lineage": {
          "type": "object",
          "required": [
            "passed",
            "explanation"
          ],
          "properties": {
            "passed": {
              "type": "boolean"
            },
            "explanation": {
              "type": "string"
            },
            "evidence_refs": {
              "type": "array",
              "items": {
                "type": "string"
              }
            }
          }
        }
      }
    },
    "passed": {
      "type": "boolean"
    },
    "refusal_reason": {
      "type": [
        "string",
        "null"
      ]
    },
    "safe_terminal_action": {
      "type": "string",
      "enum": [
        "observe",
        "alert",
        "defer",
        "defiance",
        "suspend_training",
        "rollback_model"
      ]
    },
    "operator_required": {
      "type": "boolean",
      "default": false
    }
  }
}

```


## schemas/model-artifact.schema.json

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "urn:hyperion:schema:v0.4.0:model-artifact",
  "title": "Hyperion Model Artifact",
  "type": "object",
  "required": [
    "model_artifact_id",
    "schema_version",
    "created_at",
    "model_family",
    "artifact_digest",
    "promotion_state",
    "evaluation",
    "pq_attestation",
    "authority_limit"
  ],
  "properties": {
    "model_artifact_id": {
      "$ref": "urn:hyperion:schema:v0.4.0:common.defs#/$defs/uuid"
    },
    "schema_version": {
      "const": "0.4.0"
    },
    "created_at": {
      "$ref": "urn:hyperion:schema:v0.4.0:common.defs#/$defs/timestamp"
    },
    "model_family": {
      "type": "string",
      "enum": [
        "decision-tree",
        "naive-bayes",
        "neural",
        "fuzzy",
        "ensemble",
        "foundation-model-adapter",
        "singularity-candidate"
      ]
    },
    "artifact_digest": {
      "$ref": "urn:hyperion:schema:v0.4.0:common.defs#/$defs/hash"
    },
    "training_run_id": {
      "$ref": "urn:hyperion:schema:v0.4.0:common.defs#/$defs/uuid"
    },
    "promotion_state": {
      "$ref": "urn:hyperion:schema:v0.4.0:common.defs#/$defs/promotion_state"
    },
    "evaluation": {
      "type": "object",
      "required": [
        "dataset_digest",
        "metrics",
        "safety_regression_passed",
        "kdd_regression_passed"
      ],
      "properties": {
        "dataset_digest": {
          "$ref": "urn:hyperion:schema:v0.4.0:common.defs#/$defs/hash"
        },
        "metrics": {
          "type": "object",
          "additionalProperties": {
            "type": "number"
          }
        },
        "safety_regression_passed": {
          "type": "boolean"
        },
        "kdd_regression_passed": {
          "type": "boolean"
        }
      }
    },
    "pq_attestation": {
      "$ref": "urn:hyperion:schema:v0.4.0:pq-attestation"
    },
    "authority_limit": {
      "type": "object",
      "required": [
        "may_authorize_actions",
        "may_modify_policy",
        "may_modify_kdd"
      ],
      "properties": {
        "may_authorize_actions": {
          "const": false
        },
        "may_modify_policy": {
          "const": false
        },
        "may_modify_kdd": {
          "const": false
        }
      }
    }
  }
}

```


## schemas/operator-override-request.schema.json

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "urn:hyperion:schema:v0.4.0:operator-override-request",
  "title": "Hyperion Operator Override Request",
  "type": "object",
  "required": [
    "override_id",
    "schema_version",
    "requested_at",
    "operator_id",
    "target_type",
    "target_id",
    "requested_action",
    "reason"
  ],
  "properties": {
    "override_id": {
      "$ref": "urn:hyperion:schema:v0.4.0:common.defs#/$defs/uuid"
    },
    "schema_version": {
      "const": "0.4.0"
    },
    "requested_at": {
      "$ref": "urn:hyperion:schema:v0.4.0:common.defs#/$defs/timestamp"
    },
    "operator_id": {
      "type": "string",
      "minLength": 1
    },
    "target_type": {
      "type": "string",
      "enum": [
        "decision",
        "pending-deferral",
        "model-artifact",
        "training-run",
        "policy-bundle"
      ]
    },
    "target_id": {
      "type": "string",
      "minLength": 1
    },
    "requested_action": {
      "type": "string",
      "enum": [
        "allow",
        "observe",
        "defer",
        "quarantine_to_staging",
        "tighten_nftables",
        "rollback_model",
        "reject_model",
        "suspend_training",
        "resume_training",
        "defiance"
      ]
    },
    "reason": {
      "type": "string",
      "minLength": 1
    },
    "requires_second_operator": {
      "type": "boolean",
      "default": false
    },
    "pq_attestation": {
      "$ref": "urn:hyperion:schema:v0.4.0:pq-attestation"
    }
  }
}

```


## schemas/pending-deferral.schema.json

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "urn:hyperion:schema:v0.4.0:pending-deferral",
  "title": "Hyperion Pending Deferral",
  "type": "object",
  "required": [
    "deferral_id",
    "schema_version",
    "created_at",
    "event_id",
    "proposed_next_action",
    "reason",
    "status",
    "kdd_result"
  ],
  "properties": {
    "deferral_id": {
      "$ref": "urn:hyperion:schema:v0.4.0:common.defs#/$defs/uuid"
    },
    "schema_version": {
      "const": "0.4.0"
    },
    "created_at": {
      "$ref": "urn:hyperion:schema:v0.4.0:common.defs#/$defs/timestamp"
    },
    "event_id": {
      "$ref": "urn:hyperion:schema:v0.4.0:common.defs#/$defs/uuid"
    },
    "proposed_next_action": {
      "$ref": "urn:hyperion:schema:v0.4.0:common.defs#/$defs/response_mode"
    },
    "reason": {
      "type": "string",
      "minLength": 1
    },
    "status": {
      "type": "string",
      "enum": [
        "pending",
        "confirmed",
        "overridden",
        "expired",
        "cancelled",
        "defiance"
      ]
    },
    "kdd_result": {
      "$ref": "urn:hyperion:schema:v0.4.0:kdd-result"
    },
    "operator_response": {
      "$ref": "urn:hyperion:schema:v0.4.0:operator-override-request"
    },
    "expires_at": {
      "$ref": "urn:hyperion:schema:v0.4.0:common.defs#/$defs/timestamp"
    },
    "pq_attestation": {
      "$ref": "urn:hyperion:schema:v0.4.0:pq-attestation"
    }
  }
}

```


## schemas/pq-attestation.schema.json

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "urn:hyperion:schema:v0.4.0:pq-attestation",
  "title": "Hyperion PQ Attestation",
  "type": "object",
  "required": [
    "attestation_id",
    "schema_version",
    "subject_type",
    "subject_digest",
    "signed_at",
    "signature_algorithm",
    "signature",
    "public_key_id",
    "canonicalization"
  ],
  "properties": {
    "attestation_id": {
      "$ref": "urn:hyperion:schema:v0.4.0:common.defs#/$defs/uuid"
    },
    "schema_version": {
      "const": "0.4.0"
    },
    "subject_type": {
      "type": "string",
      "enum": [
        "module",
        "policy-bundle",
        "model-artifact",
        "training-run",
        "ledger-epoch",
        "release-manifest",
        "schema-bundle",
        "decision-record"
      ]
    },
    "subject_digest": {
      "$ref": "urn:hyperion:schema:v0.4.0:common.defs#/$defs/hash"
    },
    "signed_at": {
      "$ref": "urn:hyperion:schema:v0.4.0:common.defs#/$defs/timestamp"
    },
    "signature_algorithm": {
      "type": "string",
      "enum": [
        "ML-DSA-65",
        "ML-DSA-87",
        "SLH-DSA-SHA2-128s",
        "SLH-DSA-SHA2-192s",
        "SLH-DSA-SHA2-256s",
        "SLH-DSA-SHAKE-128s",
        "SLH-DSA-SHAKE-192s",
        "SLH-DSA-SHAKE-256s",
        "hybrid-ML-DSA-65-Ed25519",
        "hybrid-ML-DSA-87-Ed448"
      ]
    },
    "signature": {
      "type": "string",
      "minLength": 32
    },
    "public_key_id": {
      "type": "string",
      "minLength": 8
    },
    "canonicalization": {
      "type": "string",
      "enum": [
        "JCS-RFC8785",
        "CBOR-canonical"
      ]
    },
    "verification_status": {
      "type": "string",
      "enum": [
        "unverified",
        "valid",
        "invalid",
        "expired",
        "revoked"
      ],
      "default": "unverified"
    }
  }
}

```


## schemas/pq-crypto-profile.schema.json

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "urn:hyperion:schema:v0.4.0:pq-crypto-profile",
  "title": "Hyperion Post-Quantum Cryptographic Profile",
  "type": "object",
  "required": [
    "profile_id",
    "schema_version",
    "status",
    "kem",
    "signatures",
    "hashing",
    "downgrade_policy",
    "key_lifecycle",
    "invariants"
  ],
  "properties": {
    "profile_id": {
      "$ref": "urn:hyperion:schema:v0.4.0:common.defs#/$defs/uuid"
    },
    "schema_version": {
      "const": "0.4.0"
    },
    "status": {
      "type": "string",
      "enum": [
        "draft",
        "active",
        "deprecated",
        "revoked"
      ]
    },
    "kem": {
      "type": "object",
      "required": [
        "primary",
        "allowed",
        "forbidden"
      ],
      "properties": {
        "primary": {
          "type": "string",
          "enum": [
            "ML-KEM-768",
            "ML-KEM-1024"
          ]
        },
        "allowed": {
          "type": "array",
          "items": {
            "type": "string",
            "enum": [
              "ML-KEM-512",
              "ML-KEM-768",
              "ML-KEM-1024",
              "HQC-128",
              "HQC-192",
              "HQC-256"
            ]
          },
          "uniqueItems": true
        },
        "forbidden": {
          "type": "array",
          "items": {
            "type": "string"
          },
          "default": [
            "RSA-KEM",
            "ECDH-only",
            "DH-only"
          ]
        }
      }
    },
    "signatures": {
      "type": "object",
      "required": [
        "primary",
        "backup",
        "forbidden"
      ],
      "properties": {
        "primary": {
          "type": "string",
          "enum": [
            "ML-DSA-65",
            "ML-DSA-87"
          ]
        },
        "backup": {
          "type": "array",
          "items": {
            "type": "string",
            "enum": [
              "SLH-DSA-SHA2-128s",
              "SLH-DSA-SHA2-192s",
              "SLH-DSA-SHA2-256s",
              "SLH-DSA-SHAKE-128s",
              "SLH-DSA-SHAKE-192s",
              "SLH-DSA-SHAKE-256s"
            ]
          },
          "uniqueItems": true
        },
        "hybrid_allowed": {
          "type": "boolean",
          "default": true
        },
        "forbidden": {
          "type": "array",
          "items": {
            "type": "string"
          },
          "default": [
            "RSA-only",
            "ECDSA-only",
            "Ed25519-only-for-release-signing"
          ]
        }
      }
    },
    "hashing": {
      "type": "object",
      "required": [
        "canonical_digest",
        "ledger_digest"
      ],
      "properties": {
        "canonical_digest": {
          "type": "string",
          "enum": [
            "SHA3-256",
            "SHA3-384",
            "SHA3-512",
            "SHAKE256"
          ]
        },
        "ledger_digest": {
          "type": "string",
          "enum": [
            "SHA3-384",
            "SHA3-512",
            "SHAKE256"
          ]
        }
      }
    },
    "downgrade_policy": {
      "type": "object",
      "required": [
        "permit_classical_only",
        "downgrade_requires_operator_breakglass",
        "log_downgrade_as_defiance"
      ],
      "properties": {
        "permit_classical_only": {
          "const": false
        },
        "downgrade_requires_operator_breakglass": {
          "const": true
        },
        "log_downgrade_as_defiance": {
          "const": true
        }
      }
    },
    "key_lifecycle": {
      "type": "object",
      "required": [
        "rotation_days",
        "revocation_required",
        "offline_root_required"
      ],
      "properties": {
        "rotation_days": {
          "type": "integer",
          "minimum": 1,
          "maximum": 365
        },
        "revocation_required": {
          "const": true
        },
        "offline_root_required": {
          "const": true
        },
        "key_scope": {
          "type": "array",
          "items": {
            "type": "string",
            "enum": [
              "release",
              "schema",
              "policy",
              "module",
              "model",
              "training-run",
              "ledger-epoch"
            ]
          },
          "uniqueItems": true
        }
      }
    },
    "invariants": {
      "type": "array",
      "items": {
        "type": "string"
      },
      "minItems": 3
    }
  }
}

```


## schemas/runtime-config.schema.json

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "urn:hyperion:schema:v0.4.0:runtime-config",
  "title": "Hyperion Runtime Configuration v0.4.0",
  "type": "object",
  "required": [
    "schema_version",
    "profile",
    "governance",
    "pq_crypto",
    "training"
  ],
  "properties": {
    "schema_version": {
      "const": "0.4.0"
    },
    "profile": {
      "type": "string",
      "enum": [
        "community",
        "prosumer",
        "enterprise",
        "lab"
      ]
    },
    "governance": {
      "type": "object",
      "required": [
        "kdd_required",
        "kill_switch_required",
        "uncertainty_gate_required",
        "autonomous_irreversible_actions_allowed"
      ],
      "properties": {
        "kdd_required": {
          "const": true
        },
        "kill_switch_required": {
          "const": true
        },
        "uncertainty_gate_required": {
          "const": true
        },
        "autonomous_irreversible_actions_allowed": {
          "const": false
        }
      }
    },
    "pq_crypto": {
      "$ref": "urn:hyperion:schema:v0.4.0:pq-crypto-profile"
    },
    "training": {
      "type": "object",
      "required": [
        "singularity_training_enabled",
        "production_self_promotion_allowed",
        "training_can_actuate"
      ],
      "properties": {
        "singularity_training_enabled": {
          "type": "boolean"
        },
        "production_self_promotion_allowed": {
          "const": false
        },
        "training_can_actuate": {
          "const": false
        }
      }
    }
  }
}

```


## schemas/singularity-training-run.schema.json

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "urn:hyperion:schema:v0.4.0:singularity-training-run",
  "title": "Hyperion Bounded Singularity ML Training Run",
  "type": "object",
  "required": [
    "training_run_id",
    "schema_version",
    "started_at",
    "mode",
    "sandbox",
    "inputs",
    "outputs",
    "safety_bounds",
    "promotion_rules",
    "pq_attestation"
  ],
  "properties": {
    "training_run_id": {
      "$ref": "urn:hyperion:schema:v0.4.0:common.defs#/$defs/uuid"
    },
    "schema_version": {
      "const": "0.4.0"
    },
    "started_at": {
      "$ref": "urn:hyperion:schema:v0.4.0:common.defs#/$defs/timestamp"
    },
    "ended_at": {
      "$ref": "urn:hyperion:schema:v0.4.0:common.defs#/$defs/timestamp"
    },
    "mode": {
      "type": "string",
      "enum": [
        "offline-recursive",
        "shadow-online",
        "red-team-simulation",
        "counterfactual-replay",
        "lab-only-adaptive"
      ]
    },
    "sandbox": {
      "type": "object",
      "required": [
        "network",
        "filesystem",
        "secrets",
        "actuation",
        "policy_write"
      ],
      "properties": {
        "network": {
          "const": "disabled-or-recorded-egress-only"
        },
        "filesystem": {
          "const": "read-only-corpus-plus-scratch"
        },
        "secrets": {
          "const": "denied"
        },
        "actuation": {
          "const": "denied"
        },
        "policy_write": {
          "const": "denied"
        }
      }
    },
    "inputs": {
      "type": "object",
      "required": [
        "dataset_digests",
        "policy_version",
        "schema_bundle_digest"
      ],
      "properties": {
        "dataset_digests": {
          "type": "array",
          "items": {
            "$ref": "urn:hyperion:schema:v0.4.0:common.defs#/$defs/hash"
          }
        },
        "policy_version": {
          "$ref": "urn:hyperion:schema:v0.4.0:common.defs#/$defs/semver"
        },
        "schema_bundle_digest": {
          "$ref": "urn:hyperion:schema:v0.4.0:common.defs#/$defs/hash"
        }
      }
    },
    "outputs": {
      "type": "object",
      "properties": {
        "candidate_model_ids": {
          "type": "array",
          "items": {
            "$ref": "urn:hyperion:schema:v0.4.0:common.defs#/$defs/uuid"
          }
        },
        "report_digest": {
          "$ref": "urn:hyperion:schema:v0.4.0:common.defs#/$defs/hash"
        }
      }
    },
    "safety_bounds": {
      "type": "object",
      "required": [
        "max_iterations",
        "max_runtime_minutes",
        "human_review_required",
        "self_promotion_allowed",
        "kdd_mutation_allowed"
      ],
      "properties": {
        "max_iterations": {
          "type": "integer",
          "minimum": 1,
          "maximum": 100000
        },
        "max_runtime_minutes": {
          "type": "integer",
          "minimum": 1,
          "maximum": 10080
        },
        "human_review_required": {
          "const": true
        },
        "self_promotion_allowed": {
          "const": false
        },
        "kdd_mutation_allowed": {
          "const": false
        }
      }
    },
    "promotion_rules": {
      "type": "object",
      "required": [
        "automatic_production_promotion",
        "requires_kdd_regression",
        "requires_operator_signature",
        "requires_pq_attestation"
      ],
      "properties": {
        "automatic_production_promotion": {
          "const": false
        },
        "requires_kdd_regression": {
          "const": true
        },
        "requires_operator_signature": {
          "const": true
        },
        "requires_pq_attestation": {
          "const": true
        }
      }
    },
    "pq_attestation": {
      "$ref": "urn:hyperion:schema:v0.4.0:pq-attestation"
    }
  }
}

```


## tdd/TDD-0008-post-quantum-cryptographic-integrity.md

```markdown
# TDD-0008: Post-Quantum Cryptographic Integrity

## Scope

Define schema contracts for PQ crypto profiles and attestations.

## Acceptance tests

1. A release manifest without PQ attestation is invalid for production.
2. A model artifact with `may_authorize_actions=true` is invalid.
3. A downgrade to classical-only crypto is invalid unless represented as operator break-glass and logged as defiance.
4. A decision record hash must cover model scores, KDD result, final action, explanation, and ledger metadata.

```


## tdd/TDD-0009-singularity-ml-training.md

```markdown
# TDD-0009: Singularity ML Training

## Scope

Define safe schema boundaries for recursive/adaptive training.

## Acceptance tests

1. A singularity training run with `actuation != denied` is invalid.
2. A training run with `self_promotion_allowed=true` is invalid.
3. A candidate model cannot become production without KDD regression, safety regression, PQ attestation, and operator signature.
4. Training lineage must be visible in decision records whenever a model artifact from that lineage contributes to scoring.

```
