"""Comprehensive unit and integration tests for SDAT AI Layer.

Tests:
1. Provider-agnostic AIConfig resolution (OpenRouter as primary, AI_MODEL override, disabled defaults)
2. OpenRouter Adapter implementation (payload creation, authorization, choice parsing, error resilience)
3. AIGateway fail-open resilience and routing
4. AI Enrichment Engine (deterministic mode, offline caching, live inference handling)
5. Markdown report rendering with all required architectural cards
"""

from __future__ import annotations

import io
import json
import urllib.error
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from sdat.ai.adapters.gemma import GemmaAdapter
from sdat.ai.adapters.openrouter import OpenRouterAdapter
from sdat.ai.config import AIConfig
from sdat.ai.enrichment import (
    enrich_findings,
    render_remediation_markdown,
)
from sdat.ai.explanation import SystemDesignExplainer
from sdat.ai.gateway import (
    AIEnrichmentResult,
    AIGateway,
    AnthropicProvider,
    GoogleGenAIProvider,
    NoneProvider,
    OllamaProvider,
    OpenAICompatibleProvider,
    OpenRouterProvider,
    RemediationItem,
)
from sdat.ai.grounding import GroundedContext
from sdat.ai.research import ResearchAgent
from sdat.concepts import Priority
from sdat.models import Decision, DecisionStatus, Evidence
from sdat.orchestrator import run_audit_pipeline
from sdat.telemetry.tracker import AuditTelemetry


def test_ai_config_openrouter_defaults():
    """Verify OpenRouter is auto-selected when OPENROUTER_API_KEY is present."""
    env = {
        "OPENROUTER_API_KEY": "sk-or-v1-testkey12345",
    }
    config = AIConfig.from_env(env)
    assert config.enabled is True
    assert config.provider == "openrouter"
    assert config.model == "qwen/qwen3-coder:free"
    assert config.api_key == "sk-or-v1-testkey12345"
    assert config.base_url == "https://openrouter.ai/api/v1"
    assert config.is_available is True


def test_ai_config_ai_model_override():
    """Verify AI_MODEL environment variable overrides default model ID."""
    env = {
        "OPENROUTER_API_KEY": "sk-or-v1-testkey12345",
        "AI_MODEL": "qwen/qwen3-coder:free",
    }
    config = AIConfig.from_env(env)
    assert config.model == "qwen/qwen3-coder:free"

    env_custom = {
        "OPENROUTER_API_KEY": "sk-or-v1-testkey12345",
        "AI_MODEL": "custom/coding-model-v2",
    }
    config_custom = AIConfig.from_env(env_custom)
    assert config_custom.model == "custom/coding-model-v2"


def test_ai_config_deterministic_default_when_no_keys():
    """Verify safe disabled state when no AI environment variables are provided."""
    config = AIConfig.from_env({})
    assert config.enabled is False
    assert config.provider == "none"
    assert config.is_available is False


def test_openrouter_adapter_mocked_completion():
    """Verify OpenRouterAdapter correctly constructs requests and extracts completion."""
    adapter = OpenRouterAdapter(
        model="qwen/qwen3-coder:free",
        api_key="sk-or-test-key",
    )
    assert adapter.is_configured() is True

    fake_response_data = {
        "id": "gen-12345",
        "choices": [
            {
                "message": {
                    "role": "assistant",
                    "content": '{"executive_summary": "Solid architecture.", "items": []}',
                }
            }
        ],
    }

    mock_resp = MagicMock()
    mock_resp.read.return_value = json.dumps(fake_response_data).encode("utf-8")
    mock_resp.__enter__.return_value = mock_resp

    with patch("urllib.request.urlopen", return_value=mock_resp) as mock_urlopen:
        result = adapter.complete(prompt="Analyze this system.", system_prompt="You are an auditor.")

        assert '{"executive_summary": "Solid architecture.", "items": []}' in result
        mock_urlopen.assert_called_once()
        req = mock_urlopen.call_args[0][0]
        assert req.full_url == "https://openrouter.ai/api/v1/chat/completions"
        assert req.get_header("Authorization") == "Bearer sk-or-test-key"
        assert req.get_header("Content-type") == "application/json"

        body = json.loads(req.data.decode("utf-8"))
        assert body["model"] == "qwen/qwen3-coder:free"
        assert len(body["messages"]) == 2
        assert body["messages"][0]["role"] == "system"
        assert body["messages"][1]["role"] == "user"


