"""Live PDF-tool probe; verifies an explicitly supplied URL, never claims discovery."""
import argparse
import asyncio
import json

from src.agent.state import Company, ReportRequest
from src.config.settings import Settings
from src.tools.fetcher import SafeFetcher
from src.tools.verifier import PdfVerifier


async def main(args):
    fetcher = SafeFetcher(Settings())
    try:
        result = await PdfVerifier(fetcher).verify(
            args.url, Company(name=args.company, official_domains=[args.domain]),
            ReportRequest(company_query=args.company, period_end_year=args.year),
        )
        print(json.dumps({"check": "live PDF verification only; discovery was not tested", "url": result.url,
                          "period": result.period, "language": result.language, "sha256": result.sha256,
                          "bytes": len(result.content)}, indent=2))
    finally:
        await fetcher.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url")
    parser.add_argument("--company", required=True)
    parser.add_argument("--domain", required=True)
    parser.add_argument("--year", required=True, type=int)
    asyncio.run(main(parser.parse_args()))
