"""Step 2 — 평가별 비율(%) 입력 + 파일 업로드 여부 선택."""
from __future__ import annotations
import tkinter as tk
import customtkinter as ctk
from ui import theme as T

_2ND_EXAM = "2차 정기시험"
_1ST_EXAM = "1차 정기시험"


class Step2Frame(ctk.CTkFrame):
    def __init__(self, master, eval_names: list[str], on_next, on_back):
        """
        on_next(weights: dict[str, float], upload_needed: list[str])
          upload_needed  : 실제 파일 업로드가 필요한 평가 이름 목록
                           (2차 정기시험이 1차와 함께 있으면 2차는 포함되지 않음)
          weights        : 전체 평가 비율 합계 = 100
        """
        super().__init__(master, fg_color=T.BG_MAIN)
        self._eval_names = eval_names
        self._on_next = on_next
        self._on_back = on_back

        self._has_1st = _1ST_EXAM in eval_names
        self._has_2nd = _2ND_EXAM in eval_names
        # 1차+2차 모두 선택 → 2차는 1차 파일로 예측
        self._predict_2nd = self._has_1st and self._has_2nd
        # 2차만 선택(1차 없음) → 수행평가만으로 예측
        self._exclude_2nd = self._has_2nd and not self._has_1st

        self._weight_vars: dict[str, tk.StringVar] = {}
        self._weight_entries: dict[str, ctk.CTkEntry] = {}
        # 파일 업로드 토글 (True = 업로드 O)
        # 2차 예측 모드이면 토글 없이 항상 포함
        self._toggle_vars: dict[str, tk.BooleanVar] = {}
        # 수행평가 표시명 입력 (선택사항)
        self._perf_name_vars: dict[str, tk.StringVar] = {}

        self._build()

    # ── UI 구성 ───────────────────────────────────────────────────────────────

    def _build(self):
        # 하단 버튼 바 (side="bottom" 먼저 pack해야 카드에 밀리지 않음)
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

        self._btn_next = ctk.CTkButton(
            btn_inner, text="다음 단계  →", font=T.FONT_BODY,
            fg_color=T.PRIMARY, hover_color=T.PRIMARY_DARK,
            height=T.BTN_HEIGHT, corner_radius=T.BTN_RADIUS,
            command=self._on_next_click,
            state="disabled",
        )
        self._btn_next.pack(side="right")

        card = ctk.CTkFrame(self, fg_color=T.BG_CARD, corner_radius=T.RADIUS,
                            border_width=1, border_color=T.BORDER)
        card.pack(fill="both", expand=True, padx=T.PAD_LG, pady=T.PAD_LG)

        _title = ctk.CTkFrame(card, fg_color="transparent")
        _title.pack(fill="x", padx=T.PAD_LG, pady=(T.PAD_LG, 4))
        ctk.CTkFrame(_title, width=4, height=26, fg_color=T.PRIMARY,
                     corner_radius=2).pack(side="left", padx=(0, T.PAD_SM))
        ctk.CTkLabel(_title, text="평가 비율 및 파일 업로드 선택",
                     font=T.FONT_TITLE, text_color=T.TEXT_MAIN).pack(side="left")
        self._lbl_total = ctk.CTkLabel(_title, text="합계: 0 / 100",
                                       font=T.FONT_H2, text_color=T.DANGER)
        self._lbl_total.pack(side="right")
        ctk.CTkLabel(
            card,
            text="파일이 없는 평가는 토글을 끄면 선택된 비율 합계를 만점으로 A-Check 합니다.",
            font=T.FONT_BODY, text_color=T.TEXT_SUB, justify="left",
        ).pack(anchor="w", padx=T.PAD_LG, pady=(0, T.PAD_SM))

        # 안내 배너
        notice = ctk.CTkFrame(card, fg_color=T.PRIMARY_LIGHT, corner_radius=6,
                              border_width=1, border_color=T.PRIMARY)
        notice.pack(fill="x", padx=T.PAD_LG, pady=(0, T.PAD_SM))
        ctk.CTkLabel(notice,
                     text="ℹ  수행평가명을 입력하지 않아도 계산됩니다.",
                     font=("맑은 고딕", 11, "bold"), text_color=T.PRIMARY).pack(
            anchor="w", padx=T.PAD_MD, pady=T.PAD_SM)


        ctk.CTkFrame(card, height=1, fg_color=T.BORDER).pack(
            fill="x", padx=T.PAD_LG, pady=(0, T.PAD_MD))

        # 컬럼 헤더
        hdr = ctk.CTkFrame(card, fg_color="transparent")
        hdr.pack(fill="x", padx=T.PAD_LG, pady=(0, 4))
        for col, (text, w) in enumerate([("평가 항목 / 수행평가명", 290), ("비율 (%)", 100), ("파일 업로드", 130)]):
            ctk.CTkLabel(hdr, text=text, font=("맑은 고딕", 10, "bold"),
                         text_color=T.TEXT_SUB, width=w, anchor="w").grid(
                row=0, column=col, padx=(0, T.PAD_SM))

        ctk.CTkFrame(card, height=1, fg_color=T.BORDER).pack(
            fill="x", padx=T.PAD_LG, pady=(0, T.PAD_SM))

        # 평가별 행
        grid = ctk.CTkScrollableFrame(card, fg_color="transparent",
                                       height=min(len(self._eval_names) * 58, 340))
        grid.pack(fill="x", padx=T.PAD_LG)

        for i, name in enumerate(self._eval_names):
            self._build_eval_row(grid, i, name)

        ctk.CTkFrame(card, height=1, fg_color=T.BORDER).pack(
            fill="x", padx=T.PAD_LG, pady=(T.PAD_SM, 0))

        self._lbl_warn = ctk.CTkLabel(card, text="",
                                      font=T.FONT_SMALL, text_color=T.DANGER)
        self._lbl_warn.pack(anchor="w", padx=T.PAD_LG, pady=(4, T.PAD_MD))

        self._on_change()

    def _build_eval_row(self, parent, row_idx: int, name: str):
        is_2nd_predicted = (name == _2ND_EXAM and self._predict_2nd)
        is_2nd_excluded  = (name == _2ND_EXAM and self._exclude_2nd)
        is_special_2nd   = is_2nd_predicted or is_2nd_excluded

        bg = T.PRIMARY_LIGHT if is_2nd_predicted else (T.DANGER_BG if is_2nd_excluded else "transparent")
        row = ctk.CTkFrame(parent, fg_color=bg, corner_radius=6)
        row.pack(fill="x", pady=3)

        # 평가 이름 (수행평가는 표시명 입력 칸 포함)
        is_perf = name.startswith("수행평가")
        if is_perf:
            name_cell = ctk.CTkFrame(row, fg_color="transparent", width=290)
            name_cell.grid(row=0, column=0, padx=(T.PAD_SM, T.PAD_SM),
                           pady=T.PAD_SM, sticky="w")
            ctk.CTkLabel(name_cell, text=name, font=T.FONT_SMALL,
                         text_color=T.TEXT_MUTED, anchor="w").pack(
                side="left", padx=(0, T.PAD_SM))
            n_var = tk.StringVar(value="")
            self._perf_name_vars[name] = n_var
            ctk.CTkEntry(
                name_cell, textvariable=n_var, width=170, height=28,
                font=T.FONT_SMALL, corner_radius=4,
                fg_color=T.BG_MAIN, border_color=T.BORDER,
                text_color=T.TEXT_MAIN, placeholder_text="표시명 (선택사항)",
            ).pack(side="left")
        else:
            ctk.CTkLabel(row, text=name, font=T.FONT_BODY,
                         text_color=T.TEXT_MAIN, width=290, anchor="w").grid(
                row=0, column=0, padx=(T.PAD_SM, T.PAD_SM), pady=T.PAD_SM, sticky="w")

        # 비율 입력 (2차 정기시험은 A-Check 대상 아님 → 입력 칸 없음)
        if not is_special_2nd:
            w_var = tk.StringVar(value="")
            self._weight_vars[name] = w_var
            entry = ctk.CTkEntry(
                row, textvariable=w_var, width=80, height=T.INPUT_HEIGHT,
                font=T.FONT_BODY, corner_radius=6,
                fg_color=T.BG_MAIN, border_color=T.BORDER,
                text_color=T.TEXT_MAIN, justify="right",
            )
            entry.grid(row=0, column=1, padx=(0, T.PAD_SM), pady=T.PAD_SM, sticky="w")
            entry.bind("<KeyRelease>", lambda e: self._on_change())
            self._weight_entries[name] = entry

            ctk.CTkLabel(row, text="%", font=T.FONT_BODY,
                         text_color=T.TEXT_SUB).grid(
                row=0, column=2, padx=(0, T.PAD_MD), pady=T.PAD_SM, sticky="w")

        # 파일 업로드 토글 또는 예측 배지
        if is_2nd_predicted:
            badge = ctk.CTkFrame(row, fg_color=T.WARNING_BG, corner_radius=6,
                                 border_width=1, border_color=T.WARNING)
            badge.grid(row=0, column=3, padx=(0, T.PAD_SM), pady=T.PAD_SM, sticky="w")
            ctk.CTkLabel(badge,
                         text="1차 정기시험과 같은 점수로 계산하여 예측합니다",
                         font=T.FONT_SMALL, text_color=T.WARNING).pack(
                padx=T.PAD_SM, pady=4)
        elif is_2nd_excluded:
            badge = ctk.CTkFrame(row, fg_color=T.DANGER_BG, corner_radius=6,
                                 border_width=1, border_color=T.DANGER)
            badge.grid(row=0, column=3, padx=(0, T.PAD_SM), pady=T.PAD_SM, sticky="w")
            ctk.CTkLabel(badge,
                         text="수행평가만으로 계산하여 예측합니다",
                         font=T.FONT_SMALL, text_color=T.DANGER).pack(
                padx=T.PAD_SM, pady=4)
        else:
            t_var = tk.BooleanVar(value=True)
            self._toggle_vars[name] = t_var

            toggle_frame = ctk.CTkFrame(row, fg_color="transparent")
            toggle_frame.grid(row=0, column=3, padx=(0, T.PAD_SM), pady=T.PAD_SM, sticky="w")

            sw = ctk.CTkSwitch(
                toggle_frame, variable=t_var, text="",
                width=46, height=22,
                fg_color=T.BORDER, progress_color=T.SUCCESS,
                command=self._on_change,
            )
            sw.pack(side="left")

            lbl_toggle = ctk.CTkLabel(toggle_frame, text="파일 있음",
                                      font=T.FONT_SMALL, text_color=T.SUCCESS,
                                      width=60)
            lbl_toggle.pack(side="left", padx=(6, 0))
            t_var._label = lbl_toggle          # type: ignore[attr-defined]
            t_var._entry_name = name            # type: ignore[attr-defined]
            t_var.trace_add("write", lambda *_: self._update_toggle_label(t_var))

    def _update_toggle_label(self, var: tk.BooleanVar):
        lbl = getattr(var, "_label", None)
        if lbl is None:
            return
        name = getattr(var, "_entry_name", None)
        if var.get():
            lbl.configure(text="파일 있음", text_color=T.SUCCESS)
            if name and name in self._weight_entries:
                self._weight_entries[name].configure(state="normal")
        else:
            lbl.configure(text="제외", text_color=T.TEXT_MUTED)
            if name and name in self._weight_entries:
                self._weight_entries[name].configure(state="disabled")

    # ── 유효성 검사 ───────────────────────────────────────────────────────────

    def _on_change(self):
        total = 0.0
        valid = True
        for name, var in self._weight_vars.items():
            # 토글이 꺼진 항목은 비율 입력 불필요 → 건너뜀
            t_var = self._toggle_vars.get(name)
            if t_var is not None and not t_var.get():
                continue

            s = var.get().strip()
            if s == "":
                valid = False
                continue
            try:
                v = float(s)
                if v < 0:
                    raise ValueError
                total += v
            except ValueError:
                valid = False

        color = T.SUCCESS if abs(total - 100) < 0.001 else T.WARNING
        self._lbl_total.configure(text=f"합계: {total:.1f} / 100", text_color=color)

        if not valid:
            self._lbl_warn.configure(text="모든 항목에 숫자를 입력하세요.",
                                     text_color=T.DANGER)
            self._btn_next.configure(state="disabled")
            return

        if abs(total - 100) > 0.001:
            self._lbl_warn.configure(
                text=f"ℹ 비율 합계가 {total:.1f}입니다. 입력된 합계를 기준으로 환산하여 계산됩니다.",
                text_color=T.WARNING)
        else:
            self._lbl_warn.configure(text="", text_color=T.DANGER)
        self._btn_next.configure(state="normal")

    # ── 다음 단계 ─────────────────────────────────────────────────────────────

    def _on_next_click(self):
        # 수행평가 표시명 맵: 원본 이름 → 표시 이름
        name_map: dict[str, str] = {}
        for name in self._eval_names:
            if name in self._perf_name_vars:
                custom = self._perf_name_vars[name].get().strip()
                name_map[name] = custom if custom else name
            else:
                name_map[name] = name

        # 표시명 기준으로 weight 딕셔너리 구성 (토글 OFF 항목 제외)
        weights = {}
        for name, var in self._weight_vars.items():
            t_var = self._toggle_vars.get(name)
            if t_var is not None and not t_var.get():
                continue  # 제외된 항목은 weights에 포함하지 않음
            weights[name_map[name]] = float(var.get())

        # 실제 파일 업로드가 필요한 평가 목록 (표시명 사용)
        upload_needed: list[str] = []
        for name in self._eval_names:
            if name == _2ND_EXAM and (self._predict_2nd or self._exclude_2nd):
                continue
            t_var = self._toggle_vars.get(name)
            if t_var is None or t_var.get():
                upload_needed.append(name_map[name])

        self._on_next(weights, upload_needed, name_map)