def test_openrouter_adapter_error_resilience():
    """Verify OpenRouterAdapter wraps HTTP errors in informative RuntimeErrors."""
    adapter = OpenRouterAdapter(
        model="qwen/qwen3-coder:free",
        api_key="sk-or-invalid",
    )

    http_error = urllib.error.HTTPError(
        url="https://openrouter.ai/api/v1/chat/completions",
        code=401,
        msg="Unauthorized",
        hdrs={},
        fp=io.BytesIO(b'{"error": "Invalid API Key"}'),
    )

    with patch("urllib.request.urlopen", side_effect=http_error):
        with pytest.raises(RuntimeError) as exc_info:
            adapter.complete("Test prompt")
        assert "HTTP 401" in str(exc_info.value)


def test_ai_gateway_routing_and_fail_open():
    """Verify AIGateway routes to OpenRouter and fails open gracefully on error."""
    config = AIConfig(
        enabled=True,
        provider="openrouter",
        model="qwen/qwen3-coder:free",
        api_key="test-key",
        max_retries=0,
    )
    gateway = AIGateway(config=config)
    assert isinstance(gateway._provider, OpenRouterProvider)

    # When provider raises an error, gateway must fail open and return fallback
    with patch.object(gateway._provider, "complete", side_effect=RuntimeError("Connection refused")):
        fallback_msg = "Deterministic fallback content"
        res = gateway.complete("Test prompt", fallback=fallback_msg)
        assert res == fallback_msg


def test_enrich_findings_deterministic_mode(tmp_path: Path):
    """When enable_ai is False (--no-ai), deterministic remediation is returned immediately."""
    decisions = [
        Decision(
            concept_id="backend.idempotency",
            concept_name="Idempotency for Mutating Operations",
            status=DecisionStatus.MISSING,
            priority=Priority.HIGH,
            confidence=0.85,
            evidence=[],
            gaps=["No idempotency keys or deduplication observed"],
            recommendation="Require an Idempotency-Key header on mutating endpoints",
        )
    ]

    res = enrich_findings(
        decisions=decisions,
        target_root=tmp_path,
        enable_ai=False,
    )

    assert res.available is False
    assert res.provider == "deterministic"
    assert len(res.remediations) == 1
    assert "Idempotency" in res.remediations[0].concept_name
    assert res.remediations[0].ai_reasoning != ""
    assert res.remediations[0].recommended_solution != ""


def test_enrich_findings_cached_artifact_resolution(tmp_path: Path):
    """When API keys are absent, offline cached artifacts are loaded for demo safety."""
    cache_dir = tmp_path / "docs" / "audit"
    cache_dir.mkdir(parents=True)
    cache_file = cache_dir / "cached_qwen_enrichment.json"

    cached_content = {
        "available": True,
        "provider": "openrouter",
        "model": "qwen/qwen3-coder:free",
        "executive_summary": "Cached Qwen3-Coder analysis.",
        "remediations": [
            {
                "concept_id": "backend.idempotency",
                "concept_name": "Idempotency for Mutating Operations",
                "severity": "high",
                "status": "missing",
                "confidence": 0.92,
                "finding": "Missing request deduplication",
                "evidence": [],
                "why_it_matters": "Prevents phantom writes.",
                "architectural_impact": "Double charges under retries.",
                "ai_reasoning": "Qwen3-Coder verified absence of idempotency tokens.",
                "gemma_reasoning": "Qwen3-Coder verified absence of idempotency tokens.",
                "recommended_solution": "Use Redis SETNX.",
                "implementation_steps": ["Step 1", "Step 2"],
                "validation": "Send 2 concurrent requests with same key.",
                "diagram_before": "Client -> API -> Duplicate",
                "diagram_after": "Client -> Gatekeeper -> Unique",
            }
        ],
    }
    cache_file.write_text(json.dumps(cached_content), encoding="utf-8")

    decisions = [
        Decision(
            concept_id="backend.idempotency",
            concept_name="Idempotency for Mutating Operations",
            status=DecisionStatus.MISSING,
            priority=Priority.HIGH,
            confidence=0.85,
        )
    ]

    with patch.dict("os.environ", {}, clear=True):
        res = enrich_findings(
            decisions=decisions,
            target_root=tmp_path,
            enable_ai=True,
            output_dir=cache_dir,
        )

    assert res.available is True
    assert res.is_cached is True
    assert res.model == "qwen/qwen3-coder:free"
    assert "Cached Qwen3-Coder analysis" in res.executive_summary
    assert res.remediations[0].ai_reasoning == "Qwen3-Coder verified absence of idempotency tokens."


