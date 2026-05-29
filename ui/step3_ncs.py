"""Step 3 NCS -- NCS 과목 파일 업로드 (정기시험 + 능력단위별 수행평가)."""
from __future__ import annotations
import os
import re
from tkinter import filedialog, messagebox
import customtkinter as ctk
from ui import theme as T
from core.grade_calculator import EvalItem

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

DEPTS = [
    "관광비즈니스과",
    "엔터테인먼트비즈니스과",
    "보건간호과",
    "금융경영과",
    "웹툰메이커스과",
]

_DROP_NORMAL_BG     = T.PRIMARY_LIGHT
_DROP_HOVER_BG      = "#DDD6FE"
_DROP_NORMAL_BORDER = T.PRIMARY
_DROP_HOVER_BORDER  = T.PRIMARY_DARK


def _read_cell(filepath: str, row: int) -> str:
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
    a3 = _read_cell(filepath, 3)
    for dept in DEPTS:
        if dept in a3:
            return dept
    return None


def _parse_drop_paths(data: str) -> list[str]:
    paths = []
    for match in re.finditer(r'\{([^}]+)\}|(\S+)', data):
        path = match.group(1) or match.group(2)
        if path:
            paths.append(os.path.normpath(path))
    return paths


class Step3NCSFrame(ctk.CTkFrame):
    def __init__(self, master, eval_items: list[EvalItem], on_next, on_back):
        super().__init__(master, fg_color=T.BG_MAIN)
        self._eval_items = eval_items
        self._on_next = on_next
        self._on_back = on_back

        self._section_files: dict[str, dict] = {}
        self._section_meta_row: dict[str, int] = {}
        self._dept_widgets: dict[str, dict] = {}
        self._warn_labels: dict[str, ctk.CTkLabel] = {}
        self._drop_zones: dict[str, ctk.CTkFrame] = {}
        self._drop_hint_labels: dict[str, ctk.CTkLabel] = {}

        self._build()

    # ---- 전체 레이아웃 -------------------------------------------------------

    def _build(self):
        # 하단 버튼 바 (side="bottom" 먼저 pack)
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

        self._btn_calc = ctk.CTkButton(
            btn_inner, text="성적 계산  →", font=T.FONT_BODY,
            fg_color=T.PRIMARY, hover_color=T.PRIMARY_DARK,
            height=T.BTN_HEIGHT, corner_radius=T.BTN_RADIUS,
            command=self._on_calc_click, state="disabled",
        )
        self._btn_calc.pack(side="right")

        # 스크롤 영역
        outer = ctk.CTkScrollableFrame(self, fg_color=T.BG_MAIN, corner_radius=0)
        outer.pack(fill="both", expand=True)

        hdr = ctk.CTkFrame(outer, fg_color=T.BG_CARD, corner_radius=T.RADIUS,
                           border_width=1, border_color=T.BORDER)
        hdr.pack(fill="x", padx=T.PAD_LG, pady=(T.PAD_LG, T.PAD_SM))
        _title = ctk.CTkFrame(hdr, fg_color="transparent")
        _title.pack(fill="x", padx=T.PAD_LG, pady=(T.PAD_LG, 4))
        ctk.CTkFrame(_title, width=4, height=26, fg_color=T.PRIMARY,
                     corner_radius=2).pack(side="left", padx=(0, T.PAD_SM))
        ctk.CTkLabel(_title, text="파일 업로드 (NCS)",
                     font=T.FONT_TITLE, text_color=T.TEXT_MAIN).pack(side="left")
        ctk.CTkLabel(
            hdr,
            text="드래그 앤 드롭 또는 클릭으로 파일을 선택하세요. 여러 파일을 한 번에 올릴 수 있습니다.\n"
                 "A3셀의 학과명을 자동으로 인식합니다. 정기시험·수행평가별로 5개 학과 파일이 모두 필요합니다.",
            font=T.FONT_BODY, text_color=T.TEXT_SUB, justify="left",
        ).pack(anchor="w", padx=T.PAD_LG, pady=(0, T.PAD_LG))

        for item_idx, item in enumerate(self._eval_items):
            if item.eval_type == "exam":
                key = f"exam_{item.name}"
                self._section_files[key] = item.files
                self._section_meta_row[key] = 4
                self._dept_widgets[key] = {}
                self._build_file_section(outer, item.name, key, indent=False)

            elif item.eval_type == "competency":
                if not item.upload_enabled or not item.sub_evals:
                    continue

                unit_card = ctk.CTkFrame(outer, fg_color=T.BG_CARD,
                                         corner_radius=T.RADIUS,
                                         border_width=1, border_color=T.BORDER)
                unit_card.pack(fill="x", padx=T.PAD_LG, pady=(0, T.PAD_SM))

                ctk.CTkLabel(
                    unit_card,
                    text=f"능력단위: {item.name}  ({item.weight:.0f}%)",
                    font=T.FONT_H2, text_color=T.PRIMARY,
                ).pack(anchor="w", padx=T.PAD_LG, pady=(T.PAD_MD, T.PAD_SM))
                ctk.CTkFrame(unit_card, height=1, fg_color=T.BORDER).pack(
                    fill="x", padx=T.PAD_LG, pady=(0, T.PAD_SM))

                for sub_idx, sub in enumerate(item.sub_evals):
                    display = sub.name if sub.name else f"수행평가{sub_idx + 1}"
                    title = f"{display}  ({sub.max_score:.0f}점)"
                    key = f"sub_{item_idx}_{sub_idx}"
                    self._section_files[key] = sub.files
                    self._section_meta_row[key] = 5
                    self._dept_widgets[key] = {}
                    self._build_file_section(unit_card, title, key, indent=True)

    # ---- 업로드 섹션 빌더 ---------------------------------------------------

    def _build_file_section(self, parent, title: str, key: str, indent: bool):
        pad_x = T.PAD_LG * 2 if indent else T.PAD_LG
        section = ctk.CTkFrame(parent, fg_color="transparent")
        section.pack(fill="x", padx=pad_x, pady=(0, T.PAD_SM))

        ctk.CTkLabel(section, text=title, font=T.FONT_BODY,
                     text_color=T.TEXT_MAIN).pack(anchor="w", pady=(0, 4))

        drop_zone = ctk.CTkFrame(
            section, fg_color=_DROP_NORMAL_BG,
            border_width=2, border_color=_DROP_NORMAL_BORDER,
            corner_radius=8, cursor="hand2",
        )
        drop_zone.pack(fill="x", pady=(0, T.PAD_SM))
        self._drop_zones[key] = drop_zone

        dnd_text = ("▼  드래그 앤 드롭 또는 클릭  (여러 파일 동시 가능)"
                    if _HAS_DND else "클릭하여 파일 선택  (여러 파일 동시 가능)")
        hint_lbl = ctk.CTkLabel(drop_zone, text=dnd_text,
                                font=T.FONT_SMALL, text_color=T.PRIMARY)
        hint_lbl.pack(pady=T.PAD_SM + 2)
        self._drop_hint_labels[key] = hint_lbl

        for w in (drop_zone, hint_lbl):
            w.bind("<Button-1>", lambda e, k=key: self._pick_files(k))

        if _HAS_DND:
            self._register_dnd(drop_zone, key)
            self._register_dnd(hint_lbl, key)

        # ── 학과별 상태 그리드 (가로 5열) ──────────────────────────────────────
        dept_area = ctk.CTkFrame(section, fg_color="transparent")
        dept_area.pack(fill="x")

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
                command=lambda k=key, d=dept: self._remove_file(k, d),
            )
            self._dept_widgets[key][dept] = (path_lbl, rm_btn)

        warn = ctk.CTkLabel(section, text="", font=T.FONT_SMALL,
                            text_color=T.WARNING, justify="left")
        warn.pack(anchor="w", pady=(4, 0))
        self._warn_labels[key] = warn

    # ---- DnD ----------------------------------------------------------------

    def _register_dnd(self, widget, key: str):
        try:
            widget.drop_target_register(DND_FILES)
            widget.dnd_bind("<<Drop>>",      lambda e, k=key: self._on_drop(e, k))
            widget.dnd_bind("<<DragEnter>>", lambda e, k=key: self._on_drag_enter(k))
            widget.dnd_bind("<<DragLeave>>", lambda e, k=key: self._on_drag_leave(k))
        except Exception:
            pass

    def _on_drag_enter(self, key: str):
        if z := self._drop_zones.get(key):
            z.configure(fg_color=_DROP_HOVER_BG, border_color=_DROP_HOVER_BORDER)
        if lbl := self._drop_hint_labels.get(key):
            lbl.configure(text_color=T.PRIMARY_DARK)

    def _on_drag_leave(self, key: str):
        if z := self._drop_zones.get(key):
            z.configure(fg_color=_DROP_NORMAL_BG, border_color=_DROP_NORMAL_BORDER)
        if lbl := self._drop_hint_labels.get(key):
            lbl.configure(text_color=T.PRIMARY)

    def _on_drop(self, event, key: str):
        self._on_drag_leave(key)
        self._process_files(key, _parse_drop_paths(event.data))

    # ---- 클릭 선택 ----------------------------------------------------------

    def _pick_files(self, key: str):
        paths = filedialog.askopenfilenames(
            title="파일 선택 (여러 파일 동시 가능)",
            filetypes=[("Excel 파일", "*.xls *.xlsx *.xlsm"), ("모든 파일", "*.*")],
        )
        if paths:
            self._process_files(key, list(paths))

    # ---- 파일 처리 ----------------------------------------------------------

    def _process_files(self, key: str, paths: list[str]):
        unknown = []
        for path in paths:
            dept = _detect_dept(path)
            if dept is None:
                unknown.append(os.path.basename(path))
            else:
                self._set_file(key, dept, path)

        if unknown:
            names = "\n".join(f"  • {n}" for n in unknown)
            depts_str = "\n".join(f"  • {d}" for d in DEPTS)
            messagebox.showwarning(
                "학과 미인식",
                f"다음 파일의 A3셀에서 학과명을 인식하지 못했습니다:\n{names}\n\n"
                f"A3셀에 아래 학과명 중 하나가 포함되어야 합니다:\n{depts_str}",
            )

        self._check_consistency(key)
        self._check_all_uploaded()

    def _set_file(self, key: str, dept: str, path: str):
        self._section_files[key][dept] = path
        path_lbl, rm_btn = self._dept_widgets[key][dept]
        fn = os.path.basename(path)
        short = fn if len(fn) <= 18 else fn[:15] + "..."
        path_lbl.configure(text=f"✓  {short}", text_color=T.SUCCESS)
        rm_btn.pack(padx=T.PAD_SM, pady=(0, T.PAD_SM))

    def _remove_file(self, key: str, dept: str):
        self._section_files[key].pop(dept, None)
        path_lbl, rm_btn = self._dept_widgets[key][dept]
        path_lbl.configure(text="✗  미제출", text_color=T.DANGER)
        rm_btn.pack_forget()
        self._check_consistency(key)
        self._check_all_uploaded()

    # ---- 일치 검사 ----------------------------------------------------------

    def _check_consistency(self, key: str):
        meta_row = self._section_meta_row.get(key, 5)
        warn_lbl = self._warn_labels.get(key)
        if not warn_lbl:
            return
        uploaded = dict(self._section_files.get(key, {}))
        if len(uploaded) < 2:
            warn_lbl.configure(text="")
            return
        meta = {dept: _read_cell(path, meta_row) for dept, path in uploaded.items()}
        values = list(meta.values())
        if all(v == values[0] for v in values):
            warn_lbl.configure(text=f"✓  {len(uploaded)}개 파일 과목 정보 일치",
                               text_color=T.SUCCESS)
        else:
            mismatches = [d for d, v in meta.items() if v != values[0]]
            warn_lbl.configure(
                text=f"⚠  과목 불일치: [{', '.join(mismatches)}] 파일을 확인하세요.",
                text_color=T.WARNING,
            )

    # ---- 전체 완료 확인 -----------------------------------------------------

    def _check_all_uploaded(self):
        all_done = all(
            len(files) >= 1
            for files in self._section_files.values()
        )
        self._btn_calc.configure(state="normal" if all_done else "disabled")

    def _on_calc_click(self):
        self._on_next(self._eval_items)
