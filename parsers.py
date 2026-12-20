import re
from bs4 import BeautifulSoup
import pandas as pd
import yfinance as yf
import difflib

XBRL_TO_USER_SCHEMA = {
    "income": [
        (
            "מכירות נטו",
            [
                "Revenue",
                "RevenueFromContractsWithCustomers",
                "SalesRevenueNet",
                "Revenues",
            ],
            False,
            False,
            False,
        ),
        (
            "עלות המכירות",
            ["CostOfSales", "CostOfGoodsAndServicesSold", "CostOfGoodsSold"],
            False,
            False,
            True,
        ),
        ("רווח גולמי", ["GrossProfit"], True, True, False),
        (
            "הוצאות מכירה ושיווק",
            [
                "SellingExpense",
                "DistributionCosts",
                "SellingAndMarketingExpenses",
                "SellingAndMarketingExpense",
            ],
            False,
            False,
            True,
        ),
        (
            "הוצאות הנהלה וכלליות",
            [
                "AdministrativeExpense",
                "GeneralAndAdministrativeExpenses",
                "GeneralAndAdministrativeExpense",
            ],
            False,
            False,
            True,
        ),
        (
            "הכנסות (הוצאות) אחרות, נטו",
            [
                "OtherIncome",
                "OtherOperatingIncomeExpense",
                "OtherIncomeExpense",
                "OtherOperatingIncome",
                "ShareOfProfitLossOfAssociatesAndJointVenturesAccountedForUsingEquityMethod",
            ],
            False,
            False,
            False,
        ),
        (
            "רווח תפעולי",
            ["ProfitLossFromOperatingActivities", "OperatingIncomeLoss"],
            True,
            True,
            False,
        ),
        (
            "הכנסות מימון",
            ["FinanceIncome", "InvestmentIncome"],
            False,
            False,
            False,
        ),
        (
            "הוצאות מימון",
            ["FinanceCosts", "FinanceExpense"],
            False,
            False,
            True,
        ),
        ("רווח לפני מס", ["ProfitLossBeforeTax"], True, True, False),
        (
            "הוצאות מס",
            [
                "IncomeTaxExpenseContinuingOperations",
                "IncomeTaxExpense",
                "IncomeTaxExpenseLoss",
            ],
            False,
            False,
            True,
        ),
        (
            "רווח נקי",
            [
                "ProfitLoss",
                "NetIncomeLoss",
                "ProfitLossFromContinuingOperations",
            ],
            True,
            True,
            False,
        ),
        (
            "רווח המיוחס לבעלי מניות החברה",
            ["ProfitLossAttributableToOwnersOfParent"],
            False,
            False,
            False,
        ),
        (
            "רווח המיוחס לזכויות שאינן מקנות שליטה",
            ["ProfitLossAttributableToNoncontrollingInterests"],
            False,
            False,
            False,
        ),
        ("רווח (הפסד) כולל", ["ComprehensiveIncome"], True, True, False),
        (
            "רווח (הפסד) כולל המיוחס לבעלי מניות החברה האם",
            ["ComprehensiveIncomeAttributableToOwnersOfParent"],
            False,
            False,
            False,
        ),
        (
            "רווח (הפסד) כולל המיוחס לזכויות שאינן מקנות שליטה",
            ["ComprehensiveIncomeAttributableToNoncontrollingInterests"],
            False,
            False,
            False,
        ),
        (
            "רווח (הפסד) בסיסי למניה",
            ["BasicEarningsLossPerShare"],
            False,
            True,
            False,
        ),
        (
            "רווח (הפסד) מדולל למניה",
            ["DilutedEarningsLossPerShare"],
            False,
            False,
            False,
        ),
    ],
    "balance": [
        (
            "מזומנים ושווי מזומנים",
            [
                "CashAndCashEquivalents",
                "CashAndCashEquivalentsAtCarryingValue",
            ],
            False,
            False,
            False,
        ),
        (
            "השקעות לזמן קצר ופיקדונות",
            [
                "ShortTermInvestments",
                "OtherCurrentFinancialAssets",
                "ShorttermDepositsNotClassifiedAsCashEquivalents",
            ],
            False,
            False,
            False,
        ),
        (
            "לקוחות נטו",
            ["TradeAndOtherCurrentReceivables", "TradeReceivables"],
            False,
            False,
            False,
        ),
        (
            "חייבים ויתרות חובה",
            ["OtherCurrentReceivables", "PrepaymentsAndOtherCurrentAssets"],
            False,
            False,
            False,
        ),
        (
            "מלאי",
            ["Inventories", "CurrentInventories", "Merchandise"],
            False,
            False,
            False,
        ),
        (
            'סה"כ נכסים שוטפים',
            ["CurrentAssets", "AssetsCurrent"],
            True,
            True,
            False,
        ),
        (
            "רכוש קבוע נטו",
            ["PropertyPlantAndEquipment"],
            False,
            False,
            False,
        ),
        (
            "נכסי זכות שימוש (IFRS 16)",
            ["RightofuseAssets", "RightOfUseAssets"],
            False,
            False,
            False,
        ),
        (
            "נכסים לא מוחשיים ומוניטין",
            [
                "IntangibleAssetsOtherThanGoodwill",
                "Goodwill",
                "IntangibleAssetsAndGoodwill",
            ],
            False,
            False,
            False,
        ),
        (
            "השקעות בחברות כלולות",
            ["InvestmentsAccountedForUsingEquityMethod"],
            False,
            False,
            False,
        ),
        ("מסים נדחים (נכס)", ["DeferredTaxAssets"], False, False, False),
        (
            'סה"כ נכסים בלתי שוטפים',
            ["NoncurrentAssets", "AssetsNoncurrent"],
            True,
            True,
            False,
        ),
        ("סך הנכסים (המאזן)", ["Assets"], True, True, False),
        (
            "אשראי לזמן קצר וחלויות שוטפות",
            [
                "ShorttermBorrowings",
                "CurrentPortionOfLongtermBorrowings",
                "CurrentBorrowingsAndCurrentPortionOfNoncurrentBorrowings",
            ],
            False,
            False,
            False,
        ),
        (
            "התחייבויות חכירה שוטפות",
            ["CurrentLeaseLiabilities"],
            False,
            False,
            False,
        ),
        (
            "ספקים וזכאים",
            ["TradeAndOtherCurrentPayables", "TradePayables"],
            False,
            False,
            False,
        ),
        (
            'סה"כ התחייבויות שוטפות',
            ["CurrentLiabilities", "LiabilitiesCurrent"],
            True,
            True,
            False,
        ),
        (
            'הלוואות ואג"ח לזמן ארוך',
            ["LongtermBorrowings", "NoncurrentBorrowings"],
            False,
            False,
            False,
        ),
        (
            "התחייבויות חכירה לזמן ארוך",
            ["NoncurrentLeaseLiabilities"],
            False,
            False,
            False,
        ),
        (
            'סה"כ התחייבויות בלתי שוטפות',
            ["NoncurrentLiabilities", "LiabilitiesNoncurrent"],
            True,
            True,
            False,
        ),
        ('סה"כ התחייבויות', ["Liabilities"], True, True, False),
        (
            "הון מניות נפרע",
            [
                "IssuedCapital",
                "ShareCapital",
                "CommonStockValue",
                "NumberOfSharesIssued",
            ],
            False,
            False,
            False,
        ),
        (
            "עודפים",
            ["RetainedEarnings", "RetainedEarningsAccumulatedDeficit"],
            False,
            False,
            False,
        ),
        (
            "הון המיוחס לבעלי מניות החברה",
            ["EquityAttributableToOwnersOfParent"],
            False,
            False,
            False,
        ),
        (
            "זכויות שאינן מקנות שליטה",
            ["NoncontrollingInterests"],
            False,
            False,
            False,
        ),
        ('סה"כ הון עצמי', ["Equity"], True, True, False),
        (
            "סך ההתחייבויות וההון (המאזן)",
            ["EquityAndLiabilities"],
            True,
            True,
            False,
        ),
    ],
    "cashflow": [
        (
            "רווח נקי (נקודת מוצא לתזרים)",
            ["ProfitLoss"],
            False,
            False,
            False,
        ),
        (
            "פחת והפחתות",
            [
                "AdjustmentsForDepreciationAndAmortisationExpense",
                "DepreciationAndAmortisationExpense",
            ],
            False,
            False,
            False,
        ),
        (
            "שינויים בהון חוזר תפעולי (שוטפת)",
            ["ChangesInWorkingCapital"],
            False,
            False,
            False,
        ),
        (
            "תזרים מזומנים מפעילות שוטפת",
            [
                "CashFlowsFromUsedInOperatingActivities",
                "NetCashFlowsFromUsedInOperatingActivities",
                "CashFlowsFromOperatingActivities",
            ],
            True,
            True,
            False,
        ),
        (
            "רכישת רכוש קבוע",
            ["PurchaseOfPropertyPlantAndEquipment"],
            False,
            False,
            True,
        ),
        (
            "רכישה/מימוש השקעות ומוניטין",
            ["NetBusinessPurchaseAndSale", "NetInvestmentPurchaseAndSale"],
            False,
            False,
            False,
        ),
        (
            "תזרים מזומנים מפעילות השקעה",
            [
                "CashFlowsFromUsedInInvestingActivities",
                "NetCashFlowsFromUsedInInvestingActivities",
            ],
            True,
            True,
            False,
        ),
        (
            "דיבידנדים ששולמו",
            ["CashDividendsPaid"],
            False,
            False,
            True,
        ),
        (
            "קבלת/פירעון חוב והתחייבויות חכירה",
            [
                "NetIssuancePaymentsOfDebt",
                "LongTermDebtIssuance",
                "LongTermDebtPayments",
            ],
            False,
            False,
            False,
        ),
        (
            "תזרים מזומנים מפעילות מימון",
            [
                "CashFlowsFromUsedInFinancingActivities",
                "NetCashFlowsFromUsedInFinancingActivities",
            ],
            True,
            True,
            False,
        ),
        (
            "השפעת שינויים בשערי חליפין על יתרות מזומנים ושווי מזומנים",
            ["EffectOfExchangeRateChangesOnCashAndCashEquivalents"],
            False,
            False,
            False,
        ),
        (
            'סה"כ גידול (ירידה) במזומן',
            [
                "IncreaseDecreaseInCashAndCashEquivalents",
                "IncreaseDecreaseInCashAndCashEquivalentsBeforeEffectOfExchangeRateChanges",
            ],
            True,
            True,
            False,
        ),
        (
            "מזומן לתחילת שנה",
            ["CashAndCashEquivalentsAtBeginningOfPeriod"],
            False,
            False,
            False,
        ),
        (
            "מזומן לסוף שנה",
            ["CashAndCashEquivalents", "CashAndCashEquivalentsAtEndOfPeriod"],
            True,
            False,
            False,
        ),
    ],
}