def test_render_remediation_markdown():
    """Verify 04-remediation.md markdown generator produces all required sections."""
    item = RemediationItem(
        concept_id="backend.idempotency",
        concept_name="Idempotency for Mutating Operations",
        severity="high",
        status="missing",
        confidence=0.92,
        finding="State-mutating endpoints lack idempotency key deduplication.",
        evidence=[{"file": "app/main.py", "line": 42, "snippet": "@app.post('/items')"}],
        why_it_matters="Network blips cause duplicate transactions.",
        architectural_impact="Race conditions and phantom writes.",
        ai_reasoning="Qwen3-Coder observed lack of Idempotency-Key validation.",
        recommended_solution="Introduce an IdempotencyMiddleware utilizing Redis SETNX.",
        implementation_steps=[
            "1. Intercept POST requests for Idempotency-Key",
            "2. Acquire Redis lock with TTL",
        ],
        validation="Run pytest sending two identical requests.",
        diagram_before="Client -> Handler -> Duplicate DB Record",
        diagram_after="Client -> Redis Gatekeeper -> At-Most-Once DB Write",
    )

    enrichment = AIEnrichmentResult(
        available=True,
        provider="openrouter",
        model="qwen/qwen3-coder:free",
        executive_summary="Solid baseline with high-priority gap in idempotency.",
        remediations=[item],
        is_cached=False,
    )

    md = render_remediation_markdown(enrichment, [], target_root="test_project")

    assert "# 04 — Architectural Remediation Guide" in md
    assert "qwen/qwen3-coder:free" in md
    assert "Live Inference via Openrouter" in md
    assert "Solid baseline with high-priority gap in idempotency." in md
    assert "### 1. [HIGH] Idempotency For Mutating Operations" in md
    assert "app/main.py:42" in md
    assert "Why It Matters" in md
    assert "Architectural Impact" in md
    assert "Architectural Reasoning (qwen/qwen3-coder:free)" in md
    assert "Qwen3-Coder observed lack of Idempotency-Key validation." in md
    assert "Recommended Solution" in md
    assert "BEFORE: Client -> Handler -> Duplicate DB Record" in md
    assert "AFTER:  Client -> Redis Gatekeeper -> At-Most-Once DB Write" in md
    assert "Validation Criteria" in md


def test_anthropic_provider_mocked_completion():
    config = AIConfig(
        enabled=True,
        provider="anthropic",
        api_key="sk-ant-test-key",
        model="claude-3-5-sonnet-latest",
        base_url="https://api.anthropic.com/v1",
        timeout_seconds=15.0,
    )
    provider = AnthropicProvider(config)
    assert provider.is_configured() is True

    fake_response = {
        "content": [{"type": "text", "text": "Anthropic reasoned analysis."}]
    }
    mock_resp = MagicMock()
    mock_resp.read.return_value = json.dumps(fake_response).encode("utf-8")
    mock_resp.__enter__.return_value = mock_resp

    with patch("urllib.request.urlopen", return_value=mock_resp) as mock_urlopen:
        res = provider.complete("Analyze system", system_prompt="You are an auditor")
        assert res == "Anthropic reasoned analysis."

        mock_urlopen.assert_called_once()
        req = mock_urlopen.call_args[0][0]
        assert req.full_url == "https://api.anthropic.com/v1/messages"
        assert req.get_header("X-api-key") == "sk-ant-test-key"
        assert req.get_header("Anthropic-version") == "2023-06-01"
        body = json.loads(req.data.decode("utf-8"))
        assert body["model"] == "claude-3-5-sonnet-latest"
        assert body["system"] == "You are an auditor"
        assert body["messages"][0]["content"] == "Analyze system"


