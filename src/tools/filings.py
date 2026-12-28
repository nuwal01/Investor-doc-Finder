"""Recognized filing authorities, never issuer domains or verification exemptions.

Only canonical HTTPS filing routes qualify. Every redirect stays on an approved
authority route; company, period, language and full content still need verification.
This finite registry is explicit coverage, not a worldwide exchange claim.
"""
from urllib.parse import unquote, urlsplit


AUTHORITIES = {
    "archives.nseindia.com": ("NSE", "exchange_filed", ("/annual_reports/", "/corporate/")),
    "nsearchives.nseindia.com": ("NSE", "exchange_filed", ("/annual_reports/", "/corporate/")),
    "www.bseindia.com": ("BSE", "exchange_filed", ("/xml-data/corpfiling/",)),
    "www.sec.gov": ("SEC", "regulator_filed", ("/Archives/edgar/data/",)),
}


def filing_authority(url: str) -> dict | None:
    try:
        parts = urlsplit(url)
        port = parts.port
    except ValueError:
        return None
    authority = AUTHORITIES.get((parts.hostname or "").lower())
    path = unquote(unquote(parts.path))
    if (not authority or parts.scheme != "https" or parts.username or parts.password
            or port not in {None, 443} or not path.startswith(authority[2])
            or "\\" in path or any(segment in {'.', '..'} for segment in path.split('/'))):
        return None
    return {"authority": authority[0], "kind": authority[1], "filing_url": url}
