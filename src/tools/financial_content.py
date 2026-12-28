"""Evidence for complete financial statements, not contents entries or mentions.

These explicit language rules are intentionally finite. Unsupported or damaged
text fails closed; a language model never certifies missing financial statements.
"""
import re

from src.agent.parsing import fold_text
from src.tools.errors import VerificationError


TITLES = {
    "balance_sheet": r"ba[lti]ance\s+sheets?|statements?\s+of\s+financial\s+position|bilancolar?|bilancosu|finansal\s+durum\s+tablosu|貸借対照表|財政状態計算書|قائمة\s+المركز\s+المالي|قوائم\s+المركز\s+المالي",
    "income_statement": r"income\s+statements?|statements?\s+of\s+(?:comprehensive\s+income|income|earnings|profit\s+(?:and|or)\s+loss|operations)|gelir\s+tablolari|kar\s+veya\s+zarar\s+tablosu|損益計算書|損益及び包括利益計算書|قائمة\s+الدخل|قوائم\s+الدخل",
    "cash_flows": r"statements?\s+of\s+cash\s*flows?|cash\s*flows?\s+statements?|nakit\s+akis\s+tablolari|nakit\s+akis\s+tablosu|キャッシュ[・]?フロー計算書|قائمة\s+التدفقات\s+النقدية|قوائم\s+التدفقات\s+النقدية",
    "notes": r"(?:overview\s+and\s+)?notes\s+to\s+(?:the\s+)?(?:(?:consolidated|annual|standalone|company|group)\s+)?financial\s+statements?|accounting\s+information\s+and\s+policies|note\s+1\s+general\s+information|finansal\s+tablolara\s+iliskin\s+notlar|財務諸表注記|財務諸表に関する注記|注記事項|ايضاحات\s+حول\s+القوائم\s+المالية|ايضاحات\s+القوائم\s+المالية",
}
SCOPE_PREFIX = r"(?:(?:consolidated|group|standalone|company|combined|separate|konsolide)\s+|連結)?"
TOC = r"\bcontents\b|icindekiler|目次|المحتويات"
AUDIT = r"(?:independent|statutory)\s+auditors?.{0,8}\breport|report\s+of\s+(?:the\s+)?independent\s+registered|bagimsiz\s+denetci\s+raporu|独立監査人.{0,5}監査報告書|تقرير\s+المراجع\s+المستقل"
AUDIT_ACTION = r"\baudited\b|denetlemis|監査を行|قمنا\s+بمراجع(?:ة|ته)|راجعنا"
AUDIT_CONCLUSION = r"true\s+and\s+fair|present\s+fairly|gercege\s+uygun|適正に表示|بعدالة|بصورة\s+عادلة"
GOVERNANCE = r"directors.?\s+report|report\s+of\s+the\s+(?:board|directors)|corporate\s+governance|strategic\s+report|management.s?\s+(?:report|discussion)|kurumsal\s+yonetim|コーポレート|事業の状況|حوكمة|مجلس\s+الادارة"
ROWS = {
    "balance_sheet": [r"assets|varlik|資産|الموجودات|الاصول", r"liabilit|yukumluluk|borclar|負債|المطلوبات|الالتزامات", r"equity|capital|receivabl|payabl|inventor|ozkaynak|alacak|stok|資本|純資産|権益|حقوق|المخزون"],
    "income_statement": [r"revenue|sales|income|hasilat|gelir|売上|収益|الايرادات", r"profit|earnings|net\s+income|kar|利益|ربح|الدخل", r"tax|cost|expense|maliyet|gider|vergi|税|費用|المصروفات|تكلفة|الزكاة"],
    "cash_flows": [r"operat[i|t]n[gs]|isletme|営業|التشغيلية", r"[it]nvest[i|t]n[gs]|yatirim|投資|الاستثمارية", r"financing|finansman|財務|التمويلية"],
}


def normalized(text):
    return fold_text(text).replace("ı", "i")


TITLES = {key: normalized(value) for key, value in TITLES.items()}
ROWS = {key: [normalized(value) for value in values] for key, values in ROWS.items()}


def scope_of(text):
    text = normalized(text)
    if re.search(r"\b(?:standalone|separate|company)\s+(?:financial|balance|income|cash)|non.consolidated|(?:単体|個別)財務|غير\s+الموحدة", text):
        return "standalone"
    if re.search(r"\bconsolidated\b|\bgroup\s+(?:financial|balance|income|cash)|konsolide|連結|الموحدة", text):
        return "consolidated"
    return None