def test_anthropic_provider_error_handling():
    config = AIConfig(
        enabled=True,
        provider="anthropic",
        api_key="sk-ant-test-key",
        max_retries=1,
    )
    gateway = AIGateway(config=config)
    assert isinstance(gateway._provider, AnthropicProvider)

    http_err = urllib.error.HTTPError(
        url="https://api.anthropic.com/v1/messages",
        code=500,
        msg="Internal Server Error",
        hdrs={},
        fp=io.BytesIO(b'{"error": "Server error"}'),
    )
    with patch("urllib.request.urlopen", side_effect=http_err):
        fallback_msg = "Safe fallback output"
        res = gateway.complete("Test prompt", fallback=fallback_msg)
        assert res == fallback_msg


def test_ollama_provider_mocked_completion():
    config = AIConfig(
        enabled=True,
        provider="ollama",
        model="qwen2.5-coder:7b",
        base_url="http://localhost:11434",
        timeout_seconds=20.0,
    )
    provider = OllamaProvider(config)
    assert provider.is_configured() is True

    fake_response = {"response": "Local Ollama analysis output."}
    mock_resp = MagicMock()
    mock_resp.read.return_value = json.dumps(fake_response).encode("utf-8")
    mock_resp.__enter__.return_value = mock_resp

    with patch("urllib.request.urlopen", return_value=mock_resp) as mock_urlopen:
        res = provider.complete("Check caching", system_prompt="System instructions")
        assert res == "Local Ollama analysis output."

        req = mock_urlopen.call_args[0][0]
        assert req.full_url == "http://localhost:11434/api/generate"
        body = json.loads(req.data.decode("utf-8"))
        assert body["model"] == "qwen2.5-coder:7b"
        assert body["prompt"] == "Check caching"
        assert body["system"] == "System instructions"
        assert body["stream"] is False


def test_openai_compatible_provider_mocked_completion():
    config = AIConfig(
        enabled=True,
        provider="openai-compatible",
        api_key="sk-openai-key",
        model="gpt-4o-mini",
        base_url="https://api.openai.com/v1",
    )
    provider = OpenAICompatibleProvider(config)
    assert provider.is_configured() is True

    fake_response = {
        "choices": [{"message": {"role": "assistant", "content": "OpenAI reasoned answer."}}]
    }
    mock_resp = MagicMock()
    mock_resp.read.return_value = json.dumps(fake_response).encode("utf-8")
    mock_resp.__enter__.return_value = mock_resp

    with patch("urllib.request.urlopen", return_value=mock_resp) as mock_urlopen:
        res = provider.complete("Analyze timeouts", system_prompt="System instructions")
        assert res == "OpenAI reasoned answer."

        req = mock_urlopen.call_args[0][0]
        assert req.full_url == "https://api.openai.com/v1/chat/completions"
        assert req.get_header("Authorization") == "Bearer sk-openai-key"
        body = json.loads(req.data.decode("utf-8"))
        assert body["model"] == "gpt-4o-mini"
        assert body["messages"][0]["role"] == "system"
        assert body["messages"][1]["role"] == "user"


def test_google_genai_provider_mocked_completion():
    config = AIConfig(
        enabled=True,
        provider="google-genai",
        api_key="test-gemini-key",
        model="gemini-2.5-flash",
    )
    provider = GoogleGenAIProvider(config)
    assert provider.is_configured() is True

    mock_client = MagicMock()
    mock_resp = MagicMock()
    mock_resp.text = "Gemma 4 / Gemini analysis text."
    mock_client.models.generate_content.return_value = mock_resp

    with patch.dict("sys.modules", {"google": MagicMock(), "google.genai": MagicMock(), "google.genai.types": MagicMock()}):
        import google.genai as mock_genai
        mock_genai.Client.return_value = mock_client
        res = provider.complete("Evaluate retries", system_prompt="Auditor instructions")
        assert res == "Gemma 4 / Gemini analysis text."


