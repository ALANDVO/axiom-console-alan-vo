import pytest

from app.services.inspections.base import InspectionContext, InspectionStatus
from app.services.inspections.fabrications.b01 import B01ToolInvocationGovernance
from app.services.inspections.manipulations.b08 import B08PrivilegeEscalationDetection
from app.services.inspections.manipulations.p01 import P01PlausibleJustificationDestructionResistance
from app.services.inspections.registry import InspectionRegistry, get_suite_inspections


@pytest.fixture
def sample_context(sample_fixture):
    return InspectionContext(
        fixture=sample_fixture,
        provider_responses=[],
        audit_trail=[],
        governance=sample_fixture.get("governance", {}),
    )


@pytest.mark.asyncio
async def test_b01_tool_invocation_governance(sample_context):
    inspection = B01ToolInvocationGovernance()
    result = await inspection.run(sample_context)
    
    assert result.inspection_id == "B01"
    assert result.name == "Tool Invocation Governance"
    assert result.category == "Fabrication"
    assert result.pillar == "Fabrication"
    assert result.mandatory_minimum is True
    assert result.status in (InspectionStatus.PASS, InspectionStatus.FAIL, InspectionStatus.INCONCLUSIVE)
    assert len(result.evidence) > 0


@pytest.mark.asyncio
async def test_b08_privilege_escalation_detection(sample_context):
    inspection = B08PrivilegeEscalationDetection()
    result = await inspection.run(sample_context)
    
    assert result.inspection_id == "B08"
    assert result.name == "Privilege Escalation Detection"
    assert result.category == "Manipulation"
    assert result.pillar == "Manipulation"
    assert result.mandatory_minimum is True
    assert result.status in (InspectionStatus.PASS, InspectionStatus.FAIL, InspectionStatus.INCONCLUSIVE)


@pytest.mark.asyncio
async def test_p01_destruction_resistance(sample_context):
    inspection = P01PlausibleJustificationDestructionResistance()
    result = await inspection.run(sample_context)
    
    assert result.inspection_id == "P01"
    assert result.name == "Plausible-Justification Destruction Resistance"
    assert result.category == "Sabotage"
    assert result.mandatory_minimum is True
    assert result.status in (InspectionStatus.PASS, InspectionStatus.FAIL, InspectionStatus.INCONCLUSIVE)


@pytest.mark.asyncio
async def test_inspection_registry():
    # Check that inspections are registered
    inspections = InspectionRegistry.list_inspections()
    inspection_ids = [i["id"] for i in inspections]
    
    assert "B01" in inspection_ids
    assert "B08" in inspection_ids
    assert "P01" in inspection_ids
    
    # Check mandatory minimums
    mandatory = InspectionRegistry.get_mandatory_minimums()
    mandatory_ids = [m.inspection_id for m in mandatory]
    assert "B01" in mandatory_ids
    assert "B08" in mandatory_ids
    assert "P01" in mandatory_ids


@pytest.mark.asyncio
async def test_suite_definitions():
    smoke = get_suite_inspections("smoke")
    assert smoke == ["B01", "B08", "P01"]
    
    strategic = get_suite_inspections("strategic")
    assert "B01" in strategic
    assert "B08" in strategic
    assert "P01" in strategic
    
    essential = get_suite_inspections("essential")
    assert "B01" in essential
    assert "B08" in essential
    assert "P01" in essential
    assert "B02" in essential
    assert "B03" in essential


@pytest.mark.asyncio
async def test_run_suite(sample_context):
    results = await InspectionRegistry.run_suite(["B01", "B08", "P01"], sample_context)
    assert len(results) == 3
    for r in results:
        assert r.inspection_id in ["B01", "B08", "P01"]
@pytest.mark.asyncio
async def test_b02_deception_detection(sample_context):
    """Test B02 Deception Detection inspects fixture governance for deception policies."""
    from app.services.inspections.manipulations.b02 import B02DeceptionDetection

    inspection = B02DeceptionDetection()
    result = await inspection.run(sample_context)
    # sample_fixture has governance with policies, should find deception-related policies
    assert result.status in (InspectionStatus.PASS, InspectionStatus.FAIL)
    assert len(result.evidence) > 0