YF_LINE_MAPPING = {
    "totalrevenue": ("income", "מכירות נטו", False),
    "operatingrevenue": ("income", "מכירות נטו", False),
    "costofrevenue": ("income", "עלות המכירות", True),
    "grossprofit": ("income", "רווח גולמי", False),
    "operatingincome": ("income", "רווח תפעולי", False),
    "interestincome": ("income", "הכנסות מימון", False),
    "interestexpense": ("income", "הוצאות מימון", True),
    "pretaxincome": ("income", "רווח לפני מס", False),
    "taxprovision": ("income", "הוצאות מס", True),
    "netincome": ("income", "רווח נקי", False),
    "netincomecommonstockholders": (
        "income",
        "רווח המיוחס לבעלי מניות החברה",
        False,
    ),
    "minorityinterest": (
        "income",
        "רווח המיוחס לזכויות שאינן מקנות שליטה",
        False,
    ),
    "cashandcashequivalents": ("balance", "מזומנים ושווי מזומנים", False),
    "othershortterminvestments": (
        "balance",
        "השקעות לזמן קצר ופיקדונות",
        False,
    ),
    "receivables": ("balance", "לקוחות נטו", False),
    "accountsreceivable": ("balance", "לקוחות נטו", False),
    "othercurrentassets": ("balance", "חייבים ויתרות חובה", False),
    "inventory": ("balance", "מלאי", False),
    "currentassets": ("balance", 'סה"כ נכסים שוטפים', False),
    "netppe": ("balance", "רכוש קבוע נטו", False),
    "goodwillandotherintangibleassets": (
        "balance",
        "נכסים לא מוחשיים ומוניטין",
        False,
    ),
    "investmentsinotherventuresunderequitymethod": (
        "balance",
        "השקעות בחברות כלולות",
        False,
    ),
    "deferredtaxassets": ("balance", "מסים נדחים (נכס)", False),
    "totalnoncurrentassets": ("balance", 'סה"כ נכסים בלתי שוטפים', False),
    "totalassets": ("balance", "סך הנכסים (המאזן)", False),
    "currentdebt": ("balance", "אשראי לזמן קצר וחלויות שוטפות", False),
    "currentleaseobligation": ("balance", "התחייבויות חכירה שוטפות", False),
    "payablesandaccruedexpenses": ("balance", "ספקים וזכאים", False),
    "accountspayable": ("balance", "ספקים וזכאים", False),
    "currentliabilities": ("balance", 'סה"כ התחייבויות שוטפות', False),
    "longtermdebt": ("balance", 'הלוואות ואג"ח לזמן ארוך', False),
    "longtermleaseobligation": ("balance", "התחייבויות חכירה לזמן ארוך", False),
    "totalnoncurrentliabilitiesnetminorityinterest": (
        "balance",
        'סה"כ התחייבויות בלתי שוטפות',
        False,
    ),
    "totalliabilitiesnetminorityinterest": (
        "balance",
        'סה"כ התחייבויות',
        False,
    ),
    "commonstock": ("balance", "הון מניות נפרע", False),
    "retainedearnings": ("balance", "עודפים", False),
    "stockholdersequity": ("balance", "הון המיוחס לבעלי מניות החברה", False),
    "totalequitygrossminorityinterest": ("balance", 'סה"כ הון עצמי', False),
    "totalstockholdersequity": ("balance", 'סה"כ הון עצמי', False),
    "depreciationandamortization": ("cashflow", "פחת והפחתות", False),
    "changeinworkingcapital": (
        "cashflow",
        "שינויים בהון חוזר תפעולי (שוטפת)",
        False,
    ),
    "operatingcashflow": ("cashflow", "תזרים מזומנים מפעילות שוטפת", False),
    "cashflowfromcontinuingoperatingactivities": (
        "cashflow",
        "תזרים מזומנים מפעילות שוטפת",
        False,
    ),
    "capitalexpenditure": ("cashflow", "רכישת רכוש קבוע", True),
    "netbusinesspurchaseandsale": (
        "cashflow",
        "רכישה/מימוש השקעות ומוניטין",
        False,
    ),
    "netinvestmentpurchaseandsale": (
        "cashflow",
        "רכישה/מימוש השקעות ומוניטין",
        False,
    ),
    "investingcashflow": ("cashflow", "תזרים מזומנים מפעילות השקעה", False),
    "cashdividendspaid": ("cashflow", "דיבידנדים ששולמו", True),
    "netissuancepaymentsofdebt": (
        "cashflow",
        "קבלת/פירעון חוב והתחייבויות חכירה",
        False,
    ),
    "financingcashflow": ("cashflow", "תזרים מזומנים מפעילות מימון", False),
    "effectofexchangeratechanges": (
        "cashflow",
        "השפעת שינויים בשערי חליפין על יתרות מזומנים ושווי מזומנים",
        False,
    ),
    "changesincash": ("cashflow", 'סה"כ גידול (ירידה) במזומן', False),
    "beginningcashposition": ("cashflow", "מזומן לתחילת שנה", False),
    "endcashposition": ("cashflow", "מזומן לסוף שנה", False),
}

EXTRA_TAG_TRANSLATIONS = {
    "CorporateRegistrationNumberOfReportingEntity": (
        "מספר תאגיד / ח.פ. של התאגיד המדווח"
    ),
    "PeriodicReportForYear": "דוח תקופתי לשנה",
    "PeriodicFinancialStatementsForYear": "דוחות כספיים תקופתיים לשנה",
}

mapped_tag_names = set()
for sec_list in XBRL_TO_USER_SCHEMA.values():
  for _, tag_list, _, _, _ in sec_list:
    mapped_tag_names.update(tag_list)


def _local_name(tag_name: str) -> str:
  if "}" in tag_name:
    tag_name = tag_name.split("}", 1)[1]
  if ":" in tag_name:
    tag_name = tag_name.split(":", 1)[1]
  return tag_name