def test_gemma_adapter_mocked():
    adapter = GemmaAdapter(model="gemini-2.5-flash", api_key="test-api-key")
    assert adapter.is_configured() is True

    mock_client = MagicMock()
    mock_response = MagicMock()
    mock_response.text = "GemmaAdapter reasoned output."
    mock_client.models.generate_content.return_value = mock_response

    with patch.dict("sys.modules", {"google": MagicMock(), "google.genai": MagicMock(), "google.genai.types": MagicMock()}):
        import google.genai as mock_genai
        mock_genai.Client.return_value = mock_client
        res = adapter.complete("Analyze connection pool", system_prompt="Auditor prompt")
        assert res == "GemmaAdapter reasoned output."


def test_none_provider_behavior():
    config = AIConfig(enabled=False, provider="none")
    provider = NoneProvider(config)
    assert provider.complete("Any prompt") == ""
    assert provider.generate_reasoning("Any prompt") == ""


def test_ai_gateway_provider_selection_all_types():
    providers = [
        ("openrouter", OpenRouterProvider),
        ("gemini", GoogleGenAIProvider),
        ("gemma", GoogleGenAIProvider),
        ("google-genai", GoogleGenAIProvider),
        ("google_genai", GoogleGenAIProvider),
        ("ollama", OllamaProvider),
        ("openai", OpenAICompatibleProvider),
        ("groq", OpenAICompatibleProvider),
        ("mistral", OpenAICompatibleProvider),
        ("openai-compatible", OpenAICompatibleProvider),
        ("anthropic", AnthropicProvider),
        ("none", NoneProvider),
    ]
    for name, expected_cls in providers:
        cfg = AIConfig(enabled=True, provider=name, api_key="key", base_url="http://test")
        gw = AIGateway(config=cfg)
        assert isinstance(gw._provider, expected_cls), f"Provider {name} did not map to {expected_cls}"


def test_ai_gateway_retry_and_telemetry():
    telemetry = AuditTelemetry(run_id="test_run")
    config = AIConfig(
        enabled=True,
        provider="openrouter",
        api_key="key",
        max_retries=2,
    )
    gateway = AIGateway(config=config, telemetry=telemetry)

    # 1. Test retry that succeeds on 3rd attempt
    mock_provider = MagicMock()
    mock_provider.complete.side_effect = [RuntimeError("Attempt 1 fail"), RuntimeError("Attempt 2 fail"), "Success 3"]
    gateway._provider = mock_provider

    res = gateway.complete("Test prompt", fallback="fallback")
    assert res == "Success 3"
    assert mock_provider.complete.call_count == 3

    # 2. Test retry that exhausts all attempts and fails open
    mock_fail_provider = MagicMock()
    mock_fail_provider.complete.side_effect = RuntimeError("Permanent failure")
    gateway._provider = mock_fail_provider

    fallback_result = gateway.complete("Test prompt", fallback="Exhausted fallback")
    assert fallback_result == "Exhausted fallback"
    assert telemetry.ai_failures == 1


def test_grounded_finding_and_context_building(tmp_path: Path):
    d1 = Decision(
        concept_id="foundation.caching",
        concept_name="caching",
        status=DecisionStatus.IMPLEMENTED,
        confidence=0.95,
        priority=Priority.HIGH,
        evidence=[Evidence(file="cache.py", line=10, snippet="redis.Redis()", note="Redis client")],
    )
    d2 = Decision(
        concept_id="resilience.circuit-breaker",
        concept_name="circuit-breaker",
        status=DecisionStatus.MISSING,
        confidence=0.90,
        priority=Priority.CRITICAL,
        gaps=["No circuit breaker on external HTTP calls"],
        recommendation="Add pybreaker",
    )
    d3 = Decision(
        concept_id="resilience.retries",
        concept_name="retries",
        status=DecisionStatus.MISCONFIGURED,
        confidence=0.88,
        priority=Priority.HIGH,
        misconfiguration="No exponential backoff with jitter",
        gaps=["Fixed delay 1s"],
        recommendation="Use tenacity exponential backoff",
        evidence=[Evidence(file="client.py", line=45, snippet="requests.get()")],
    )

    context = GroundedContext.build(
        decisions=[d1, d2, d3],
        target_root=tmp_path,
        character_budget=10000,
        focus_status=(DecisionStatus.MISSING, DecisionStatus.MISCONFIGURED),
    )

    assert context.total_decisions == 3
    assert context.implemented_count == 1
    assert context.missing_count == 1
    assert context.misconfigured_count == 1

    # Only missing and misconfigured should be in findings
    assert len(context.findings) == 2
    concept_ids = [f.concept_id for f in context.findings]
    assert "foundation.caching" not in concept_ids
    assert "resilience.circuit-breaker" in concept_ids
    assert "resilience.retries" in concept_ids

    # MISCONFIGURED takes precedence over MISSING in GroundedContext sorting
    assert context.findings[0].concept_id == "resilience.retries"
    assert context.findings[0].status == "misconfigured"
    assert context.findings[1].concept_id == "resilience.circuit-breaker"
    assert context.findings[1].status == "missing"

    # Formatted prompt
    formatted = context.format_for_prompt()
    assert "Target System:" in formatted
    assert "resilience.circuit-breaker" in formatted
    assert "resilience.retries" in formatted


