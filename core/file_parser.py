"""
XLS/XLSX 파일 파싱 모듈.
정기시험·수행평가 파일에서 반별 학생 점수를 추출한다.
반환값: {반번호(int): {학생번호(int): 점수(float)}}
"""
from __future__ import annotations
import os
from typing import Dict

try:
    import openpyxl
    _HAS_OPENPYXL = True
except ImportError:
    _HAS_OPENPYXL = False

try:
    import xlrd
    _HAS_XLRD = True
except ImportError:
    _HAS_XLRD = False


ScoreMap = Dict[int, Dict[int, float]]


def parse_score_file(filepath: str) -> ScoreMap:
    """
    정기시험 또는 수행평가 파일을 읽어 점수 사전을 반환한다.
    {반번호: {학생번호: 점수}}
    """
    ext = os.path.splitext(filepath)[1].lower()
    if ext in (".xlsx", ".xlsm"):
        return _parse_openpyxl(filepath)
    elif ext == ".xls":
        return _parse_xlrd(filepath)
    else:
        raise ValueError(f"지원하지 않는 파일 형식입니다: {ext}")


# ── openpyxl 경로 (xlsx) ──────────────────────────────────────────────────────

def _parse_openpyxl(filepath: str) -> ScoreMap:
    if not _HAS_OPENPYXL:
        raise ImportError("openpyxl 패키지가 설치되어 있지 않습니다.")
    wb = openpyxl.load_workbook(filepath, data_only=True)
    ws = wb.active
    rows = [
        [ws.cell(row=r, column=c).value for c in range(1, ws.max_column + 1)]
        for r in range(1, ws.max_row + 1)
    ]
    return _extract_scores(rows)


# ── xlrd 경로 (xls) ───────────────────────────────────────────────────────────

def _parse_xlrd(filepath: str) -> ScoreMap:
    if not _HAS_XLRD:
        raise ImportError("xlrd 패키지가 설치되어 있지 않습니다.")
    wb = xlrd.open_workbook(filepath)
    ws = wb.sheet_by_index(0)
    rows = [ws.row_values(r) for r in range(ws.nrows)]
    return _extract_scores(rows)


# ── 공통 파싱 로직 ─────────────────────────────────────────────────────────────

def _extract_scores(rows: list) -> ScoreMap:
    """
    '반번호' 텍스트가 있는 헤더 행을 자동 감지한 뒤
    학생 점수 사전을 구성한다.
    """
    header_row_idx = _find_header_row(rows)
    if header_row_idx is None:
        raise ValueError("'반번호' 헤더를 찾을 수 없습니다. 파일 형식을 확인하세요.")

    header = rows[header_row_idx]
    # B열(index 1)부터 반 번호 추출
    class_numbers: list[int] = []
    for val in header[1:]:
        if val is None or str(val).strip() == "":
            break
        try:
            class_numbers.append(int(float(str(val).strip())))
        except ValueError:
            break

    if not class_numbers:
        raise ValueError("헤더 행에서 반 번호를 읽을 수 없습니다.")

    result: ScoreMap = {cn: {} for cn in class_numbers}

    for row in rows[header_row_idx + 1:]:
        if not row:
            continue
        cell_a = row[0]
        # 빈 행 건너뜀
        if cell_a is None or str(cell_a).strip() == "":
            continue
        # 열 A가 한글 텍스트이면 학생 데이터 종료 (응시생수, 총 점, 평 균 등)
        if _is_korean_label(str(cell_a).strip()):
            break
        student_num = _to_int(cell_a)
        if student_num is None:
            continue
        for col_offset, class_num in enumerate(class_numbers):
            col_idx = col_offset + 1
            if col_idx >= len(row):
                continue
            score = _to_float(row[col_idx])
            if score is not None:
                result[class_num][student_num] = score

    return result


def _is_korean_label(s: str) -> bool:
    """한글 문자가 포함된 문자열이면 True — 학생 번호 행이 아닌 요약 행으로 판단."""
    return any("가" <= c <= "힣" or "ㄱ" <= c <= "ㆎ" for c in s)


def _find_header_row(rows: list) -> int | None:
    for i, row in enumerate(rows):
        for cell in row:
            if cell is not None and "반번호" in str(cell):
                return i
    return None


def _to_int(val) -> int | None:
    if val is None:
        return None
    try:
        return int(float(str(val).strip()))
    except (ValueError, TypeError):
        return None


def _to_float(val) -> float | None:
    if val is None:
        return None
    s = str(val).strip()
    if s in ("", "-", "N/A"):
        return None
    # 점수 자리에 한글이 있으면 (전출·결시·미응시 등 모두) 제외
    if any("가" <= c <= "힣" or "ㄱ" <= c <= "ㆎ" for c in s):
        return None
    try:
        return float(s)
    except (ValueError, TypeError):
        return None
