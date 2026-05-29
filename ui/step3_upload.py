"""Step 3 — 평가별 XLS 파일 업로드 (드래그 앤 드롭 + 클릭 선택)."""
from __future__ import annotations
import os
import re
from tkinter import filedialog, messagebox
import customtkinter as ctk
from ui import theme as T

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

try:
    from tkinterdnd2 import DND_FILES
    _HAS_DND = True
except ImportError:
    _HAS_DND = False

# 기대 학과 목록 (순서 고정)
DEPTS = [
    "관광비즈니스과",
    "엔터테인먼트비즈니스과",
    "보건간호과",
    "금융경영과",
    "웹툰메이커스과",
]

_DROP_NORMAL_BG    = T.PRIMARY_LIGHT
_DROP_HOVER_BG     = "#DDD6FE"   # 드래그 오버 시 강조 (violet)
_DROP_NORMAL_BORDER = T.PRIMARY
_DROP_HOVER_BORDER  = T.PRIMARY_DARK


def _read_cell(filepath: str, row: int) -> str:
    """A열(col 1) 지정 행 값을 문자열로 반환."""
    ext = os.path.splitext(filepath)[1].lower()
    try:
        if ext in (".xlsx", ".xlsm") and _HAS_OPENPYXL:
            wb = openpyxl.load_workbook(filepath, data_only=True, read_only=True)
            val = wb.active.cell(row=row, column=1).value
            wb.close()
            return str(val).strip() if val else ""
        elif ext == ".xls" and _HAS_XLRD:
            wb = xlrd.open_workbook(filepath)
            val = wb.sheet_by_index(0).cell_value(row - 1, 0)
            return str(val).strip() if val else ""
    except Exception:
        pass
    return ""


def _detect_dept(filepath: str) -> str | None:
    """A3셀에서 학과명을 감지. 인식 불가 시 None."""
    a3 = _read_cell(filepath, 3)
    for dept in DEPTS:
        if dept in a3:
            return dept
    return None


def _meta_row(eval_name: str) -> int:
    """정기시험 → A4(row 4), 수행평가 → A5(row 5)."""
    return 4 if "정기시험" in eval_name else 5


def _parse_drop_paths(data: str) -> list[str]:
    """tkinterdnd2 event.data → 파일 경로 목록.
    Windows: {경로 포함 공백} 또는 공백구분 경로 형식 모두 처리."""
    paths = []
    for match in re.finditer(r'\{([^}]+)\}|(\S+)', data):
        path = match.group(1) or match.group(2)
        if path:
            paths.append(os.path.normpath(path))
    return paths