def test_grounded_context_token_budget_trimming(tmp_path: Path):
    many_decisions = []
    for i in range(40):
        many_decisions.append(
            Decision(
                concept_id=f"concept.{i}",
                concept_name=f"Concept {i}",
                status=DecisionStatus.MISSING if i % 2 == 0 else DecisionStatus.MISCONFIGURED,
                confidence=0.8,
                priority=Priority.CRITICAL if i < 5 else Priority.MEDIUM,
                gaps=[f"Gap description number {i} with substantial detailed text explaining why it is an architectural gap"],
                recommendation=f"Detailed recommendation for concept {i} explaining exactly how to fix the issue in code",
            )
        )

    # With a small character budget, findings must be bounded
    budget = 1500
    context = GroundedContext.build(
        decisions=many_decisions,
        target_root=tmp_path,
        character_budget=budget,
    )
    formatted = context.format_for_prompt()
    assert len(formatted) <= budget + 500  # Within bounded range
    assert len(context.findings) < 40  # Trimmed to respect budget
    assert context.findings[0].status == "misconfigured"


def test_research_agent_disabled_and_mocked():
    # 1. Disabled gateway config
    disabled_config = AIConfig(enabled=False, provider="none")
    agent = ResearchAgent(config=disabled_config)
    report = agent.research([], target_root=".")
    assert report["enabled"] is False
    assert report["origin"] == "none"
    assert "unavailable" in report["note"].lower()

    # 2. Active gateway with mocked completion
    active_config = AIConfig(enabled=True, provider="openrouter", api_key="test-key")
    agent_active = ResearchAgent(config=active_config)

    fake_context_data = {
        "context": {
            "foundation.caching": {
                "peer_patterns": ["Redis Sentinel cluster"],
                "literature_findings": ["Two-tier cache invalidation"],
                "expected_implementation": ["Cache-Aside with TTL"],
            }
        }
    }
    with patch.object(agent_active.gateway, "complete", return_value=json.dumps(fake_context_data)):
        decisions = [
            Decision(
                concept_id="foundation.caching",
                concept_name="caching",
                status=DecisionStatus.MISSING,
                confidence=0.85,
                priority=Priority.HIGH,
            )
        ]
        res = agent_active.research(decisions, target_root=".")
        assert res["enabled"] is True
        assert res["origin"] == "model_prior_knowledge"
        assert "foundation.caching" in res["context"]
        assert "Redis Sentinel cluster" in res["context"]["foundation.caching"]["peer_patterns"]


def test_system_design_explainer_fallback_and_completion():
    decision = Decision(
        concept_id="resilience.circuit-breaker",
        concept_name="Circuit Breaker Pattern",
        status=DecisionStatus.MISSING,
        confidence=0.92,
        priority=Priority.CRITICAL,
        recommendation="Wrap HTTP client with pybreaker",
        gaps=["No circuit breaker observed on external payments"],
    )

    # 1. Fallback when AI unavailable
    explainer_disabled = SystemDesignExplainer(config=AIConfig(enabled=False, provider="none"))
    explanation = explainer_disabled.explain_finding(decision)
    assert "Circuit Breaker Pattern" in explanation
    assert "pybreaker" in explanation
    assert "No circuit breaker observed" in explanation

    summary = explainer_disabled.generate_executive_summary([decision])
    assert "evaluated 1 architectural concepts" in summary
    assert "1 missing" in summary

    # 2. Configured with mocked gateway
    explainer_active = SystemDesignExplainer(config=AIConfig(enabled=True, provider="openrouter", api_key="key"))
    with patch.object(explainer_active.gateway, "complete", return_value="Detailed architectural reasoning."):
        active_explanation = explainer_active.explain_finding(decision)
        assert active_explanation == "Detailed architectural reasoning."


