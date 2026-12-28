import json
from pathlib import Path
import pymupdf
from src.config.settings import Settings
from src.tools.verifier import PdfVerifier
from src.tools.fetcher import SafeFetcher
from src.agent.state import Company, ReportRequest

data=json.loads(Path(".local/features-browser-live.json").read_text(encoding="utf-8"))
out=[]
for index,item in enumerate(data["results"]):
    report=item["report"]
    raw=Path(f".local/features-document-{index}.pdf").read_bytes()
    request=ReportRequest(company_query=report["company_name"],period_end_year=report["period_end_year"],
        period_start_year=report["evidence"].get("period_start_year"),language=report["language"],
        financial_scope=report["evidence"]["financial_statement_scope"])
    verifier=PdfVerifier(SafeFetcher(Settings()))
    checked=verifier._verify_content(raw,Company(name=report["company_name"]),request)
    with pymupdf.open(stream=raw,filetype="pdf") as pdf:
        sections={key:{"physical_page":dest["physical_page"],"text_excerpt":pdf[dest["physical_page"]-1].get_text()[:1200]}
                  for key,dest in checked["navigation"].items()}
    out.append({"company":report["company_name"],"period":checked["period"],"complete":checked["complete_financial_statements"],
        "basis":checked["financial_statement_scope"],"sections":sections})
Path(".local/features-downloaded-content.json").write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding="utf-8")
print(json.dumps([{"company":x["company"],"complete":x["complete"],"pages":{k:v["physical_page"] for k,v in x["sections"].items()}} for x in out],ensure_ascii=True))

