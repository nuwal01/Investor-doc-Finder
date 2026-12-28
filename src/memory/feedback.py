"""Owner-token feedback access; privileged durable jobs are server-only."""
from src.tools.report_evidence import EVIDENCE_SCHEMA_VERSION


def fingerprint(report):
    return f"{report.sha256}:{report.evidence.get('verification_version', 'legacy')}:{EVIDENCE_SCHEMA_VERSION}"


class FeedbackStore:
    def __init__(self, rest):
        self.rest = rest

    async def submit(self, user, report_id, category, comment):
        return await self.rest.request('POST', 'rpc/idf_submit_report_issue', token=user.token,
            data={'target_report': report_id, 'issue_category': category, 'issue_comment': comment})

    async def own(self, user, report_id):
        return await self.rest.request('GET', 'idf_report_issues', token=user.token, params={
            'select': 'id,report_id,category,comment,created_at,review_status',
            'report_id': f'eq.{report_id}', 'user_id': f'eq.{user.id}',
            'order': 'created_at.desc', 'limit': '50'})

    async def enqueue(self, report):
        await self.rest.request('POST', 'idf_revalidation_jobs',
            params={'on_conflict': 'report_id,fingerprint'},
            data={'report_id': report.id, 'fingerprint': fingerprint(report)},
            prefer='resolution=ignore-duplicates')

    async def claim(self, worker):
        rows = await self.rest.request('POST', 'rpc/idf_claim_revalidation', data={'worker': worker})
        return rows[0] if rows else None

    async def finish(self, job, worker, outcome, explanation):
        return await self.rest.request('POST', 'rpc/idf_finish_revalidation', data={
            'job': job['id'], 'worker': worker, 'outcome': outcome, 'explanation': explanation[:1000]})

    async def company(self, company_id):
        from src.agent.state import Company
        rows = await self.rest.request('GET', 'idf_companies', params={'id': f'eq.{company_id}', 'limit': '1'})
        return Company.model_validate({key: rows[0][key] for key in Company.model_fields}) if rows else None

    async def replace_evidence(self, original, updated):
        rows = await self.rest.request('PATCH', 'idf_reports', params={
            'id': f'eq.{original.id}', 'sha256': f'eq.{original.sha256}',
            'verified_at': f'eq.{original.verified_at.isoformat()}'},
            data=updated, prefer='return=representation')
        return bool(rows)
