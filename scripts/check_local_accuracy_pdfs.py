import json
from pathlib import Path
from src.agent.state import Company, ReportRequest
from src.config.settings import Settings
from src.tools.fetcher import SafeFetcher
from src.tools.verifier import PdfVerifier

names = ["Tullow Oil", "Hermès International", "Hikma", "Krishana Phoschem Limited"]
for i, name in enumerate(names):
    path = Path(".local/krishana-discovered.pdf" if i == 3 else f".local/source-{i}-0.pdf")
    try:
        evidence = PdfVerifier(SafeFetcher(Settings()))._verify_content(path.read_bytes(), Company(name=name),
            ReportRequest(company_query=name, period_end_year=2024 if i in {0, 3} else 2022))
        print(json.dumps({"index": i, "period": evidence["period"], "sections": evidence["financial_sections"]}, ensure_ascii=True))
    except Exception as exc:
        print(json.dumps({"index": i, "error": str(exc)}, ensure_ascii=True))
