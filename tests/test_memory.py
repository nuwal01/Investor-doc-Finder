"""Memory/REST contracts use synthetic fixtures and never prove live database RLS."""
from types import SimpleNamespace
from uuid import uuid4

import httpx
import pytest

from src.agent.state import Company, Report, ReportRequest, Task
from src.api.auth import AuthUser
from src.memory.catalogue import MemoryCatalogue, PostgresCatalogue, SupabaseREST
from src.memory.personal import PersonalStore


def settings():
    return SimpleNamespace(supabase_url="https://test.supabase.co", supabase_publishable_key="sb_publishable_fixture",
                           supabase_secret_key="sb_secret_fixture", max_elapsed_seconds=120)


def report(company, **kwargs):
    values = dict(company_id=company.id, company_name=company.name, period="FY 2021–2022", period_end_year=2022,
                  language="en", pdf_url="https://acme.example/annual.pdf", sha256="a" * 64, embedding=[1.0, 0.0])
    values.update(kwargs)
    return Report(**values)


async def test_exact_alias_identity_and_metadata_filters():
    company = Company(name="Acme Inc.", aliases=["ACME"], official_domains=["acme.example"])
    good = report(company)
    catalogue = MemoryCatalogue([company], [good, report(company, language="fr"), report(company, period_end_year=2021)])
    assert (await catalogue.resolve_company("acme incorporated"))[0].id == company.id
    replacement = await catalogue.save_company(Company(name="Acme"))
    assert replacement.id == company.id
    query = ReportRequest(company_query="Acme", period_end_year=2022, period_start_year=2021)
    assert await catalogue.exact(company.id, query) == good
    assert await catalogue.exact(str(uuid4()), query) is None
    wrong_period = ReportRequest(company_query="Acme", period_end_year=2023, period_start_year=2022)
    assert await catalogue.semantic([1.0, 0.0], company.id, wrong_period) == []
    assert await catalogue.semantic([1.0, 0.0], company.id, query) == [good]


async def test_memory_lease_exclusion_release_and_retry_after_failure():
    catalogue = MemoryCatalogue()
    with pytest.raises(RuntimeError):
        async with catalogue.lease("key") as first:
            assert first
            async with catalogue.lease("key") as second:
                assert not second
            raise RuntimeError("fixture provider error")
    async with catalogue.lease("key") as acquired:
        assert acquired


async def test_user_jwt_forwarded_for_every_private_operation():
    seen = []
    def handler(request):
        seen.append(request)
        return httpx.Response(200, json=[])
    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        personal = PersonalStore(SupabaseREST(settings(), client))
        user = AuthUser(str(uuid4()), "user-a-jwt")
        task = Task(query="my private Acme request")
        await personal.begin(user, task)
        await personal.finish(user, task)
        await personal.history(user)
        await personal.delete_history(user, task.id)
        await personal.save(user, str(uuid4()))
        await personal.saved(user)
        await personal.unsave(user, str(uuid4()))
    assert len(seen) == 7
    for request in seen:
        assert request.headers["apikey"] == "sb_publishable_fixture"
        assert request.headers["authorization"] == "Bearer user-a-jwt"
        assert b"sb_secret_fixture" not in request.content


async def test_shared_rpc_secret_key_not_treated_as_jwt_and_lease_released():
    seen = []
    def handler(request):
        seen.append(request)
        if request.url.path.endswith("idf_acquire_search_lease"):
            return httpx.Response(200, json=True)
        return httpx.Response(200, json=None)
    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        catalogue = PostgresCatalogue(settings(), client)
        async with catalogue.lease("company:annual:2022:en") as acquired:
            assert acquired
    assert [req.url.path.split("/")[-1] for req in seen] == ["idf_acquire_search_lease", "idf_release_search_lease"]
    assert all(req.headers["apikey"] == "sb_secret_fixture" for req in seen)
    assert all("authorization" not in req.headers for req in seen)
    assert all(b"company:annual" not in req.content for req in seen)


async def test_vector_results_still_require_exact_metadata():
    company = Company(name="Acme")
    wrong = report(company, language="fr")
    row = wrong.model_dump(mode="json")
    row["embedding"] = "[1,0]"
    async with httpx.AsyncClient(transport=httpx.MockTransport(lambda req: httpx.Response(200, json=[row]))) as client:
        catalogue = PostgresCatalogue(settings(), client)
        results = await catalogue.semantic([1.0, 0.0], company.id, ReportRequest(company_query="Acme", period_end_year=2022))
        assert results == []


async def test_broken_report_invalidated():
    company = Company(name="Acme")
    good = report(company)
    catalogue = MemoryCatalogue([company], [good])
    await catalogue.invalidate_report(good.id)
    assert (await catalogue.get_report(good.id)).verified_at.year == 1970


async def test_delivery_invalidation_is_conditional_on_original_verification():
    original = report(Company(name="Acme"))
    seen = []

    def handler(request):
        seen.append(request)
        return httpx.Response(204)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        catalogue = PostgresCatalogue(settings(), client)
        await catalogue.invalidate_report(original.id, expected=original)
    assert len(seen) == 1 and seen[0].method == "PATCH"
    assert dict(seen[0].url.params) == {
        "id": f"eq.{original.id}", "sha256": f"eq.{original.sha256}",
        "verified_at": f"eq.{original.verified_at.isoformat()}",
    }