class Step3Frame(ctk.CTkFrame):
    def __init__(self, master, upload_needed: list[str], on_next, on_back):
        super().__init__(master, fg_color=T.BG_MAIN)
        self._upload_needed = upload_needed
        self._on_next = on_next
        self._on_back = on_back
        # {eval_name: {dept: filepath}}
        self._file_map: dict[str, dict[str, str]] = {}
        # {eval_name: {dept: (path_label, remove_btn)}}
        self._dept_widgets: dict[str, dict[str, tuple]] = {}
        # {eval_name: CTkLabel}  — 과목 일치 경고
        self._warn_labels: dict[str, ctk.CTkLabel] = {}
        # {eval_name: CTkFrame}  — 드롭 존 참조
        self._drop_zones: dict[str, ctk.CTkFrame] = {}
        # {eval_name: CTkLabel}  — 드롭 존 안내 레이블 참조
        self._drop_hint_labels: dict[str, ctk.CTkLabel] = {}
        self._build()

    # ── 전체 레이아웃 ─────────────────────────────────────────────────────────

    def _build(self):
        outer = ctk.CTkScrollableFrame(self, fg_color=T.BG_MAIN, corner_radius=0)
        outer.pack(fill="both", expand=True)

        hdr = ctk.CTkFrame(outer, fg_color=T.BG_CARD, corner_radius=T.RADIUS,
                           border_width=1, border_color=T.BORDER)
        hdr.pack(fill="x", padx=T.PAD_LG, pady=(T.PAD_LG, T.PAD_SM))

        _title = ctk.CTkFrame(hdr, fg_color="transparent")
        _title.pack(fill="x", padx=T.PAD_LG, pady=(T.PAD_LG, 4))
        ctk.CTkFrame(_title, width=4, height=26, fg_color=T.PRIMARY,
                     corner_radius=2).pack(side="left", padx=(0, T.PAD_SM))
        ctk.CTkLabel(_title, text="파일 업로드",
                     font=T.FONT_TITLE, text_color=T.TEXT_MAIN).pack(side="left")

        hint = ("드래그 앤 드롭 또는 클릭으로 파일을 선택하세요. 여러 파일을 한 번에 올릴 수 있습니다.\n"
                "A3셀의 학과명을 자동으로 인식하여 분류하며, 5개 학과 파일이 모두 제출되면 계산을 시작합니다.")
        ctk.CTkLabel(hdr, text=hint, font=T.FONT_BODY, text_color=T.TEXT_SUB,
                     justify="left").pack(anchor="w", padx=T.PAD_LG, pady=(0, T.PAD_LG))

        if not self._upload_needed:
            ctk.CTkLabel(outer,
                         text="업로드할 파일이 없습니다. 성적 계산 버튼을 눌러 진행하세요.",
                         font=T.FONT_BODY, text_color=T.TEXT_SUB).pack(pady=T.PAD_LG)
        else:
            for eval_name in self._upload_needed:
                self._file_map[eval_name] = {}
                self._dept_widgets[eval_name] = {}
                self._build_eval_section(outer, eval_name)

        btn_bar = ctk.CTkFrame(self, fg_color=T.BG_CARD,
                               border_width=1, border_color=T.BORDER, corner_radius=0)
        btn_bar.pack(fill="x", side="bottom")

        btn_inner = ctk.CTkFrame(btn_bar, fg_color="transparent")
        btn_inner.pack(fill="x", padx=T.PAD_LG, pady=T.PAD_MD)

        ctk.CTkButton(
            btn_inner, text="← 이전", font=T.FONT_BODY,
            fg_color=T.BG_MAIN, hover_color=T.PRIMARY_LIGHT,
            text_color=T.PRIMARY, border_width=1, border_color=T.BORDER,
            height=T.BTN_HEIGHT, corner_radius=T.BTN_RADIUS,
            command=self._on_back,
        ).pack(side="left")

        initial_state = "normal" if not self._upload_needed else "disabled"
        self._btn_calc = ctk.CTkButton(
            btn_inner, text="성적 계산  →", font=T.FONT_BODY,
            fg_color=T.PRIMARY, hover_color=T.PRIMARY_DARK,
            height=T.BTN_HEIGHT, corner_radius=T.BTN_RADIUS,
            command=self._on_calc_click,
            state=initial_state,
        )
        self._btn_calc.pack(side="right")

    # ── 평가별 섹션 ───────────────────────────────────────────────────────────

    def _build_eval_section(self, parent, eval_name: str):
        card = ctk.CTkFrame(parent, fg_color=T.BG_CARD, corner_radius=T.RADIUS,
                            border_width=1, border_color=T.BORDER)
        card.pack(fill="x", padx=T.PAD_LG, pady=(0, T.PAD_SM))

        ctk.CTkLabel(card, text=eval_name, font=T.FONT_H2,
                     text_color=T.TEXT_MAIN).pack(
            anchor="w", padx=T.PAD_LG, pady=(T.PAD_MD, T.PAD_SM))

        # ── 드롭 존 ───────────────────────────────────────────────────────────
        drop_zone = ctk.CTkFrame(
            card,
            fg_color=_DROP_NORMAL_BG,
            border_width=2, border_color=_DROP_NORMAL_BORDER,
            corner_radius=8, cursor="hand2",
        )
        drop_zone.pack(fill="x", padx=T.PAD_LG, pady=(0, T.PAD_SM))
        self._drop_zones[eval_name] = drop_zone

        dnd_text = ("▼  파일을 여기에 드래그 앤 드롭하거나 클릭하여 선택  (여러 파일 동시 가능)"
                    if _HAS_DND else
                    "클릭하여 파일 선택  (여러 파일 동시 가능)")
        hint_lbl = ctk.CTkLabel(drop_zone, text=dnd_text,
                                font=T.FONT_BODY, text_color=T.PRIMARY)
        hint_lbl.pack(pady=T.PAD_MD + 4)
        self._drop_hint_labels[eval_name] = hint_lbl

        # 클릭 → 파일 다이얼로그
        for w in (drop_zone, hint_lbl):
            w.bind("<Button-1>", lambda e, en=eval_name: self._pick_files(en))

        # DnD 등록
        if _HAS_DND:
            self._register_dnd(drop_zone, eval_name)
            self._register_dnd(hint_lbl, eval_name)

        # ── 학과별 상태 그리드 (가로 5열) ──────────────────────────────────────
        dept_area = ctk.CTkFrame(card, fg_color="transparent")
        dept_area.pack(fill="x", padx=T.PAD_LG, pady=(0, T.PAD_SM))

        for i, dept in enumerate(DEPTS):
            dept_area.grid_columnconfigure(i, weight=1)

            col = ctk.CTkFrame(dept_area, fg_color=T.BG_MAIN, corner_radius=6,
                               border_width=1, border_color=T.BORDER)
            col.grid(row=0, column=i, padx=3, pady=0, sticky="nsew")

            ctk.CTkLabel(col, text=dept, font=T.FONT_SMALL,
                         text_color=T.TEXT_MAIN, wraplength=140,
                         justify="center").pack(padx=T.PAD_SM, pady=(T.PAD_SM, 4))

            ctk.CTkFrame(col, height=1, fg_color=T.BORDER).pack(fill="x", padx=4)

            path_lbl = ctk.CTkLabel(col, text="✗  미제출",
                                    font=T.FONT_SMALL, text_color=T.DANGER,
                                    wraplength=140, justify="center")
            path_lbl.pack(padx=T.PAD_SM, pady=6)

            rm_btn = ctk.CTkButton(
                col, text="제거", width=60, height=24,
                font=T.FONT_SMALL,
                fg_color=T.DANGER_BG, hover_color=T.DANGER,
                text_color=T.DANGER, border_width=1, border_color=T.DANGER,
                corner_radius=4,
                command=lambda en=eval_name, d=dept: self._remove_file(en, d),
            )
            # rm_btn은 파일 업로드 시에만 표시
            self._dept_widgets[eval_name][dept] = (path_lbl, rm_btn)

        # 과목 일치 경고 레이블
        warn = ctk.CTkLabel(card, text="", font=T.FONT_SMALL,
                            text_color=T.WARNING, justify="left")
        warn.pack(anchor="w", padx=T.PAD_LG, pady=(4, T.PAD_SM))
        self._warn_labels[eval_name] = warn

    def _register_dnd(self, widget, eval_name: str):
        try:
            widget.drop_target_register(DND_FILES)
            widget.dnd_bind("<<Drop>>",
                            lambda e, en=eval_name: self._on_drop(e, en))
            widget.dnd_bind("<<DragEnter>>",
                            lambda e, en=eval_name: self._on_drag_enter(en))
            widget.dnd_bind("<<DragLeave>>",
                            lambda e, en=eval_name: self._on_drag_leave(en))
        except Exception:
            pass

    # ── 드래그 시각 피드백 ────────────────────────────────────────────────────

    def _on_drag_enter(self, eval_name: str):
        zone = self._drop_zones.get(eval_name)
        if zone:
            zone.configure(fg_color=_DROP_HOVER_BG, border_color=_DROP_HOVER_BORDER)
        lbl = self._drop_hint_labels.get(eval_name)
        if lbl:
            lbl.configure(text_color=T.PRIMARY_DARK)

    def _on_drag_leave(self, eval_name: str):
        zone = self._drop_zones.get(eval_name)
        if zone:
            zone.configure(fg_color=_DROP_NORMAL_BG, border_color=_DROP_NORMAL_BORDER)
        lbl = self._drop_hint_labels.get(eval_name)
        if lbl:
            lbl.configure(text_color=T.PRIMARY)

    def _on_drop(self, event, eval_name: str):
        self._on_drag_leave(eval_name)
        self._process_files(eval_name, _parse_drop_paths(event.data))

    # ── 클릭 선택 ─────────────────────────────────────────────────────────────

    def _pick_files(self, eval_name: str):
        paths = filedialog.askopenfilenames(
            title=f"{eval_name} — 파일 선택 (여러 파일 동시 가능)",
            filetypes=[("Excel 파일", "*.xls *.xlsx *.xlsm"), ("모든 파일", "*.*")],
        )
        if paths:
            self._process_files(eval_name, list(paths))

    # ── 파일 처리 (DnD / 클릭 공통) ──────────────────────────────────────────

    def _process_files(self, eval_name: str, paths: list[str]):
        unknown: list[str] = []
        for path in paths:
            dept = _detect_dept(path)
            if dept is None:
                unknown.append(os.path.basename(path))
            else:
                self._set_file(eval_name, dept, path)

        if unknown:
            names = "\n".join(f"  • {n}" for n in unknown)
            depts_str = "\n".join(f"  • {d}" for d in DEPTS)
            messagebox.showwarning(
                "학과 미인식",
                f"다음 파일의 A3셀에서 학과명을 인식하지 못했습니다:\n{names}\n\n"
                f"A3셀에 아래 학과명 중 하나가 포함되어야 합니다:\n{depts_str}",
            )

        self._check_consistency(eval_name)
        self._check_all_uploaded()

    def _set_file(self, eval_name: str, dept: str, path: str):
        self._file_map[eval_name][dept] = path
        path_lbl, rm_btn = self._dept_widgets[eval_name][dept]
        filename = os.path.basename(path)
        short = filename if len(filename) <= 18 else filename[:15] + "..."
        path_lbl.configure(text=f"✓  {short}", text_color=T.SUCCESS)
        rm_btn.pack(padx=T.PAD_SM, pady=(0, T.PAD_SM))

    def _remove_file(self, eval_name: str, dept: str):
        self._file_map[eval_name].pop(dept, None)
        path_lbl, rm_btn = self._dept_widgets[eval_name][dept]
        path_lbl.configure(text="✗  미제출", text_color=T.DANGER)
        rm_btn.pack_forget()
        self._check_consistency(eval_name)
        self._check_all_uploaded()

    # ── 과목 일치 검사 ────────────────────────────────────────────────────────

    def _check_consistency(self, eval_name: str):
        """업로드된 파일들의 A4/A5 셀이 모두 일치하는지 확인."""
        row = _meta_row(eval_name)
        warn_lbl = self._warn_labels.get(eval_name)
        if warn_lbl is None:
            return

        uploaded = dict(self._file_map.get(eval_name, {}))
        if len(uploaded) < 2:
            warn_lbl.configure(text="")
            return

        meta = {dept: _read_cell(path, row) for dept, path in uploaded.items()}
        values = list(meta.values())
        all_same = all(v == values[0] for v in values)

        if all_same:
            warn_lbl.configure(
                text=f"✓ {len(uploaded)}개 파일 과목 정보 일치 확인",
                text_color=T.SUCCESS,
            )
        else:
            base_val = values[0]
            mismatches = [d for d, v in meta.items() if v != base_val]
            warn_lbl.configure(
                text=f"⚠ 과목 불일치: [{', '.join(mismatches)}] 파일의 과목·차시 정보가 다릅니다. 확인하세요.",
                text_color=T.WARNING,
            )

    # ── 전체 완료 확인 ────────────────────────────────────────────────────────

    def _check_all_uploaded(self):
        all_done = all(
            len(self._file_map.get(e, {})) >= 1
            for e in self._upload_needed
        )
        self._btn_calc.configure(state="normal" if all_done else "disabled")

    def _on_calc_click(self):
        self._on_next(self._file_map)
