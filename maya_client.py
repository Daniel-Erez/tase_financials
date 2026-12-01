from datetime import date
from io import BytesIO
import re
import requests


class MayaClient:

  def __init__(self):
    self.last_error = None

  @staticmethod
  def extract_id_from_url(url_or_id: str) -> str | None:
    """גוזר את מזהה החברה מתוך כתובת URL של מאיה או מקבל ID מספרי ישירות"""
    clean = url_or_id.strip()
    if not clean:
      return None
    if clean.isdigit():
      return clean

    param_match = re.search(r"companyId=(\d+)", clean, re.IGNORECASE)
    if param_match:
      return param_match.group(1)

    path_match = re.search(r"(?:company|companies)/(\d+)", clean, re.IGNORECASE)
    if path_match:
      return path_match.group(1)

    return None

  @staticmethod
  def get_reports_page_url(company_id: str) -> str:
    """מחזיר את כתובת עמוד הדוחות הכספיים במאיה עד התאריך הנוכחי"""
    today_str = date.today().isoformat()
    return (
        "https://maya.tase.co.il/he/reports/companies"
        f"?fromDate=2000-01-01&toDate={today_str}"
        f"&isPriority=false&isTradeHalt=false&by=company&companyId={company_id}"
        "&eventsIds%5B%5D=101"
    )

  def download_xbrl_from_url(self, file_url: str) -> BytesIO | None:
    """מוריד ישירות קובץ XBRL מתוך כתובת mayafiles.tase.co.il"""
    clean_url = file_url.strip()
    if not clean_url:
      return None

    self.last_error = None
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/124.0.0.0 Safari/537.36"
        ),
        "Accept": "application/xml,text/xml,application/octet-stream,*/*",
    }

    try:
      resp = requests.get(clean_url, headers=headers, timeout=40)
      if resp.status_code == 200 and resp.content:
        return BytesIO(resp.content)
      self.last_error = f"שרת הקבצים החזיר סטטוס {resp.status_code}"
    except Exception as e:
      self.last_error = f"שגיאה בהורדת הקובץ: {e}"
    return None