"""Web3 Domain Agent for SDAT Swarm.

Provides real, production-grade architectural evaluation logic for Blockchain / Web3:
- D-41: Web3SpecialistAgent
  - web3.key-management (Non-custodial key hygiene, KMS signers, zero hardcoded secrets)
  - web3.rpc-retry (Multi-provider fallback, exponential backoff, rate limit resilience)
  - web3.transaction-lifecycle (Gas estimation, nonce sequencing, mined receipt confirmation)
  - frontend.web3 (Wallet connect lifecycle, network switching, transaction status UX)
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from sdat.models import DecisionStatus, EvidenceFact, Priority


class Web3SpecialistAgent:
    """D-41: Audits blockchain & web3 client integrations, provider resilience, and key hygiene."""

    agent_id: str = "D-41"
    agent_name: str = "web3_specialist_agent"
    concepts_owned: tuple[str, ...] = (
        "web3.key-management",
        "web3.rpc-retry",
        "web3.transaction-lifecycle",
        "frontend.web3",
    )

    def __init__(self, agent_id: str = "D-41", agent_name: str = "web3_specialist_agent") -> None:
        self.agent_id = agent_id
        self.agent_name = agent_name

    def run(self, project_context: dict[str, Any]) -> dict[str, Any]:
        target_root = Path(project_context.get("target_root", "."))
        run_id = project_context.get("run_id", "run-local")
        raw_facts = project_context.get("evidence_facts", [])

        facts: list[EvidenceFact] = [
            f if isinstance(f, EvidenceFact) else EvidenceFact.from_dict(f)
            for f in raw_facts
            if isinstance(f, (EvidenceFact, dict))
        ]

        decisions = []

        # ─────────────────────────────────────────────────────────────────────
        # 1. web3.key-management: Non-custodial Key Hygiene
        # ─────────────────────────────────────────────────────────────────────
        hardcoded_key_evidences: list[dict[str, Any]] = []
        kms_signer_evidences: list[dict[str, Any]] = []

        for f in facts:
            snip = getattr(f, "snippet", "") or ""
            subj = getattr(f, "subject", "") or ""
            if re.search(r"(?:0x[a-fA-F0-9]{64}|private_key\s*=\s*['\"][0-9a-zA-Z]{64}['\"])", snip):
                hardcoded_key_evidences.append({
                    "file": str(getattr(f, "file_path", "")),
                    "line": getattr(f, "line_range", (1, 1))[0],
                    "snippet": snip[:100],
                    "note": "CRITICAL: Apparent hardcoded raw private key in source code",
                })
            if any(k in subj.lower() or k in snip.lower() for k in ("kms", "vault", "hardwarewallet", "localkeysigner", "awskms")):
                kms_signer_evidences.append({
                    "file": str(getattr(f, "file_path", "")),
                    "line": getattr(f, "line_range", (1, 1))[0],
                    "snippet": snip[:100],
                    "note": "Dedicated KMS or remote vault signer integration detected",
                })

        if hardcoded_key_evidences:
            decisions.append({
                "concept_id": "web3.key-management",
                "concept_name": "Non-Custodial Key Hygiene",
                "status": DecisionStatus.MISCONFIGURED.value,
                "confidence": 0.95,
                "evidence": hardcoded_key_evidences[:2],
                "misconfiguration": "Hardcoded raw private key or unmasked mnemonic discovered in application code.",
                "gaps": ["Hardcoded private key detected", "Lack of KMS/hardware signer boundary"],
                "recommendation": "Immediately rotate exposed credentials and delegate signing to a cloud KMS (AWS KMS, GCP Cloud KMS, or Vault).",
                "priority": Priority.CRITICAL.value,
            })
        elif kms_signer_evidences:
            decisions.append({
                "concept_id": "web3.key-management",
                "concept_name": "Non-Custodial Key Hygiene",
                "status": DecisionStatus.IMPLEMENTED.value,
                "confidence": 0.90,
                "evidence": kms_signer_evidences[:2],
                "misconfiguration": None,
                "gaps": [],
                "recommendation": None,
                "priority": Priority.INFO.value,
            })
        else:
            decisions.append({
                "concept_id": "web3.key-management",
                "concept_name": "Non-Custodial Key Hygiene",
                "status": DecisionStatus.MISSING.value,
                "confidence": 0.75,
                "evidence": [],
                "misconfiguration": None,
                "gaps": ["No dedicated signing manager or secure key isolation boundary detected."],
                "recommendation": "Use external environment-driven signers or KMS provider rather than loading raw keys in process memory.",
                "priority": Priority.HIGH.value,
            })

        # ─────────────────────────────────────────────────────────────────────
        # 2. web3.rpc-retry: RPC Provider Failover & Retry
        # ─────────────────────────────────────────────────────────────────────
        rpc_evidences: list[dict[str, Any]] = []
        has_fallback_rpc = False

        for f in facts:
            snip = getattr(f, "snippet", "") or ""
            subj = getattr(f, "subject", "") or ""
            if any(k in snip.lower() or k in subj.lower() for k in ("ethclient.dial", "web3.http", "jsonrpcprovider", "fallbackprovider", "alchemy", "infura")):
                rpc_evidences.append({
                    "file": str(getattr(f, "file_path", "")),
                    "line": getattr(f, "line_range", (1, 1))[0],
                    "snippet": snip[:100],
                    "note": "Web3 RPC provider client instantiation",
                })
            if any(k in snip.lower() for k in ("fallbackprovider", "multicall", "retry_interval", "max_retries")):
                has_fallback_rpc = True

        if rpc_evidences and has_fallback_rpc:
            decisions.append({
                "concept_id": "web3.rpc-retry",
                "concept_name": "RPC Provider Failover & Retry",
                "status": DecisionStatus.IMPLEMENTED.value,
                "confidence": 0.92,
                "evidence": rpc_evidences[:3],
                "misconfiguration": None,
                "gaps": [],
                "recommendation": None,
                "priority": Priority.INFO.value,
            })
        elif rpc_evidences:
            decisions.append({
                "concept_id": "web3.rpc-retry",
                "concept_name": "RPC Provider Failover & Retry",
                "status": DecisionStatus.MISCONFIGURED.value,
                "confidence": 0.88,
                "evidence": rpc_evidences[:2],
                "misconfiguration": "Web3 client uses a single direct RPC provider endpoint without automatic retry or fallback URLs.",
                "gaps": ["Single point of failure on node RPC endpoint", "No rate-limiting backoff strategy"],
                "recommendation": "Wrap provider in a multi-endpoint FallbackProvider with randomized backoff on 429/timeout errors.",
                "priority": Priority.HIGH.value,
            })
        else:
            decisions.append({
                "concept_id": "web3.rpc-retry",
                "concept_name": "RPC Provider Failover & Retry",
                "status": DecisionStatus.MISSING.value,
                "confidence": 0.70,
                "evidence": [],
                "misconfiguration": None,
                "gaps": ["No JSON-RPC provider configuration detected."],
                "recommendation": "Configure primary and secondary node provider failover URLs.",
                "priority": Priority.MEDIUM.value,
            })

        # ─────────────────────────────────────────────────────────────────────
        # 3. web3.transaction-lifecycle: Confirmation, Gas, Nonce
        # ─────────────────────────────────────────────────────────────────────
        tx_evidences: list[dict[str, Any]] = []
        has_receipt_wait = False

        for f in facts:
            snip = (getattr(f, "snippet", "") or "").lower()
            if any(k in snip for k in ("sendtransaction", "send_raw_transaction", "transact(")):
                tx_evidences.append({
                    "file": str(getattr(f, "file_path", "")),
                    "line": getattr(f, "line_range", (1, 1))[0],
                    "snippet": getattr(f, "snippet", "")[:100],
                    "note": "Transaction submission call detected",
                })
            if any(k in snip for k in ("waitformined", "waitforreceipt", "transactionreceipt", "wait_for_transaction")):
                has_receipt_wait = True

        if tx_evidences and has_receipt_wait:
            decisions.append({
                "concept_id": "web3.transaction-lifecycle",
                "concept_name": "Web3 Transaction Lifecycle",
                "status": DecisionStatus.IMPLEMENTED.value,
                "confidence": 0.90,
                "evidence": tx_evidences[:3],
                "misconfiguration": None,
                "gaps": [],
                "recommendation": None,
                "priority": Priority.INFO.value,
            })
        elif tx_evidences:
            decisions.append({
                "concept_id": "web3.transaction-lifecycle",
                "concept_name": "Web3 Transaction Lifecycle",
                "status": DecisionStatus.MISCONFIGURED.value,
                "confidence": 0.85,
                "evidence": tx_evidences[:2],
                "misconfiguration": "Transactions are broadcasted asynchronously without awaiting mined block receipts or handling re-org replacement nonces.",
                "gaps": ["No transaction receipt confirmation polling", "Missing gas surge re-pricing / speedup"],
                "recommendation": "Implement receipt confirmation polling with configurable block confirmation thresholds and replacement fee bumps.",
                "priority": Priority.HIGH.value,
            })
        else:
            decisions.append({
                "concept_id": "web3.transaction-lifecycle",
                "concept_name": "Web3 Transaction Lifecycle",
                "status": DecisionStatus.MISSING.value,
                "confidence": 0.65,
                "evidence": [],
                "misconfiguration": None,
                "gaps": ["No smart contract transaction invocation lifecycle detected."],
                "recommendation": "Adopt resilient transaction lifecycle management with explicit gas estimation and block confirmation counts.",
                "priority": Priority.LOW.value,
            })

        # ─────────────────────────────────────────────────────────────────────
        # 4. frontend.web3: Wallet UX & Network Switching
        # ─────────────────────────────────────────────────────────────────────
        wallet_evidences: list[dict[str, Any]] = []
        for f in facts:
            snip = (getattr(f, "snippet", "") or "").lower()
            if any(k in snip for k in ("useaccount", "wagmi", "rainbowkit", "web3modal", "useconnect")):
                wallet_evidences.append({
                    "file": str(getattr(f, "file_path", "")),
                    "line": getattr(f, "line_range", (1, 1))[0],
                    "snippet": getattr(f, "snippet", "")[:100],
                    "note": "Web3 frontend wallet connection hook/component",
                })

        if wallet_evidences:
            decisions.append({
                "concept_id": "frontend.web3",
                "concept_name": "Web3 Frontend & Wallet Connection UX",
                "status": DecisionStatus.IMPLEMENTED.value,
                "confidence": 0.92,
                "evidence": wallet_evidences[:3],
                "misconfiguration": None,
                "gaps": [],
                "recommendation": None,
                "priority": Priority.INFO.value,
            })
        else:
            decisions.append({
                "concept_id": "frontend.web3",
                "concept_name": "Web3 Frontend & Wallet Connection UX",
                "status": DecisionStatus.MISSING.value,
                "confidence": 0.60,
                "evidence": [],
                "misconfiguration": None,
                "gaps": ["No web3 wallet connection provider found in frontend UI."],
                "recommendation": "Integrate Wagmi, RainbowKit, or AppKit for seamless wallet connection and network mismatch alerts.",
                "priority": Priority.LOW.value,
            })

        return {
            "agent_id": self.agent_id,
            "agent_name": self.agent_name,
            "run_id": run_id,
            "target_root": str(target_root),
            "concepts_evaluated": len(decisions),
            "decisions": decisions,
        }
