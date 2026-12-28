"""Opt-in real provider tests. Nothing here seeds a company or report URL."""
import os

import pytest


@pytest.mark.live
@pytest.mark.parametrize("query,year", [
    ("RR Kabel 2022 annual report", 2022),
    ("Microsoft 2024 annual report", 2024),
    ("Apple 2024 annual report", 2024),
])
async def test_live_discovery(query, year):
    if os.getenv("IDF_RUN_LIVE_TESTS") != "1":
        pytest.skip("Set IDF_RUN_LIVE_TESTS=1 to spend real provider credits.")
    from src.config.settings import Settings
    from src.agent.factory import build_agent
    from src.memory.catalogue import MemoryCatalogue

    settings = Settings()
    if not settings.exa_api_key:
        pytest.skip("EXA_API_KEY is required for live discovery; fixture checks are separate.")
    catalog = MemoryCatalogue()
    agent = build_agent(settings, catalog)
    result = await agent.run(query)
    assert result.status == "completed", result.model_dump(mode="json")
    assert result.report.period_end_year == year
    assert result.report.evidence and result.report.sha256
    if query.startswith("RR Kabel"):
        assert result.report.period.replace("–", "-").replace("—", "-") == "FY 2021-2022"
        assert result.report.pdf_url == "https://www.rrkabel.com/wp-content/uploads/2024/04/RR-Kabel-Annual-Report-2021-2022_final.pdf"
    followup = await agent.run(query)
    assert followup.cache_hit
    assert followup.provider_usage["exa"] == 0
    assert followup.report.id == result.report.id
    for obj in (getattr(agent, "search", None), getattr(agent, "groq", None), getattr(agent, "verifier", None)):
        if obj and hasattr(obj, "close"):
            await obj.close()

