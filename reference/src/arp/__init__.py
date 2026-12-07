"""ARP reference implementation.

Producer and verifier for the Agent Reasoning Provenance standard
(ARP-0001 record format, ARP-0002 verification procedure), validating
against agent-reasoning-provenance-0.1.schema.json.
"""

from .canonical import canonicalize
from .crypto import generate_keypair, prefixed_digest
from .errors import (
    ArpError,
    ConformanceError,
    KeyResolutionError,
    StepFailure,
    UnsupportedAlgorithmError,
)
from .keys import (
    FileKeyDirectory,
    KeyAuthorityRecord,
    KeyDirectory,
    StaticKeyDirectory,
)
from .ledger import Ledger
from .policy import Tier2Decision, TrustPolicy
from .producer import Evaluation, Producer, ReleaseGate, validate_evaluations
from .segments import Segment, build_trace, rpav_segment, verify_trace
from .verifier import VerificationResult, Verifier

__version__ = "0.1.0"

__all__ = [
    "ArpError",
    "ConformanceError",
    "Evaluation",
    "FileKeyDirectory",
    "KeyAuthorityRecord",
    "KeyDirectory",
    "KeyResolutionError",
    "Ledger",
    "Producer",
    "ReleaseGate",
    "Segment",
    "StaticKeyDirectory",
    "StepFailure",
    "Tier2Decision",
    "TrustPolicy",
    "UnsupportedAlgorithmError",
    "VerificationResult",
    "Verifier",
    "build_trace",
    "canonicalize",
    "generate_keypair",
    "prefixed_digest",
    "rpav_segment",
    "validate_evaluations",
    "verify_trace",
]
