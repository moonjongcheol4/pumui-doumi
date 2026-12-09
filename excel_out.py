"""에듀파인 품목내역 업로드용 엑셀 만들기 (원래 양식 파일에 값만 채움)."""
import os
import re
import sys
from datetime import datetime

import warnings

import openpyxl

warnings.filterwarnings("ignore", message="Workbook contains no default style")



def resource_path(*parts):
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, *parts)




def safe_filename(text: str) -> str:
    text = re.sub(r"[^0-9A-Za-z가-힣ㄱ-ㅎㅏ-ㅣ _.\-]", "", text or "").strip()
    return re.sub(r"\s+", " ", text)[:40] or "품목내역"


XLS_TEMPLATE = resource_path("template", "품목내역통합.xls")
XLS_COLS = ["내용", "규격", "단위", "수량", "예상단가"]     # 에듀파인 '품목내역(통합)' 양식 순서


def save_excel(rows, folder, business=""):
    """에듀파인 '품목내역(통합)' 양식(.xls, 시트 이름 '품목내역')을 복사해 2번째 줄부터 품목을 채운다.
    에듀파인은 이 양식만 읽는다 (시트 이름·형식이 다르면 '처리할 Sheet가 없습니다')."""
    import xlrd
    import xlwt
    from xlutils.copy import copy as xl_copy

    stamp = datetime.now().strftime("%Y%m%d_%H%M")
    name = f"품목내역_{safe_filename(business) if business else '품의'}_{stamp}.xls"
    path = os.path.join(folder, name)

    src = xlrd.open_workbook(XLS_TEMPLATE, formatting_info=True)
    rs = src.sheet_by_index(0)
    wb = xl_copy(src)
    ws = wb.get_sheet(0)
    num = xlwt.easyxf(num_format_str="#,##0")
    # 양식에 남아 있는 예시 줄(2번째 줄부터) 지우기
    for r in range(1, max(rs.nrows, 2)):
        for c in range(len(XLS_COLS)):
            ws.write(r, c, "")
    for i, row in enumerate(rows, start=1):
        ws.write(i, 0, row.name)
        ws.write(i, 1, row.spec or "")
        ws.write(i, 2, row.unit or "개")
        ws.write(i, 3, int(row.qty))
        ws.write(i, 4, int(row.price), num)
    wb.save(path)
    return path


# ------------------------------------------------------------------
# 직접 작성한 품목내역 엑셀 불러오기 + 금액 검토
# ------------------------------------------------------------------
HEADERS = {"순번": "no", "내용": "name", "S2B물품번호": "s2b", "규격": "spec", "수량": "qty",
           "단위": "unit", "예상단가": "price", "예상금액": "amount", "수수료": "fee"}


def _num(v):
    if v is None or v == "":
        return None
    if isinstance(v, (int, float)):
        return int(round(v))
    s = "".join(ch for ch in str(v) if ch.isdigit() or ch in "-.")
    try:
        return int(round(float(s)))
    except ValueError:
        return None


class _Grid:
    """.xls와 .xlsx를 같은 방법으로 읽기 위한 작은 도우미 (1부터 세는 줄·칸 번호)"""
    def __init__(self, path):
        if path.lower().endswith(".xls"):
            import xlrd
            sh = xlrd.open_workbook(path).sheet_by_index(0)
            self.max_row, self.max_column = sh.nrows, sh.ncols
            self._get = lambda r, c: sh.cell_value(r - 1, c - 1) if r <= sh.nrows and c <= sh.ncols else None
        else:
            ws = openpyxl.load_workbook(path, data_only=True).worksheets[0]
            self.max_row, self.max_column = ws.max_row, ws.max_column
            self._get = lambda r, c: ws.cell(r, c).value

    def value(self, r, c):
        v = self._get(r, c)
        return None if v == "" else v


def load_excel(path):
    """→ (rows, issues)  rows는 core.Row 목록, issues는 검토 결과 문장 목록"""
    import core
    ws = _Grid(path)
    header_row, cols = None, {}
    for r in range(1, min(ws.max_row, 15) + 1):
        found = {}
        for c in range(1, min(ws.max_column, 30) + 1):
            v = str(ws.value(r, c) or "").replace("*", "").replace(" ", "").strip()
            if v in HEADERS:
                found[HEADERS[v]] = c
        if "name" in found and ("price" in found or "amount" in found):
            header_row, cols = r, found
            break
    if not header_row:
        raise ValueError("품목내역 양식이 아닌 것 같습니다. ('내용', '예상단가' 같은 제목 줄을 찾지 못했어요)")

    rows, issues = [], []
    for r in range(header_row + 1, ws.max_row + 1):
        get = lambda k: ws.value(r, cols[k]) if k in cols else None
        name = str(get("name") or "").strip()
        qty, price, amount = _num(get("qty")), _num(get("price")), _num(get("amount"))
        if not name and not qty and not price and not amount:
            continue
        line = len(rows) + 1
        label = f"{line}번 줄({name or '이름 없음'})"
        if not name:
            issues.append(f"{label}: '내용'(품명)이 비어 있습니다.")
        if not qty:
            issues.append(f"{label}: 수량이 비어 있어 1로 넣었습니다.")
            qty = 1
        if price is None and amount is not None:
            price = amount // qty if amount % qty == 0 else round(amount / qty)
            issues.append(f"{label}: 예상단가가 비어 있어 금액÷수량으로 {price:,}원을 넣었습니다.")
        price = price or 0
        if amount is not None and amount != qty * price:
            issues.append(f"{label}: 수량×단가 = {qty * price:,}원인데 예상금액은 {amount:,}원입니다. "
                          f"(에듀파인은 수량×단가로 계산하니 확인해 주세요)")
        if price <= 0:
            issues.append(f"{label}: 단가가 0원입니다.")
        if not str(get("unit") or "").strip():
            issues.append(f"{label}: 단위가 비어 있습니다.")
        kind = "ship" if "배송" in name or "택배" in name else "item"
        rows.append(core.Row(kind=kind, name=name, short=name, spec=str(get("spec") or "").strip(),
                             s2b=str(get("s2b") or "").strip(), qty=qty,
                             unit=str(get("unit") or "개").strip() or "개", price=price))
    if not rows:
        raise ValueError("엑셀에 품목이 없습니다.")
    return rows, issues