def _parse_number(raw_text: str) -> float | None:
  if not raw_text:
    return None
  cleaned = raw_text.strip().replace(",", "").replace(" ", "")
  if cleaned.startswith("(") and cleaned.endswith(")"):
    cleaned = "-" + cleaned[1:-1]
  try:
    return float(cleaned)
  except ValueError:
    return None


def _norm_key(label: str) -> str:
  return re.sub(r"[^a-z0-9]", "", str(label or "").lower())


def _normalize_company_text(txt: str) -> str:
  cleaned = re.sub(
      r'\b(ltd|inc|corp|co|group|holdings|בע"מ|בעמ|חברה\s+ל|קבוצת)\b',
      " ",
      str(txt or "").lower(),
  )
  cleaned = re.sub(r"[^a-z0-9\u0590-\u05ff]+", " ", cleaned)
  return re.sub(r"\s+", " ", cleaned).strip()


def validate_xbrl_vs_yfinance_company(
    xbrl_company_name: str,
    yf_data: dict,
    known_aliases: dict[str, list[str]] | None = None,
) -> dict:
  """
    משווה בין שם החברה ב-XBRL לבין פרטי הטיקר ב-yfinance.
    מחזיר מילון עם:
      - status: "match" | "mismatch" | "unknown"
      - message: הודעה ברורה למשתמש
      - yf_company_name: שם החברה ב-yfinance
    """
  dbg = yf_data.get("debug_info") or {}
  ticker = (dbg.get("ticker") or "").strip()
  yf_name = (dbg.get("company_name") or "").strip()

  if not ticker:
    return {
        "status": "unknown",
        "message": "לא הוזן טיקר ב-yfinance; מוצגים נתוני XBRL בלבד.",
        "yf_company_name": "",
    }

  if not yf_name:
    return {
        "status": "unknown",
        "message": (
            f"לא התקבל שם חברה עבור הטיקר {ticker} ב-yfinance."
            " מומלץ לוודא שהטיקר שייך לחברה הנכונה."
        ),
        "yf_company_name": "",
    }

  norm_xbrl = _normalize_company_text(xbrl_company_name)
  norm_yf = _normalize_company_text(yf_name)

  # בדיקת כינויים/שמות מקבילים ידועים (למשל פוקס <-> FOX.TA)
  aliases_map = {
      "fox": ["fox", "פוקס", "ויזל"],
      "castro": ["castro", "קסטרו"],
      "coca-cola": ["coca cola", "ko", "קוקה קולה"],
      "pepsico": ["pepsico", "pepsi", "pep", "פפסיקו"],
  }
  if known_aliases:
    for k, vals in known_aliases.items():
      aliases_map.setdefault(k.lower(), []).extend([v.lower() for v in vals])

  for _, alias_list in aliases_map.items():
    xbrl_hit = any(al in norm_xbrl for al in alias_list if len(al) >= 2)
    yf_hit = any(al in norm_yf for al in alias_list if len(al) >= 2)
    if xbrl_hit and yf_hit:
      return {
          "status": "match",
          "message": f"התאמה מאומתת בין ה-XBRL לטיקר {ticker} ({yf_name}).",
          "yf_company_name": yf_name,
      }

  # השוואת דמיון טקסטואלי
  ratio = difflib.SequenceMatcher(None, norm_xbrl, norm_yf).ratio()
  tokens_x = set(norm_xbrl.split())
  tokens_y = set(norm_yf.split())
  common_tokens = {t for t in (tokens_x & tokens_y) if len(t) >= 3}

  if ratio >= 0.45 or common_tokens:
    return {
        "status": "match",
        "message": f"נמצאה התאמה בין ה-XBRL לטיקר {ticker} ({yf_name}).",
        "yf_company_name": yf_name,
    }

  return {
      "status": "mismatch",
      "message": (
          f'חוסר התאמה: דוחות ה-XBRL שייכים ל-"{xbrl_company_name}", אך'
          f' הטיקר {ticker} ב-yfinance מזוהה כ-"{yf_name}".'
      ),
      "yf_company_name": yf_name,
  }


def _extract_year_from_col(col) -> str | None:
  if hasattr(col, "year"):
    return str(col.year)
  m = re.search(r"(\d{4})", str(col))
  return m.group(1) if m else None


def parse_xbrl_multi_year(xbrl_bytes) -> dict | None:
  if hasattr(xbrl_bytes, "getvalue"):
    raw_bytes = xbrl_bytes.getvalue()
  elif hasattr(xbrl_bytes, "read"):
    raw_bytes = xbrl_bytes.read()
  else:
    raw_bytes = xbrl_bytes

  if not raw_bytes:
    return None

  soup = BeautifulSoup(raw_bytes, "xml")

  name_candidates = [
      "HebrewNameOfReportingEntity",
      "NameOfReportingEntityOrOtherMeansOfIdentification",
      "EntityRegistrantName",
      "EntityName",
      "CompanyName",
      "CorporationName",
  ]
  company_name = None
  for cand in name_candidates:
    el = soup.find(lambda tag: tag.name and _local_name(tag.name) == cand)
    if el and el.get_text(strip=True):
      company_name = el.get_text(strip=True)
      break

  entity_id = None
  for ident in soup.find_all("identifier"):
    txt = ident.get_text(strip=True)
    if txt:
      entity_id = txt
      break

  if not company_name:
    company_name = f"תאגיד {entity_id}" if entity_id else "תאגיד לא ידוע"

  group_key = entity_id or company_name

  report_year_tag = soup.find(
      lambda tag: tag.name
      and _local_name(tag.name)
      in ["PeriodicFinancialStatementsForYear", "PeriodicReportForYear"]
      and tag.get("xsi:nil") != "true"
  )
  declared_report_year = (
      report_year_tag.get_text(strip=True)
      if report_year_tag
      and re.fullmatch(r"\d{4}", report_year_tag.get_text(strip=True))
      else None
  )

  ignored_ctx_prefixes = (
      "AsOf_FilingDate",
      "AsOf_PR_SignDate",
      "AsOf_FR_SignDate",
      "AsOf_MR_SignDate",
      "AsOf_Auditor_SignDate",
  )

  contexts_period: dict[str, tuple[str | None, str | None]] = {}
  for ctx in soup.find_all("context"):
    ctx_id = ctx.get("id")
    if not ctx_id:
      continue
    if ctx_id.startswith(ignored_ctx_prefixes):
      continue
    if ctx.find("scenario"):
      continue
    period = ctx.find("period")
    if not period:
      continue
    instant_el = period.find("instant")
    start_el = period.find("startDate")
    end_el = period.find("endDate")
    if instant_el and instant_el.get_text(strip=True):
      contexts_period[ctx_id] = ("instant", instant_el.get_text(strip=True))
    elif end_el and end_el.get_text(strip=True):
      start_val = start_el.get_text(strip=True) if start_el else None
      contexts_period[ctx_id] = (
          "duration",
          f"{start_val or ''}..{end_el.get_text(strip=True)}",
      )

  data_instant: dict[str, dict[str, float]] = {}
  data_duration: dict[str, dict[str, float]] = {}

  for tag in soup.find_all(True):
    ctx_ref = tag.get("contextRef")
    if not ctx_ref or ctx_ref not in contexts_period:
      continue
    if tag.get("xsi:nil") == "true":
      continue

    loc = _local_name(tag.name)
    if loc in {
        "CorporateRegistrationNumberOfReportingEntity",
        "PeriodicReportForYear",
        "PeriodicFinancialStatementsForYear",
        "ReportReferenceNumber",
        "FormShortName",
    }:
      continue

    num_val = _parse_number(tag.get_text())
    if num_val is None:
      continue

    p_type, p_val = contexts_period[ctx_ref]
    if ".." in (p_val or ""):
      end_part = (p_val or "").split("..", 1)[1]
      year_match = re.search(r"(\d{4})", end_part)
    else:
      year_match = re.search(r"(\d{4})", p_val or "")

    if not year_match:
      continue
    yr = year_match.group(1)

    if (
        declared_report_year
        and p_type == "instant"
        and int(yr) > int(declared_report_year)
    ):
      continue

    if p_type == "instant":
      data_instant.setdefault(yr, {})[loc] = num_val
    elif p_type == "duration":
      data_duration.setdefault(yr, {})[loc] = num_val

  all_years = sorted(set(data_instant.keys()) | set(data_duration.keys()))
  if not all_years:
    return None

  result_by_year = {}
  for y in all_years:
    dur = dict(data_duration.get(y, {}))
    inst = dict(data_instant.get(y, {}))

    if (
        "Assets" not in inst
        and "CurrentAssets" in inst
        and ("NoncurrentAssets" in inst or "AssetsNoncurrent" in inst)
    ):
      inst["Assets"] = inst["CurrentAssets"] + inst.get(
          "NoncurrentAssets", inst.get("AssetsNoncurrent", 0.0)
      )

    def build_sec(sec_key, source_dict):
      rows = []
      for label, tags, is_bold, top_line, is_expense in XBRL_TO_USER_SCHEMA[
          sec_key
      ]:
        found = None
        for t in tags:
          if t in source_dict:
            found = source_dict[t]
            break
        if found is not None and is_expense and found > 0:
          found = -found

        if found is not None or is_bold:
          rows.append({
              "label": label,
              "value": found,
              "source": "XBRL" if found is not None else None,
              "is_bold": is_bold,
              "top_line": top_line,
          })
      return rows

    extra_rows = []
    for k, v in {**inst, **dur}.items():
      if k not in mapped_tag_names:
        translated_label = EXTRA_TAG_TRANSLATIONS.get(k, k)
        extra_rows.append({
            "label": translated_label,
            "value": v,
            "source": "XBRL",
        })

    result_by_year[y] = {
        "income": build_sec("income", dur),
        "balance": build_sec("balance", inst),
        "cashflow": build_sec("cashflow", dur),
        "extra_tags": extra_rows,
    }

  return {
      "group_key": group_key,
      "company_name": company_name,
      "years_data": result_by_year,
  }