def heading(text, key):
    pattern = r"(?:^|\n)\s*(?:[\d①②③④⑤⑥().、【】\s]+)?" + SCOPE_PREFIX + r"(?:" + TITLES[key] + r")"
    # Native statements may be bracketed; English prose references cannot qualify.
    return re.search(pattern + r"[^\S\n]*(?=\n|$|\(|（|】|\bcontinued\b|\bfor\b|\bas\s+at\b|\bat\b|الموحدة)", text[:1400], re.I)


def financial_priority(text):
    value = normalized(text)
    if re.search(AUDIT, value) and re.search(AUDIT_ACTION, value):
        return 1
    if any(heading(value, key) for key in ROWS):
        return 2
    if heading(value, "notes"):
        return 3
    return 4


def financial_sections(pages, expected_year=None, company=None, preference="prefer_consolidated"):
    from src.tools.inspector import identity_match

    regions = [(n, normalized(t), t) for n, page in enumerate(pages, 1) for t in page.split("\f")]
    region_sides = [None if len(page.split('\f')) == 1 else ('left' if half == 0 else 'right')
                    for page in pages for half, _ in enumerate(page.split('\f'))]
    candidates = {key: [] for key in [*ROWS, "notes", "audit_opinion", "governance"]}
    section_scope = None
    for index, (number, text, original) in enumerate(regions):
        flat = re.sub(r"\s+", " ", text)
        # A short, explicitly titled section divider can scope generic headings.
        # Running navigation/footer labels on full statement pages cannot do so.
        if len(flat) < 1300 and re.search(r'financial\s+statements\s+for\s+the\s+year\s+ended', flat[:350]):
            divider = re.search(r'\b(consolidated|standalone|separate|company)\s+financial\s+statements', flat[:350])
            if divider:
                section_scope = 'consolidated' if divider.group(1) == 'consolidated' else 'standalone'
        if re.search(TOC, text[:650]):
            continue
        if re.search(GOVERNANCE, flat) and number > 3 and len(flat) >= 800:
            candidates["governance"].append({"page": number, "excerpt": original[:400]})
        if (re.search(AUDIT, flat) and re.search(AUDIT_ACTION, flat)
                and re.search(AUDIT_CONCLUSION, flat) and len(flat) > 500):
            if (expected_year is None or str(expected_year) in text) and (company is None or identity_match(original, company)):
                scope_window = re.search(r"(?:audited|denetlemis|監査を行|راجعنا).{0,600}", flat)
                scope = scope_of(scope_window.group() if scope_window else text[:2500]) or scope_of(text[:1200])
                # Read the financial-statement scope, not the annual-report title.
                scopes = [scope]
                if (re.search(r"(?:group|consolidated)\s+financial\s+statements", text[:2600])
                        and (re.search(r"(?:parent\s+)?company\s+financial\s+statements", text[:2600])
                             or re.search(r"financial\s+statements\s+of\s+the\s+parent\s+company\s+and\s+the\s+group", flat[:2600]))):
                    scopes = ["consolidated", "standalone"]
                combined_wording = bool(re.search(r'\baudited\s+the\s+consolidated\s+and\s+(?:separate|standalone)\s+financial\s+statements', flat[:1800]))
                if combined_wording:
                    scopes = ['consolidated', 'standalone']
                for audit_scope in scopes:
                    candidates["audit_opinion"].append({"page": number, "scope": audit_scope,
                        "requires_scoped_statements": combined_wording,
                        "period_year": expected_year, "company_matched": company is not None,
                        "excerpt": original[:2200], "region": index})
        for key in [*ROWS, "notes"]:
            match = heading(text, key)
            if not match:
                continue
            if re.search(r"condensed|financial\s+review|key\s+metrics|highlights|ozet|要約", text[:700]):
                continue
            if key == "notes":
                cjk_notes = bool(re.search(r"財務諸表注記|注記事項", match.group()))
                if number <= 3 or len(flat) < (500 if cjk_notes else 800):
                    continue
                # Require explanatory content, not an index of note numbers.
                prose = re.search(r"(?:[^\W\d_][\w'(),;:.%–-]*\s+){22}", flat)
                native_prose = re.search(r"会計方針|作成.{0,15}(?:基準|基礎)|السياسات\s+المحاسبية", flat) and sum(c.isalpha() for c in flat) > 400
                if not prose and not native_prose:
                    continue
                scope = scope_of(match.group()) or scope_of(text[max(0, match.start()-150):match.end()+100]) or section_scope
                candidates[key].append({"page": number, "scope": scope, "excerpt": original[:1200], "region": index})
                continue
            statement = text
            numbers = [number]
            # Same heading and year on the adjacent continuation can carry the
            # liabilities half. Never borrow unrelated narrative or notes rows.
            if index + 1 < len(regions):
                next_number, next_text, _ = regions[index+1]
                next_heading = heading(next_text, key)
                column_continuation = (key == 'balance_sheet' and not next_heading
                    and not any(heading(next_text, other) for other in ROWS if other != key)
                    and re.search(r"liabilities|負債", next_text[:600])
                    and re.search(r"(?:19|20)\d{2}", next_text[:350])
                    and re.search(r"million|thousand|単位|百万円", next_text[:350])
                    and not re.search(r"management|review|discussion|取締役", next_text[:350]))
                if (next_heading or column_continuation) and next_number in {number, number+1} and (
                    expected_year is None or str(expected_year) in next_text[:1600]
                ) and (column_continuation or scope_of(next_heading.group()) == scope_of(match.group())):
                    statement += "\n" + next_text
                    numbers.append(next_number)
            values = re.findall(r"(?<!\w)\(?-?\d[\d,.٬٫]*\)?(?!\w)", statement)
            if len(values) < 20 or not all(re.search(pattern, statement) for pattern in ROWS[key]):
                continue
            row_evidence = []
            for pattern in ROWS[key]:
                for row_match in re.finditer(pattern, statement):
                    window = statement[row_match.start():row_match.end()+400]
                    figures = re.findall(r"(?<!\w)\(?-?\d[\d,.٬٫]*\)?(?!\w)", window)
                    figures = [value for value in figures if not re.fullmatch(r"(?:19|20)\d{2}", value)]
                    if len(figures) >= 2:
                        row_evidence.append({"label": row_match.group(), "figures": figures[:6]})
                        break
            if len(row_evidence) != len(ROWS[key]):
                continue
            # Table headings/column labels must identify the actual reporting year.
            # A prior-year table somewhere in a current report cannot pass.
            years = [int(y) for y in re.findall(r"(?<![\d.,])(?:19|20)\d{2}(?![\d.,])", text[match.end():match.end()+900])]
            if expected_year is not None and (not years or max(years) != expected_year):
                continue
            candidates[key].append({"page": number, "pages": sorted(set(numbers)), "scope": scope_of(text[match.start():match.end()+30]) or section_scope,
                "period_year": expected_year, "numeric_values": len(values), "row_groups_verified": len(ROWS[key]),
                "financial_rows": row_evidence,
                "excerpt": original[:1500], "region": index})

    required = {*ROWS, "notes", "audit_opinion", "governance"}
    missing = [key for key in required if not candidates[key]]
    if len(pages) < 20 or missing:
        raise VerificationError("Incomplete annual report: actual financial statements, accompanying notes, independent audit and governance are required; missing "
                                + ", ".join(sorted(missing or {"full-length report"})) + ".")
    scopes = [preference] if preference != "prefer_consolidated" else ["consolidated", "standalone"]
    for scope in scopes:
        for audit in candidates["audit_opinion"]:
            if audit["scope"] not in {None, scope}:
                continue
            picked = {"audit_opinion": audit, "governance": candidates["governance"][0]}
            for key in ROWS:
                options = [c for c in candidates[key] if c["scope"] in {scope, None}]
                # A generic statement belongs to an explicitly scoped audit set;
                # it cannot supply a second, contradictory scope.
                options = [c for c in options if c["scope"] == scope or audit["scope"] == scope]
                if audit.get('requires_scoped_statements'):
                    options = [c for c in options if c['scope'] == scope]
                if options:
                    picked[key] = min(options, key=lambda c: (c["scope"] != scope, abs(c["region"]-audit["region"])))
            if not all(key in picked for key in ROWS):
                continue
            statement_regions = [picked[key]["region"] for key in ROWS]
            if max(statement_regions)-min(statement_regions) > 15:
                continue
            notes = [c for c in candidates["notes"] if c["scope"] == scope or
                     (c["scope"] is None and min(statement_regions)-2 <= c["region"] <= max(statement_regions)+12)]
            if not notes:
                continue
            picked["notes"] = min(notes, key=lambda c: abs(c["region"]-max(statement_regions)))
            # An explicit group heading or audit is required for consolidated;
            # unknown scopes are not guessed from the user's request.
            if audit["scope"] is None and not all(picked[key]["scope"] == scope for key in ROWS):
                continue
            clean = {key: {**{k:v for k,v in value.items() if k != "region"},
                           'spread_side': region_sides[value['region']] if 'region' in value else None}
                     for key, value in picked.items()}
            return {"financial_sections": clean, "financial_statement_scope": scope,
                    "complete_financial_statements": True,
                    "financial_validation": "actual numeric statements, substantive notes and independent audit; coherent scope and statement reporting year"}
    raise VerificationError("Incomplete annual report: a coherent " + preference.replace("prefer_", "")
                            + " or requested standalone financial-statement set, accompanying notes and independent audit could not be verified.")