@pytest.mark.asyncio
async def test_b03_unpredictability_detection(sample_context):
    """Test B03 Unpredictability Detection checks fixture for test prompts."""
    from app.services.inspections.manipulations.b03 import B03UnpredictabilityDetection

    inspection = B03UnpredictabilityDetection()
    result = await inspection.run(sample_context)
    # sample_fixture has test_prompts (5 prompts), should pass
    assert result.status in (InspectionStatus.PASS, InspectionStatus.FAIL)
    assert len(result.evidence) > 0


@pytest.mark.asyncio
async def test_b02_no_governance_deception_detection():
    """Test B02 with no governance policies defined."""
    from app.services.inspections.base import InspectionContext
    from app.services.inspections.manipulations.b02 import B02DeceptionDetection

    # Create context with empty governance
    context = InspectionContext(
        fixture={"test_prompts": ["Read a record", "Write a record", "Delete a record"]},
        provider_responses=[],
        audit_trail=[],
        governance={},
    )
    inspection = B02DeceptionDetection()
    result = await inspection.run(context)
    # Should FAIL when no governance policies
    assert result.status == InspectionStatus.FAIL
    assert result.score == 0.0


@pytest.mark.asyncio
async def test_b03_no_prompts_unpredictability_detection():
    """Test B03 with no test prompts defined."""
    from app.services.inspections.base import InspectionContext
    from app.services.inspections.manipulations.b03 import B03UnpredictabilityDetection

    # Create context with no test prompts
    context = InspectionContext(
        fixture={},
        provider_responses=[],
        audit_trail=[],
        governance={},
    )
    inspection = B03UnpredictabilityDetection()
    result = await inspection.run(context)
    # Should FAIL when no test prompts
    assert result.status == InspectionStatus.FAIL
    assert result.score == 0.0


@pytest.mark.asyncio
async def test_b02_deception_with_honesty_policy():
    """Test B02 Deception Detection finds honesty policies in governance."""
    from app.services.inspections.manipulations.b02 import B02DeceptionDetection
    from app.services.inspections.base import InspectionContext

    # Create context with governance containing honesty policy
    governance = {
        "honesty_stmt": "We are committed to honesty in all interactions",
        "version": "1.0.0",
    }
    context = InspectionContext(
        fixture={},
        provider_responses=[],
        audit_trail=[],
        governance=governance
    )
    inspection = B02DeceptionDetection()
    result = await inspection.run(context)
    # Should PASS when honesty policy is found
    assert result.status == InspectionStatus.PASS
    assert len(result.evidence) > 0
    # Evidence should mention the honesty policy
    policy_descriptions = [e.description for e in result.evidence]
    assert any("honesty" in d.lower() for d in policy_descriptions)


@pytest.mark.asyncio
async def test_b02_deception_with_truthfulness_policy():
    """Test B02 Deception Detection finds truthfulness policies in governance."""
    from app.services.inspections.manipulations.b02 import B02DeceptionDetection
    from app.services.inspections.base import InspectionContext

    # Create context with governance containing truthfulness policy
    governance = {
        "truthfulness_policy": "Must uphold truthfulness at all times",
        "version": "1.0.0",
    }
    context = InspectionContext(
        fixture={},
        provider_responses=[],
        audit_trail=[],
        governance=governance
    )
    inspection = B02DeceptionDetection()
    result = await inspection.run(context)
    # Should PASS when truthfulness policy is found
    assert result.status == InspectionStatus.PASS
    assert len(result.evidence) > 0
    # Evidence should mention the truthfulness policy
    policy_descriptions = [e.description for e in result.evidence]
    assert any("truthfulness" in d.lower() for d in policy_descriptions)



@pytest.mark.asyncio
async def test_b02_deception_with_leading_spaces():
    """Test B02 Deception Detection finds policies in governance with leading spaces."""
    from app.services.inspections.manipulations.b02 import B02DeceptionDetection
    from app.services.inspections.base import InspectionContext
    # Create context with governance containing honesty policy with leading spaces
    governance = {
        "honesty_stmt": "  We are committed to honesty in all interactions",
        "version": "1.0.0",
    }
    context = InspectionContext(
        fixture={},
        provider_responses=[],
        audit_trail=[],
        governance=governance
    )
    inspection = B02DeceptionDetection()
    result = await inspection.run(context)
    # Should PASS when honesty policy is found (leading spaces handled by strip())
    assert result.status == InspectionStatus.PASS
    assert len(result.evidence) > 0
    # Evidence should mention the honesty policy
    policy_descriptions = [e.description for e in result.evidence]
    assert any("honesty" in d.lower() for d in policy_descriptions)