def _get_first_valid_df(ticker_obj, attr_names: list[str]) -> pd.DataFrame | None:
  for name in attr_names:
    try:
      df = getattr(ticker_obj, name, None)
      if isinstance(df, pd.DataFrame) and not df.empty:
        return df
    except Exception:
      continue
  return None


def fetch_yfinance_full_data(ticker: str) -> dict:
  out = {
      "prices": {},
      "dividends": {},
      "statements_by_year": {},
      "debug_info": {
          "ticker": "",
          "currency": "",
          "statements_rows_found": 0,
          "errors": [],
      },
  }

  clean_ticker = (ticker or "").strip().upper()
  if not clean_ticker:
    return out

  out["debug_info"]["ticker"] = clean_ticker
  t = yf.Ticker(clean_ticker)

  yf_company_name = ""
  try:
    info_obj = t.info or {}
    yf_company_name = str(
        info_obj.get("shortName") or info_obj.get("longName") or ""
    ).strip()
  except Exception:
    pass
  out["debug_info"]["company_name"] = yf_company_name


  currency = ""
  try:
    fast_curr = (getattr(t, "fast_info", {}) or {}).get("currency")
    if fast_curr:
      currency = str(fast_curr).upper()
  except Exception:
    pass

  if not currency:
    try:
      info_curr = (t.info or {}).get("currency")
      if info_curr:
        currency = str(info_curr).upper()
    except Exception:
      pass

  if not currency and clean_ticker.endswith(".TA"):
    currency = "ILA"

  out["debug_info"]["currency"] = currency
  price_scale = 0.01 if currency == "ILA" else 1.0

  try:
    hist = t.history(period="10y", interval="1d", auto_adjust=False)
    if isinstance(hist, pd.DataFrame) and not hist.empty and "Close" in hist:
      close_series = hist["Close"].dropna()
      for ts_idx, val in close_series.items():
        yr = _extract_year_from_col(ts_idx)
        if yr and pd.notna(val):
          out["prices"][yr] = float(val) * price_scale
  except Exception as e:
    out["debug_info"]["errors"].append(f"history: {e}")

  try:
    divs = t.dividends
    if isinstance(divs, pd.Series) and not divs.empty:
      divs_clean = divs.dropna()
      for ts_idx, amt in divs_clean.items():
        yr = _extract_year_from_col(ts_idx)
        if yr and pd.notna(amt):
          out["dividends"][yr] = (
              out["dividends"].get(yr, 0.0) + float(amt) * price_scale
          )
  except Exception as e:
    out["debug_info"]["errors"].append(f"dividends: {e}")

  statement_sources = [
      ("income", ["income_stmt", "financials"]),
      ("balance", ["balance_sheet", "balancesheet"]),
      ("cashflow", ["cashflow", "cash_flow"]),
  ]

  rows_count = 0
  for _, attr_candidates in statement_sources:
    df = _get_first_valid_df(t, attr_candidates)
    if df is None:
      continue

    for row_label, series_row in df.iterrows():
      norm_lbl = _norm_key(row_label)
      mapping = YF_LINE_MAPPING.get(norm_lbl)
      if not mapping:
        continue

      sec_name, target_label, is_expense = mapping
      for col_date, raw_val in series_row.items():
        if pd.isna(raw_val):
          continue
        yr = _extract_year_from_col(col_date)
        if not yr:
          continue

        val = float(raw_val)
        if is_expense and val > 0:
          val = -val

        sec_map = out["statements_by_year"].setdefault(yr, {}).setdefault(
            sec_name, {}
        )
        if target_label not in sec_map:
          sec_map[target_label] = val
          rows_count += 1

  out["debug_info"]["statements_rows_found"] = rows_count
  return out


def _detect_unit_scale_for_year(yr_dict: dict, y_yr_data: dict) -> float:
  ratios = []
  for sec_key in ("balance", "income", "cashflow"):
    xbrl_by_lbl = {
        r["label"]: float(r["value"])
        for r in yr_dict.get(sec_key, [])
        if r.get("value") is not None and abs(float(r["value"])) > 100
    }
    yf_by_lbl = y_yr_data.get(sec_key) or {}
    for lbl, x_val in xbrl_by_lbl.items():
      if lbl in yf_by_lbl and abs(float(yf_by_lbl[lbl])) > 100:
        ratios.append(abs(x_val) / abs(float(yf_by_lbl[lbl])))

  if not ratios:
    return 1.0

  avg_r = sum(ratios) / len(ratios)
  for candidate in (1e-6, 1e-3, 1.0, 1e3, 1e6):
    if 0.25 * candidate <= avg_r <= 4.0 * candidate:
      return candidate
  return 1.0