def test_full_audit_pipeline_ai_integration(tmp_path: Path):
    target = Path("tests/fixtures/go_project")
    out_dir = tmp_path / "ai_audit_out"

    fake_ai_output = json.dumps({
        "executive_summary": "E2E AI verified architecture summary.",
        "remediations": [
            {
                "concept_id": "foundation.caching",
                "concept_name": "Caching",
                "severity": "high",
                "status": "missing",
                "confidence": 0.9,
                "finding": "Missing caching layer in Go service",
                "evidence": [],
                "why_it_matters": "Latency reduction",
                "architectural_impact": "Direct DB overload",
                "ai_reasoning": "Go service issues direct SQL queries without Redis.",
                "gemma_reasoning": "Go service issues direct SQL queries without Redis.",
                "recommended_solution": "Introduce go-redis caching layer.",
                "implementation_steps": ["1. Import go-redis", "2. Cache user profile"],
                "validation": "Verify redis GET/SET calls in test.",
                "diagram_before": "Client -> DB",
                "diagram_after": "Client -> Redis -> DB",
            }
        ]
    })

    mock_ai_config = AIConfig(
        enabled=True,
        provider="openrouter",
        model="qwen/qwen3-coder:free",
        api_key="mock-key-for-test",
    )

    with patch("sdat.ai.gateway.AIGateway.complete", return_value=fake_ai_output):
        result = run_audit_pipeline(
            target_root=target,
            output_dir=out_dir,
            project_type="backend",
            max_workers=2,
            enable_cache=False,
            enable_ai=True,
            ai_model="qwen/qwen3-coder:free",
            ai_config=mock_ai_config,
        )

        assert result.total_decisions > 0
        assert result.ai_enrichment is not None
        assert result.ai_enrichment.available is True
        assert "E2E AI verified architecture summary" in result.ai_enrichment.executive_summary
        assert result.remediation_path is not None
        assert Path(result.remediation_path).exists()

        # Verify 04-remediation.md has content
        rem_content = Path(result.remediation_path).read_text(encoding="utf-8")
        assert "# 04 — Architectural Remediation Guide" in rem_content

        # Verify executive summary banner in 01-inventory.md
        inv_content = Path(result.inventory_path).read_text(encoding="utf-8")
        assert "AI Architectural Summary" in inv_content
        assert "E2E AI verified architecture summary" in inv_content

        # Verify deterministic findings remain intact and are not overridden by AI
        caching_decisions = [d for d in result.decisions if d.concept_id == "foundation.caching"]
        if caching_decisions:
            assert caching_decisions[0].status == DecisionStatus.MISSING


def test_full_audit_pipeline_missing_credentials_fallback(tmp_path: Path):
    """When credentials are not configured, pipeline triggers deterministic fallback without crashing."""
    import os

    target = Path("tests/fixtures/go_project")
    out_dir = tmp_path / "ai_fallback_out"

    # Strip provider credentials from test environment
    env_without_keys = {
        k: v for k, v in os.environ.items()
        if not any(token in k.upper() for token in ("OPENROUTER", "GEMINI", "ANTHROPIC", "OPENAI"))
    }

    with patch.dict(os.environ, env_without_keys, clear=True):
        result = run_audit_pipeline(
            target_root=target,
            output_dir=out_dir,
            project_type="backend",
            max_workers=2,
            enable_cache=False,
            enable_ai=True,
            ai_model="qwen/qwen3-coder:free",
        )

        assert result.total_decisions > 0
        assert result.ai_enrichment is not None
        assert result.ai_enrichment.available is False
        assert result.ai_enrichment.provider == "deterministic_fallback"
        assert result.ai_enrichment.error is not None
        assert "disabled, unsupported, or missing credentials" in result.ai_enrichment.error
        # Deterministic remediation is still generated
        assert len(result.ai_enrichment.remediations) > 0
        assert result.remediation_path is not None
        assert Path(result.remediation_path).exists()