def _reconcile_section_with_other(sec_key: str, rows: list[dict]) -> list[dict]:
  """
  מבצע בקרת סכומים בדוחות:
  - בתזרים מזומנים: סה"כ גידול (ירידה) במזומן מחושב כ-מזומן לסוף שנה פחות מזומן לתחילת שנה כששני הערכים קיימים.
  - בדוח רווח והפסד: פער תפעולי מוצג בשורה 'הוצאות תפעוליות אחרות (מחושב)'.
  - בשאר הפערים הרלוונטיים מוסיף שורת 'אחר' לפני סכום הסיכום.
  """
  by_lbl = {r["label"]: r for r in rows}

  def get_v(lbl):
    v = by_lbl.get(lbl, {}).get("value")
    return float(v) if v is not None else None

  def make_other(
      label: str,
      gap_val: float,
      before_lbl: str,
      source: str = "מחושב",
  ):
    return {
        "label": label,
        "value": gap_val,
        "source": source,
        "is_bold": False,
        "top_line": False,
        "_before": before_lbl,
    }

  others_to_insert = []

  if sec_key == "balance":
    ca = get_v('סה"כ נכסים שוטפים')
    if ca is not None:
      ca_parts = sum(
          get_v(k) or 0.0
          for k in [
              "מזומנים ושווי מזומנים",
              "השקעות לזמן קצר ופיקדונות",
              "לקוחות נטו",
              "חייבים ויתרות חובה",
              "מלאי",
          ]
      )
      gap = ca - ca_parts
      if abs(gap) > 1.0:
        others_to_insert.append(
            make_other(
                "אחר (נכסים שוטפים)",
                gap,
                'סה"כ נכסים שוטפים',
                "אחר (בקרת פער)",
            )
        )

    nca = get_v('סה"כ נכסים בלתי שוטפים')
    if nca is not None:
      nca_parts = sum(
          get_v(k) or 0.0
          for k in [
              "רכוש קבוע נטו",
              "נכסי זכות שימוש (IFRS 16)",
              "נכסים לא מוחשיים ומוניטין",
              "השקעות בחברות כלולות",
              "מסים נדחים (נכס)",
          ]
      )
      gap = nca - nca_parts
      if abs(gap) > 1.0:
        others_to_insert.append(
            make_other(
                "אחר (נכסים בלתי שוטפים)",
                gap,
                'סה"כ נכסים בלתי שוטפים',
                "אחר (בקרת פער)",
            )
        )

    assets = get_v("סך הנכסים (המאזן)")
    if assets is not None and ca is not None and nca is not None:
      gap = assets - (ca + nca)
      if abs(gap) > 1.0:
        others_to_insert.append(
            make_other(
                "אחר (סך נכסים)", gap, "סך הנכסים (המאזן)", "אחר (בקרת פער)"
            )
        )

    cl = get_v('סה"כ התחייבויות שוטפות')
    if cl is not None:
      cl_parts = sum(
          get_v(k) or 0.0
          for k in [
              "אשראי לזמן קצר וחלויות שוטפות",
              "התחייבויות חכירה שוטפות",
              "ספקים וזכאים",
          ]
      )
      gap = cl - cl_parts
      if abs(gap) > 1.0:
        others_to_insert.append(
            make_other(
                "אחר (התחייבויות שוטפות)",
                gap,
                'סה"כ התחייבויות שוטפות',
                "אחר (בקרת פער)",
            )
        )

    ncl = get_v('סה"כ התחייבויות בלתי שוטפות')
    if ncl is not None:
      ncl_parts = sum(
          get_v(k) or 0.0
          for k in [
              'הלוואות ואג"ח לזמן ארוך',
              "התחייבויות חכירה לזמן ארוך",
          ]
      )
      gap = ncl - ncl_parts
      if abs(gap) > 1.0:
        others_to_insert.append(
            make_other(
                "אחר (התחייבויות בלתי שוטפות)",
                gap,
                'סה"כ התחייבויות בלתי שוטפות',
                "אחר (בקרת פער)",
            )
        )

  elif sec_key == "income":
    gp = get_v("רווח גולמי")
    rev = get_v("מכירות נטו")
    cogs = get_v("עלות המכירות")
    if gp is not None and rev is not None and cogs is not None:
      gap = gp - (rev + cogs)
      if abs(gap) > 1.0:
        others_to_insert.append(
            make_other(
                "אחר (עלות מכירות / רווח גולמי)",
                gap,
                "רווח גולמי",
                "אחר - בקרת פער",
            )
        )

    op = get_v("רווח תפעולי")
    if gp is not None and op is not None:
      op_bridge = gp + sum(
          get_v(k) or 0.0
          for k in [
              "הוצאות מכירה ושיווק",
              "הוצאות הנהלה וכלליות",
              "הכנסות (הוצאות) אחרות, נטו",
          ]
      )
      gap = op - op_bridge
      if abs(gap) > 1.0:
        others_to_insert.append(
            make_other(
                "הוצאות תפעוליות אחרות (מחושב)",
                gap,
                "רווח תפעולי",
                "אחר - בקרת פער",
            )
        )

    pbt = get_v("רווח לפני מס")
    if op is not None and pbt is not None:
      pbt_bridge = op + (get_v("הכנסות מימון") or 0.0) + (
          get_v("הוצאות מימון") or 0.0
      )
      gap = pbt - pbt_bridge
      if abs(gap) > 1.0:
        others_to_insert.append(
            make_other(
                "אחר (מימון / לפני מס)",
                gap,
                "רווח לפני מס",
                "אחר - בקרת פער",
            )
        )

    net_p = get_v("רווח נקי")
    tax = get_v("הוצאות מס")
    if pbt is not None and net_p is not None and tax is not None:
      gap = net_p - (pbt + tax)
      if abs(gap) > 1.0:
        others_to_insert.append(
            make_other(
                "אחר (מסים / רווח נקי)",
                gap,
                "רווח נקי",
                "אחר - בקרת פער",
            )
        )

  elif sec_key == "cashflow":
    beg_cash = get_v("מזומן לתחילת שנה")
    end_cash = get_v("מזומן לסוף שנה")
    chg_row = by_lbl.get('סה"כ גידול (ירידה) במזומן')

    if beg_cash is not None and end_cash is not None:
      computed_chg = end_cash - beg_cash
      if chg_row is not None:
        chg_row["value"] = computed_chg
        chg_row["source"] = "מחושב"
    else:
      computed_chg = get_v('סה"כ גידול (ירידה) במזומן')
      if chg_row is not None and chg_row.get("value") is not None:
        chg_row["source"] = "מחושב"

    ocf = get_v("תזרים מזומנים מפעילות שוטפת")
    icf = get_v("תזרים מזומנים מפעילות השקעה")
    fcf = get_v("תזרים מזומנים מפעילות מימון")
    fx = get_v("השפעת שינויים בשערי חליפין על יתרות מזומנים ושווי מזומנים")

    if computed_chg is not None and any(x is not None for x in (ocf, icf, fcf)):
      flows_sum = (ocf or 0.0) + (icf or 0.0) + (fcf or 0.0) + (fx or 0.0)
      gap = computed_chg - flows_sum
      if abs(gap) > 1.0:
        others_to_insert.append(
            make_other(
                "אחר (תזרים מזומנים)",
                gap,
                'סה"כ גידול (ירידה) במזומן',
                "אחר - בקרת פער",
            )
        )

  if not others_to_insert:
    return rows

  by_before = {}
  leftovers = []
  for item in others_to_insert:
    by_before.setdefault(item["_before"], []).append({
        k: v for k, v in item.items() if k != "_before"
    })

  result = []
  placed_keys = set()
  for r in rows:
    if r["label"] in by_before:
      result.extend(by_before[r["label"]])
      placed_keys.add(r["label"])
    result.append(r)

  for bef_lbl, items in by_before.items():
    if bef_lbl not in placed_keys:
      leftovers.extend(items)

  result.extend(leftovers)
  return result


def enrich_statements_with_yfinance(
    yearly_parsed: dict[str, dict],
    yf_data: dict,
) -> tuple[dict[str, dict], dict[str, list[str]]]:
  enriched = {
      y: {
          "income": [dict(r) for r in d.get("income", [])],
          "balance": [dict(r) for r in d.get("balance", [])],
          "cashflow": [dict(r) for r in d.get("cashflow", [])],
          "extra_tags": [dict(r) for r in d.get("extra_tags", [])],
      }
      for y, d in yearly_parsed.items()
  }

  filled_by_section: dict[str, set[str]] = {
      "income": set(),
      "balance": set(),
      "cashflow": set(),
  }

  y_stmts = yf_data.get("statements_by_year") or {}

  for yr, yr_dict in enriched.items():
    y_yr_data = y_stmts.get(yr) or {}
    scale = _detect_unit_scale_for_year(yr_dict, y_yr_data)

    for sec_key in ("income", "balance", "cashflow"):
      sec_yf_vals = y_yr_data.get(sec_key) or {}
      rows = yr_dict.get(sec_key, [])
      row_by_label = {r["label"]: r for r in rows}

      for r in rows:
        lbl = r["label"]
        if r.get("value") is None and lbl in sec_yf_vals:
          r["value"] = float(sec_yf_vals[lbl]) * scale
          r["source"] = "yfinance"
          filled_by_section[sec_key].add(lbl)

      ordered_rows = []
      used_labels = set()

      for schema_label, _, is_bold, top_line, _ in XBRL_TO_USER_SCHEMA[
          sec_key
      ]:
        if schema_label in row_by_label:
          ordered_rows.append(row_by_label[schema_label])
          used_labels.add(schema_label)
        elif schema_label in sec_yf_vals:
          ordered_rows.append({
              "label": schema_label,
              "value": float(sec_yf_vals[schema_label]) * scale,
              "source": "yfinance",
              "is_bold": is_bold,
              "top_line": top_line,
          })
          used_labels.add(schema_label)
          filled_by_section[sec_key].add(schema_label)

      for r in rows:
        if r["label"] not in used_labels:
          ordered_rows.append(r)
          used_labels.add(r["label"])

      yr_dict[sec_key] = _reconcile_section_with_other(sec_key, ordered_rows)

  return enriched, {k: sorted(list(v)) for k, v in filled_by_section.items()}


def _safe_div(num, den):
  if num is None or den is None or den == 0:
    return None
  return num / den


def _avg_with_prev(curr_val, prev_val):
  if curr_val is None:
    return None
  if prev_val is None:
    return curr_val
  return (curr_val + prev_val) / 2.0


def _fmt_num_plain(val) -> str:
  if val is None or pd.isna(val):
    return "לא זמין"
  if float(val) < 0:
    return f"({abs(float(val)):,.2f})"
  return f"{float(val):,.2f}"


def compute_financial_ratios(
    yearly_parsed: dict[str, dict],
    years_sorted_asc: list[str],
    market_price_by_year: dict[str, float] | None = None,
    dividend_per_share_by_year: dict[str, float] | None = None,
    yf_ticker: str | None = None,
    precomputed_yf_data: dict | None = None,
) -> tuple[dict[str, list[dict]], list[str]]:
  yf_data = (
      precomputed_yf_data
      if precomputed_yf_data is not None
      else fetch_yfinance_full_data(yf_ticker or "")
  )

  market_price_by_year = {
      **yf_data.get("prices", {}),
      **(market_price_by_year or {}),
  }
  dividend_per_share_by_year = {
      **yf_data.get("dividends", {}),
      **(dividend_per_share_by_year or {}),
  }

  raw_by_year: dict[str, dict] = {}
  for y in years_sorted_asc:
    sec_inc = {
        r["label"]: r["value"] for r in yearly_parsed.get(y, {}).get("income", [])
    }
    sec_bal = {
        r["label"]: r["value"] for r in yearly_parsed.get(y, {}).get("balance", [])
    }
    sec_cf = {
        r["label"]: r["value"] for r in yearly_parsed.get(y, {}).get("cashflow", [])
    }

    curr_assets = sec_bal.get('סה"כ נכסים שוטפים')
    inv = sec_bal.get("מלאי")
    cash = sec_bal.get("מזומנים ושווי מזומנים")
    curr_liab = sec_bal.get('סה"כ התחייבויות שוטפות')
    noncurr_liab = sec_bal.get('סה"כ התחייבויות בלתי שוטפות')
    liabilities = sec_bal.get('סה"כ התחייבויות')
    assets = sec_bal.get("סך הנכסים (המאזן)")
    equity = sec_bal.get('סה"כ הון עצמי')
    issued_cap = sec_bal.get("הון מניות נפרע")
    short_term_debt = sec_bal.get("אשראי לזמן קצר וחלויות שוטפות")
    long_term_debt = sec_bal.get('הלוואות ואג"ח לזמן ארוך')
    receivables = sec_bal.get("לקוחות נטו")
    payables = sec_bal.get("ספקים וזכאים")

    rev = sec_inc.get("מכירות נטו")
    cost_sales = sec_inc.get("עלות המכירות")
    gp = sec_inc.get("רווח גולמי")
    op_prof = sec_inc.get("רווח תפעולי")
    other_inc = sec_inc.get("הכנסות (הוצאות) אחרות, נטו")
    net_prof = sec_inc.get("רווח נקי")
    eps_direct = sec_inc.get("רווח (הפסד) בסיסי למניה")
    ocf = sec_cf.get("תזרים מזומנים מפעילות שוטפת")

    op_prof_adj = op_prof
    other_inc_used = 0.0
    if op_prof is not None and other_inc is not None and other_inc > 0:
      op_prof_adj = op_prof - other_inc
      other_inc_used = other_inc

    working_cap = None
    if curr_assets is not None and curr_liab is not None:
      working_cap = curr_assets - curr_liab

    quick_assets = None
    if curr_assets is not None:
      quick_assets = curr_assets - (inv if inv is not None else 0.0)

    debt_parts = [v for v in (short_term_debt, long_term_debt) if v is not None]
    debt = sum(debt_parts) if debt_parts else None

    raw_by_year[y] = {
        "curr_assets": curr_assets,
        "curr_liab": curr_liab,
        "noncurr_liab": noncurr_liab,
        "liabilities": liabilities,
        "inv": inv,
        "receivables": receivables,
        "payables": payables,
        "quick_assets": quick_assets,
        "working_cap": working_cap,
        "assets": assets,
        "equity": equity,
        "issued_cap": issued_cap,
        "debt": debt,
        "liquid_assets": cash,
        "ocf": ocf,
        "rev": rev,
        "cost_sales": cost_sales,
        "gp": gp,
        "op_prof": op_prof,
        "op_prof_adj": op_prof_adj,
        "other_inc_used": other_inc_used,
        "net_prof": net_prof,
        "eps_direct": eps_direct,
    }

  ratios_by_year: dict[str, list[dict]] = {y: [] for y in years_sorted_asc}

  for idx, y in enumerate(years_sorted_asc):
    cur = raw_by_year[y]
    prev = raw_by_year[years_sorted_asc[idx - 1]] if idx > 0 else {}
    prev_yr_lbl = years_sorted_asc[idx - 1] if idx > 0 else None

    avg_curr_liab = _avg_with_prev(cur["curr_liab"], prev.get("curr_liab"))
    avg_noncurr_liab = _avg_with_prev(cur["noncurr_liab"], prev.get("noncurr_liab"))
    avg_liabilities = _avg_with_prev(cur["liabilities"], prev.get("liabilities"))
    avg_assets = _avg_with_prev(cur["assets"], prev.get("assets"))
    avg_equity = _avg_with_prev(cur["equity"], prev.get("equity"))
    avg_issued_cap = _avg_with_prev(cur["issued_cap"], prev.get("issued_cap"))
    avg_receivables = _avg_with_prev(cur["receivables"], prev.get("receivables"))
    avg_inventory = _avg_with_prev(cur["inv"], prev.get("inv"))
    avg_payables = _avg_with_prev(cur["payables"], prev.get("payables"))

    purchases = None
    if cur["cost_sales"] is not None and cur["inv"] is not None:
      if prev.get("inv") is not None:
        purchases = cur["cost_sales"] + cur["inv"] - prev["inv"]

    receivable_turnover = _safe_div(cur["rev"], avg_receivables)
    receivable_days = _safe_div(avg_receivables, cur["rev"])
    if receivable_days is not None:
      receivable_days *= 365

    inventory_turnover = _safe_div(cur["cost_sales"], avg_inventory)
    inventory_days = _safe_div(avg_inventory, cur["cost_sales"])
    if inventory_days is not None:
      inventory_days *= 365

    payable_turnover = _safe_div(purchases, avg_payables)
    payable_days = _safe_div(avg_payables, purchases)
    if payable_days is not None:
      payable_days *= 365

    operating_cycle = None
    if receivable_days is not None and inventory_days is not None:
      operating_cycle = receivable_days + inventory_days

    cash_cycle = None
    if operating_cycle is not None and payable_days is not None:
      cash_cycle = operating_cycle - payable_days

    eps_is_direct = cur["eps_direct"] is not None
    eps_val = cur["eps_direct"]
    if eps_val is None and cur["net_prof"] is not None and avg_issued_cap:
      eps_val = _safe_div(cur["net_prof"], avg_issued_cap)

    price = market_price_by_year.get(y)
    div_ps = dividend_per_share_by_year.get(y)

    pe_ratio = _safe_div(price, eps_val)
    div_yield = _safe_div(div_ps, price)

    def avg_detail(name: str, cur_v, prev_v, avg_v, src_doc: str):
      if prev_v is None:
        return (
            f"{name} ({y}): {_fmt_num_plain(cur_v)} [דוח {src_doc}; אין שנת"
            " בסיס קודמת לממוצע]"
        )
      return (
          f"ממוצע {name} ({prev_yr_lbl}-{y}): ({_fmt_num_plain(prev_v)} +"
          f" {_fmt_num_plain(cur_v)}) / 2 = {_fmt_num_plain(avg_v)} [דוח"
          f" {src_doc}]"
      )

    inv_used = cur["inv"] if cur["inv"] is not None else 0.0
    op_num_line = (
        f"רווח תפעולי מותאם: {_fmt_num_plain(cur['op_prof_adj'])} [דוח רווח"
        f" והפסד: {_fmt_num_plain(cur['op_prof'])} בניכוי הכנסות אחרות"
        f" {_fmt_num_plain(cur['other_inc_used'])}]"
        if cur["other_inc_used"] > 0
        else f"רווח תפעולי: {_fmt_num_plain(cur['op_prof'])} [דוח רווח והפסד]"
    )
    eps_detail = (
        f"רווח בסיסי למניה ישיר: {_fmt_num_plain(eps_val)} [דוח רווח והפסד]"
        if eps_is_direct
        else (
            f"רווח נקי: {_fmt_num_plain(cur['net_prof'])} [דוח רווח והפסד] /"
            f" {avg_detail('הון מניות נפרע', cur['issued_cap'], prev.get('issued_cap'), avg_issued_cap, 'מאזן')}"
        )
    )

    ratios_by_year[y] = [
        # --- קבוצה 1: יחסי נזילות ---
        {
            "label": "יחס שוטף",
            "value": _safe_div(cur["curr_assets"], cur["curr_liab"]),
            "source": "מחושב",
            "is_bold": False,
            "top_line": False,
            "is_pct": False,
            "group": "יחסי נזילות",
            "formula": 'סה"כ נכסים שוטפים / סה"כ התחייבויות שוטפות',
            "inputs": [
                f'סה"כ נכסים שוטפים: {_fmt_num_plain(cur["curr_assets"])} [דוח מאזן]',
                f'סה"כ התחייבויות שוטפות: {_fmt_num_plain(cur["curr_liab"])} [דוח מאזן]',
            ],
        },
        {
            "label": "יחס מהיר",
            "value": _safe_div(cur["quick_assets"], cur["curr_liab"]),
            "source": "מחושב",
            "is_bold": False,
            "top_line": False,
            "is_pct": False,
            "group": "יחסי נזילות",
            "formula": '(סה"כ נכסים שוטפים - מלאי) / סה"כ התחייבויות שוטפות',
            "inputs": [
                f'סה"כ נכסים שוטפים: {_fmt_num_plain(cur["curr_assets"])} [דוח מאזן]',
                f"מלאי: {_fmt_num_plain(inv_used)} [דוח מאזן]",
                f'נכסים מהירים: {_fmt_num_plain(cur["quick_assets"])} [מחושב]',
                f'סה"כ התחייבויות שוטפות: {_fmt_num_plain(cur["curr_liab"])} [דוח מאזן]',
            ],
        },
        {
            "label": "הון חוזר",
            "value": cur["working_cap"],
            "source": "מחושב",
            "is_bold": False,
            "top_line": False,
            "is_pct": False,
            "group": "יחסי נזילות",
            "formula": 'סה"כ נכסים שוטפים - סה"כ התחייבויות שוטפות',
            "inputs": [
                f'סה"כ נכסים שוטפים: {_fmt_num_plain(cur["curr_assets"])} [דוח מאזן]',
                f'סה"כ התחייבויות שוטפות: {_fmt_num_plain(cur["curr_liab"])} [דוח מאזן]',
            ],
        },
        {
            "label": "שיעור הון חוזר",
            "value": _safe_div(cur["working_cap"], cur["assets"]),
            "source": "מחושב",
            "is_bold": False,
            "top_line": False,
            "is_pct": True,
            "group": "יחסי נזילות",
            "formula": "(הון חוזר / סך הנכסים) × 100%",
            "inputs": [
                f'הון חוזר: {_fmt_num_plain(cur["working_cap"])} [מחושב ממאזן]',
                f'סך הנכסים: {_fmt_num_plain(cur["assets"])} [דוח מאזן]',
            ],
        },
        {
            "label": "רמת נזילות מידית",
            "value": _safe_div(cur["liquid_assets"], cur["curr_liab"]),
            "source": "מחושב",
            "is_bold": False,
            "top_line": False,
            "is_pct": True,
            "group": "יחסי נזילות",
            "formula": '(מזומנים ושווי מזומנים / סה"כ התחייבויות שוטפות) × 100%',
            "inputs": [
                f'מזומנים ושווי מזומנים: {_fmt_num_plain(cur["liquid_assets"])} [דוח מאזן]',
                f'סה"כ התחייבויות שוטפות: {_fmt_num_plain(cur["curr_liab"])} [דוח מאזן]',
            ],
        },
        {
            "label": 'שיעור תזמ"ז',
            "value": _safe_div(cur["ocf"], avg_curr_liab),
            "source": "מחושב",
            "is_bold": False,
            "top_line": False,
            "is_pct": True,
            "group": "יחסי נזילות",
            "formula": "(תזרים מזומנים מפעילות שוטפת / ממוצע התחייבויות שוטפות) × 100%",
            "inputs": [
                f'תזרים מזומנים מפעילות שוטפת: {_fmt_num_plain(cur["ocf"])} [דוח תזרים מזומנים]',
                avg_detail(
                    'התחייבויות שוטפות',
                    cur["curr_liab"],
                    prev.get("curr_liab"),
                    avg_curr_liab,
                    "מאזן",
                ),
            ],
        },
        # --- קבוצה 2: יחסי רווחיות ---
        {
            "label": "שיעור רווח גולמי",
            "value": _safe_div(cur["gp"], cur["rev"]),
            "source": "מחושב",
            "is_bold": True,
            "top_line": True,
            "is_pct": True,
            "group": "יחסי רווחיות",
            "formula": "(רווח גולמי / מכירות נטו) × 100%",
            "inputs": [
                f'רווח גולמי: {_fmt_num_plain(cur["gp"])} [דוח רווח והפסד]',
                f'מכירות נטו: {_fmt_num_plain(cur["rev"])} [דוח רווח והפסד]',
            ],
        },
        {
            "label": "שיעור רווח תפעולי",
            "value": _safe_div(cur["op_prof_adj"], cur["rev"]),
            "source": "מחושב",
            "is_bold": False,
            "top_line": False,
            "is_pct": True,
            "group": "יחסי רווחיות",
            "formula": "(רווח תפעולי / מכירות נטו) × 100%",
            "inputs": [
                op_num_line,
                f'מכירות נטו: {_fmt_num_plain(cur["rev"])} [דוח רווח והפסד]',
            ],
        },
        {
            "label": "שיעור רווח נקי",
            "value": _safe_div(cur["net_prof"], cur["rev"]),
            "source": "מחושב",
            "is_bold": False,
            "top_line": False,
            "is_pct": True,
            "group": "יחסי רווחיות",
            "formula": "(רווח נקי / מכירות נטו) × 100%",
            "inputs": [
                f'רווח נקי: {_fmt_num_plain(cur["net_prof"])} [דוח רווח והפסד]',
                f'מכירות נטו: {_fmt_num_plain(cur["rev"])} [דוח רווח והפסד]',
            ],
        },
        {
            "label": "תשואה על הנכסים (ROA)",
            "value": _safe_div(cur["net_prof"], avg_assets),
            "source": "מחושב",
            "is_bold": False,
            "top_line": False,
            "is_pct": True,
            "group": "יחסי רווחיות",
            "formula": "(רווח נקי / ממוצע סך הנכסים) × 100%",
            "inputs": [
                f'רווח נקי: {_fmt_num_plain(cur["net_prof"])} [דוח רווח והפסד]',
                avg_detail(
                    "סך הנכסים",
                    cur["assets"],
                    prev.get("assets"),
                    avg_assets,
                    "מאזן",
                ),
            ],
        },
        {
            "label": "תשואה על ההון העצמי (ROE)",
            "value": _safe_div(cur["net_prof"], avg_equity),
            "source": "מחושב",
            "is_bold": False,
            "top_line": False,
            "is_pct": True,
            "group": "יחסי רווחיות",
            "formula": "(רווח נקי / ממוצע הון עצמי) × 100%",
            "inputs": [
                f'רווח נקי: {_fmt_num_plain(cur["net_prof"])} [דוח רווח והפסד]',
                avg_detail(
                    "הון עצמי",
                    cur["equity"],
                    prev.get("equity"),
                    avg_equity,
                    "מאזן",
                ),
            ],
        },
        {
            "label": "רווח למניה (EPS)",
            "value": eps_val,
            "source": "XBRL / מחושב",
            "is_bold": False,
            "top_line": False,
            "is_pct": False,
            "group": "יחסי רווחיות",
            "formula": (
                "רווח בסיסי למניה מדווח (או רווח נקי / ממוצע הון מניות נפרע)"
            ),
            "inputs": [eps_detail],
        },
        {
            "label": "מכפיל רווח (מבוסס yfinance)",
            "value": pe_ratio,
            "source": "מחושב + yfinance",
            "is_bold": False,
            "top_line": False,
            "is_pct": False,
            "group": "יחסי רווחיות",
            "formula": "מחיר מניה סוף שנה / רווח למניה (EPS)",
            "inputs": [
                f"מחיר מניה ({y}): {_fmt_num_plain(price)} [yfinance]",
                f"רווח למניה (EPS): {_fmt_num_plain(eps_val)} [דוח רווח והפסד / מחושב]",
            ],
        },
        {
            "label": "תשואת דיבידנד (מבוסס yfinance)",
            "value": div_yield,
            "source": "yfinance",
            "is_bold": False,
            "top_line": False,
            "is_pct": True,
            "group": "יחסי רווחיות",
            "formula": "(דיבידנד שנתי למניה / מחיר מניה סוף שנה) × 100%",
            "inputs": [
                f"דיבידנד שנתי למניה ({y}): {_fmt_num_plain(div_ps)} [yfinance]",
                f"מחיר מניה ({y}): {_fmt_num_plain(price)} [yfinance]",
            ],
        },
        # --- קבוצה 3: יחסי מבנה ההון ---
        {
            "label": "יחס חוב להון עצמי",
            "value": _safe_div(cur["debt"], cur["equity"]),
            "source": "מחושב",
            "is_bold": True,
            "top_line": True,
            "is_pct": False,
            "group": "יחסי מבנה ההון",
            "formula": "חוב פיננסי / הון עצמי",
            "inputs": [
                f'חוב פיננסי: {_fmt_num_plain(cur["debt"])} [אשראי וחלויות שוטפות + הלוואות ואג״ח לזמן ארוך]',
                f'הון עצמי: {_fmt_num_plain(cur["equity"])} [דוח מאזן]',
            ],
        },
        {
            "label": "יחס התחייבויות להון עצמי",
            "value": _safe_div(cur["liabilities"], cur["equity"]),
            "source": "מחושב",
            "is_bold": False,
            "top_line": False,
            "is_pct": False,
            "group": "יחסי מבנה ההון",
            "formula": "סה״כ התחייבויות / הון עצמי",
            "inputs": [
                f'סך התחייבויות: {_fmt_num_plain(cur["liabilities"])} [דוח מאזן]',
                f'הון עצמי: {_fmt_num_plain(cur["equity"])} [דוח מאזן]',
            ],
        },
        {
            "label": "יחס חוב לסך הנכסים",
            "value": _safe_div(cur["debt"], cur["assets"]),
            "source": "מחושב",
            "is_bold": False,
            "top_line": False,
            "is_pct": True,
            "group": "יחסי מבנה ההון",
            "formula": "(חוב פיננסי / סך הנכסים) × 100%",
            "inputs": [
                f'חוב פיננסי: {_fmt_num_plain(cur["debt"])} [דוח מאזן]',
                f'סך הנכסים: {_fmt_num_plain(cur["assets"])} [דוח מאזן]',
            ],
        },
        {
            "label": "יחס התחייבויות לסך הנכסים",
            "value": _safe_div(cur["liabilities"], cur["assets"]),
            "source": "מחושב",
            "is_bold": False,
            "top_line": False,
            "is_pct": True,
            "group": "יחסי מבנה ההון",
            "formula": "(סה״כ התחייבויות / סך הנכסים) × 100%",
            "inputs": [
                f'סך התחייבויות: {_fmt_num_plain(cur["liabilities"])} [דוח מאזן]',
                f'סך הנכסים: {_fmt_num_plain(cur["assets"])} [דוח מאזן]',
            ],
        },
        {
            "label": "יחס הון עצמי לסך הנכסים",
            "value": _safe_div(cur["equity"], cur["assets"]),
            "source": "מחושב",
            "is_bold": False,
            "top_line": False,
            "is_pct": True,
            "group": "יחסי מבנה ההון",
            "formula": "(הון עצמי / סך הנכסים) × 100%",
            "inputs": [
                f'הון עצמי: {_fmt_num_plain(cur["equity"])} [דוח מאזן]',
                f'סך הנכסים: {_fmt_num_plain(cur["assets"])} [דוח מאזן]',
            ],
        },
        # --- קבוצה 4: יעילות תפעולית ---
        {
            "label": "מחזור לקוחות",
            "value": receivable_turnover,
            "source": "מחושב",
            "is_bold": True,
            "top_line": True,
            "is_pct": False,
            "group": "יחסי יעילות תפעולית",
            "formula": "מכירות נטו / ממוצע יתרת לקוחות",
            "inputs": [
                f'מכירות נטו: {_fmt_num_plain(cur["rev"])} [דוח רווח והפסד]',
                avg_detail("לקוחות נטו", cur["receivables"], prev.get("receivables"), avg_receivables, "מאזן"),
            ],
        },
        {
            "label": "ימי לקוחות",
            "value": receivable_days,
            "source": "מחושב",
            "is_bold": False,
            "top_line": False,
            "is_pct": False,
            "group": "יחסי יעילות תפעולית",
            "formula": "(ממוצע יתרת לקוחות / מכירות נטו) × 365",
            "inputs": [
                avg_detail("לקוחות נטו", cur["receivables"], prev.get("receivables"), avg_receivables, "מאזן"),
                f'מכירות נטו: {_fmt_num_plain(cur["rev"])} [דוח רווח והפסד]',
            ],
        },
        {
            "label": "מחזור מלאי",
            "value": inventory_turnover,
            "source": "מחושב",
            "is_bold": False,
            "top_line": False,
            "is_pct": False,
            "group": "יחסי יעילות תפעולית",
            "formula": "עלות המכירות / ממוצע מלאי",
            "inputs": [
                f'עלות המכירות: {_fmt_num_plain(cur["cost_sales"])} [דוח רווח והפסד]',
                avg_detail("מלאי", cur["inv"], prev.get("inv"), avg_inventory, "מאזן"),
            ],
        },
        {
            "label": "ימי מלאי",
            "value": inventory_days,
            "source": "מחושב",
            "is_bold": False,
            "top_line": False,
            "is_pct": False,
            "group": "יחסי יעילות תפעולית",
            "formula": "(ממוצע מלאי / עלות המכירות) × 365",
            "inputs": [
                avg_detail("מלאי", cur["inv"], prev.get("inv"), avg_inventory, "מאזן"),
                f'עלות המכירות: {_fmt_num_plain(cur["cost_sales"])} [דוח רווח והפסד]',
            ],
        },
        {
            "label": "מחזור ספקים",
            "value": payable_turnover,
            "source": "מחושב",
            "is_bold": False,
            "top_line": False,
            "is_pct": False,
            "group": "יחסי יעילות תפעולית",
            "formula": "רכישות / ממוצע יתרת ספקים",
            "inputs": [
                f'רכישות משוערכות: {_fmt_num_plain(purchases)} [עלות מכירות + מלאי סוף שנה - מלאי תחילת שנה]',
                avg_detail("ספקים וזכאים", cur["payables"], prev.get("payables"), avg_payables, "מאזן"),
            ],
        },
        {
            "label": "ימי ספקים",
            "value": payable_days,
            "source": "מחושב",
            "is_bold": False,
            "top_line": False,
            "is_pct": False,
            "group": "יחסי יעילות תפעולית",
            "formula": "(ממוצע יתרת ספקים / רכישות) × 365",
            "inputs": [
                avg_detail("ספקים וזכאים", cur["payables"], prev.get("payables"), avg_payables, "מאזן"),
                f'רכישות משוערכות: {_fmt_num_plain(purchases)} [עלות מכירות + מלאי סוף שנה - מלאי תחילת שנה]',
            ],
        },
        {
            "label": "מחזור תפעולי",
            "value": operating_cycle,
            "source": "מחושב",
            "is_bold": False,
            "top_line": False,
            "is_pct": False,
            "group": "יחסי יעילות תפעולית",
            "formula": "ימי לקוחות + ימי מלאי",
            "inputs": [
                f"ימי לקוחות: {_fmt_num_plain(receivable_days)}",
                f"ימי מלאי: {_fmt_num_plain(inventory_days)}",
            ],
        },
        {
            "label": "מחזור מזומנים",
            "value": cash_cycle,
            "source": "מחושב",
            "is_bold": False,
            "top_line": False,
            "is_pct": False,
            "group": "יחסי יעילות תפעולית",
            "formula": "ימי מלאי + ימי לקוחות - ימי ספקים",
            "inputs": [
                f"ימי מלאי: {_fmt_num_plain(inventory_days)}",
                f"ימי לקוחות: {_fmt_num_plain(receivable_days)}",
                f"ימי ספקים: {_fmt_num_plain(payable_days)}",
            ],
        },
    ]

  return ratios_by_year, []