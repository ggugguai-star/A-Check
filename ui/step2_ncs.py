"""Step 2 NCS -- 능력단위 및 수행평가 비율/만점 입력."""
from __future__ import annotations
import tkinter as tk
import customtkinter as ctk
from ui import theme as T
from core.grade_calculator import EvalItem, NCSSubEval

_1ST_EXAM = "1차 정기시험"
_2ND_EXAM = "2차 정기시험"


class Step2NCSFrame(ctk.CTkFrame):
    def __init__(self, master, include_1st: bool, include_2nd: bool, on_next, on_back):
        """
        on_next(eval_items: list[EvalItem])
          - 정기시험 EvalItem(eval_type="exam")
          - 능력단위 EvalItem(eval_type="competency", sub_evals=[NCSSubEval...])
        """
        super().__init__(master, fg_color=T.BG_MAIN)
        self._include_1st = include_1st
        self._include_2nd = include_2nd
        self._on_next = on_next
        self._on_back = on_back

        # 정기시험 입력 관련
        self._exam_weight_vars: dict[str, tk.StringVar] = {}
        self._exam_entries: dict[str, ctk.CTkEntry] = {}
        self._exam_toggle_vars: dict[str, tk.BooleanVar] = {}

        # 능력단위
        self._units: list[dict] = []
        self._units_container: ctk.CTkFrame | None = None

        # _build() 완료 전 _on_change() 호출 방지용
        self._lbl_total: ctk.CTkLabel | None = None
        self._lbl_warn: ctk.CTkLabel | None = None
        self._btn_next: ctk.CTkButton | None = None

        self._build()

    # ---- 전체 레이아웃 -------------------------------------------------------

    def _build(self):
        # 하단 버튼 바 (side="bottom" 먼저 pack)
        bottom = ctk.CTkFrame(self, fg_color=T.BG_CARD,
                              border_width=1, border_color=T.BORDER, corner_radius=0)
        bottom.pack(fill="x", side="bottom")

        inner = ctk.CTkFrame(bottom, fg_color="transparent")
        inner.pack(fill="x", padx=T.PAD_LG, pady=T.PAD_MD)

        ctk.CTkButton(
            inner, text="← 이전", font=T.FONT_BODY,
            fg_color=T.BG_MAIN, hover_color=T.PRIMARY_LIGHT,
            text_color=T.PRIMARY, border_width=1, border_color=T.BORDER,
            height=T.BTN_HEIGHT, corner_radius=T.BTN_RADIUS,
            command=self._on_back,
        ).pack(side="left")

        self._lbl_warn = ctk.CTkLabel(inner, text="", font=T.FONT_SMALL,
                                      text_color=T.DANGER)
        self._lbl_warn.pack(side="left", padx=T.PAD_SM)

        self._btn_next = ctk.CTkButton(
            inner, text="다음 단계  →", font=T.FONT_BODY,
            fg_color=T.PRIMARY, hover_color=T.PRIMARY_DARK,
            height=T.BTN_HEIGHT, corner_radius=T.BTN_RADIUS,
            command=self._on_next_click, state="disabled",
        )
        self._btn_next.pack(side="right")

        # 스크롤 영역
        scroll = ctk.CTkScrollableFrame(self, fg_color=T.BG_MAIN, corner_radius=0)
        scroll.pack(fill="both", expand=True)

        # 헤더 카드
        hdr = ctk.CTkFrame(scroll, fg_color=T.BG_CARD, corner_radius=T.RADIUS,
                           border_width=1, border_color=T.BORDER)
        hdr.pack(fill="x", padx=T.PAD_LG, pady=(T.PAD_LG, T.PAD_SM))

        _title = ctk.CTkFrame(hdr, fg_color="transparent")
        _title.pack(fill="x", padx=T.PAD_LG, pady=(T.PAD_LG, 4))
        ctk.CTkFrame(_title, width=4, height=26, fg_color=T.PRIMARY,
                     corner_radius=2).pack(side="left", padx=(0, T.PAD_SM))
        ctk.CTkLabel(_title, text="NCS 평가 비율 입력",
                     font=T.FONT_TITLE, text_color=T.TEXT_MAIN).pack(side="left")
        self._lbl_total = ctk.CTkLabel(_title, text="합계: 0 / 100",
                                       font=T.FONT_H2, text_color=T.DANGER)
        self._lbl_total.pack(side="right")

        ctk.CTkLabel(
            hdr,
            text="정기시험 비율과 능력단위별 비율을 입력하세요.\n"
                 "능력단위 내 수행평가 만점의 합계는 반드시 100점이어야 합니다.",
            font=T.FONT_BODY, text_color=T.TEXT_SUB, justify="left",
        ).pack(anchor="w", padx=T.PAD_LG, pady=(0, T.PAD_SM))

        notice = ctk.CTkFrame(hdr, fg_color=T.PRIMARY_LIGHT, corner_radius=6,
                              border_width=1, border_color=T.PRIMARY)
        notice.pack(fill="x", padx=T.PAD_LG, pady=(0, T.PAD_MD))
        ctk.CTkLabel(notice,
                     text="ℹ  수행평가명을 입력하지 않아도 계산됩니다.  |  능력단위명도 입력하지 않아도 계산됩니다.",
                     font=("맑은 고딕", 11, "bold"), text_color=T.PRIMARY).pack(
            anchor="w", padx=T.PAD_MD, pady=T.PAD_SM)

        # 정기시험 섹션
        exam_names = []
        if self._include_1st:
            exam_names.append(_1ST_EXAM)
        if self._include_2nd:
            exam_names.append(_2ND_EXAM)

        if exam_names:
            exam_card = ctk.CTkFrame(scroll, fg_color=T.BG_CARD, corner_radius=T.RADIUS,
                                     border_width=1, border_color=T.BORDER)
            exam_card.pack(fill="x", padx=T.PAD_LG, pady=(0, T.PAD_SM))

            ctk.CTkLabel(exam_card, text="정기시험",
                         font=T.FONT_H2, text_color=T.TEXT_MAIN).pack(
                anchor="w", padx=T.PAD_LG, pady=(T.PAD_MD, T.PAD_SM))

            for name in exam_names:
                self._build_exam_row(exam_card, name)

            ctk.CTkFrame(exam_card, height=4, fg_color="transparent").pack()

        # 능력단위 컨테이너
        units_outer = ctk.CTkFrame(scroll, fg_color="transparent")
        units_outer.pack(fill="x", padx=T.PAD_LG, pady=(0, T.PAD_SM))

        self._units_container = ctk.CTkFrame(units_outer, fg_color="transparent")
        self._units_container.pack(fill="x")

        ctk.CTkButton(
            units_outer, text="+ 능력단위 추가", font=T.FONT_BODY,
            fg_color=T.BG_CARD, text_color=T.PRIMARY,
            border_width=1, border_color=T.PRIMARY,
            hover_color=T.PRIMARY_LIGHT,
            height=38, corner_radius=T.BTN_RADIUS,
            command=self._add_unit,
        ).pack(anchor="w", pady=(T.PAD_SM, 0))

        # 초기 능력단위 1개
        self._add_unit()

    # ---- 정기시험 행 ---------------------------------------------------------

    def _build_exam_row(self, parent, name: str):
        predict_2nd = self._include_1st and self._include_2nd
        is_2nd = (name == _2ND_EXAM)

        row = ctk.CTkFrame(parent, fg_color="transparent")
        row.pack(fill="x", padx=T.PAD_LG, pady=(0, T.PAD_SM))

        ctk.CTkLabel(row, text=name, font=T.FONT_BODY,
                     text_color=T.TEXT_MAIN, width=170, anchor="w").pack(side="left")

        if is_2nd:
            # 2차 정기시험 → 배지만 표시, 입력 없음
            if predict_2nd:
                badge = ctk.CTkFrame(row, fg_color=T.WARNING_BG, corner_radius=6,
                                     border_width=1, border_color=T.WARNING)
                badge.pack(side="left")
                ctk.CTkLabel(badge, text="1차 정기시험과 같은 점수로 계산하여 예측합니다",
                             font=T.FONT_SMALL, text_color=T.WARNING).pack(
                    padx=T.PAD_SM, pady=4)
            else:
                badge = ctk.CTkFrame(row, fg_color=T.DANGER_BG, corner_radius=6,
                                     border_width=1, border_color=T.DANGER)
                badge.pack(side="left")
                ctk.CTkLabel(badge, text="수행평가·능력단위만으로 계산하여 예측합니다",
                             font=T.FONT_SMALL, text_color=T.DANGER).pack(
                    padx=T.PAD_SM, pady=4)
            return

        # 1차 정기시험: 비율 입력 + 토글
        w_var = tk.StringVar(value="")
        self._exam_weight_vars[name] = w_var
        entry = ctk.CTkEntry(
            row, textvariable=w_var, width=80, height=T.INPUT_HEIGHT,
            font=T.FONT_BODY, corner_radius=6,
            fg_color=T.BG_MAIN, border_color=T.BORDER,
            text_color=T.TEXT_MAIN, justify="right",
        )
        entry.pack(side="left", padx=(T.PAD_SM, 4))
        entry.bind("<KeyRelease>", lambda e: self._on_change())
        self._exam_entries[name] = entry
        ctk.CTkLabel(row, text="%", font=T.FONT_BODY,
                     text_color=T.TEXT_SUB).pack(side="left")

        t_var = tk.BooleanVar(value=True)
        self._exam_toggle_vars[name] = t_var

        t_frame = ctk.CTkFrame(row, fg_color="transparent")
        t_frame.pack(side="left", padx=(T.PAD_MD, 0))
        ctk.CTkSwitch(
            t_frame, variable=t_var, text="",
            width=46, height=22,
            fg_color=T.BORDER, progress_color=T.SUCCESS,
            command=self._on_change,
        ).pack(side="left")
        lbl_toggle = ctk.CTkLabel(t_frame, text="파일 있음",
                                  font=T.FONT_SMALL, text_color=T.SUCCESS, width=60)
        lbl_toggle.pack(side="left", padx=(6, 0))
        t_var._label = lbl_toggle      # type: ignore[attr-defined]
        t_var._entry_ref = entry       # type: ignore[attr-defined]
        t_var.trace_add("write", lambda *_: self._update_exam_toggle_label(t_var))

    def _update_exam_toggle_label(self, var: tk.BooleanVar):
        lbl = getattr(var, "_label", None)
        entry = getattr(var, "_entry_ref", None)
        on = var.get()
        if lbl:
            lbl.configure(text="파일 있음" if on else "제외",
                          text_color=T.SUCCESS if on else T.TEXT_MUTED)
        if entry:
            entry.configure(state="normal" if on else "disabled")

    # ---- 능력단위 추가/제거 --------------------------------------------------

    def _add_unit(self):
        idx = len(self._units)
        unit_data: dict = {
            "name_var":    tk.StringVar(value=""),
            "weight_var":  tk.StringVar(value=""),
            "upload_var":  tk.BooleanVar(value=True),
            "sub_evals":   [],
            "frame":       None,
            "sub_section": None,
            "sub_container": None,
            "max_lbl":     None,
            "upload_lbl":  None,
            "weight_entry": None,   # 비율 입력 엔트리 참조
        }

        card = ctk.CTkFrame(self._units_container, fg_color=T.BG_CARD,
                            corner_radius=T.RADIUS, border_width=1, border_color=T.BORDER)
        card.pack(fill="x", pady=(0, T.PAD_SM))
        unit_data["frame"] = card

        # 헤더 행
        hdr_row = ctk.CTkFrame(card, fg_color="transparent")
        hdr_row.pack(fill="x", padx=T.PAD_LG, pady=(T.PAD_MD, T.PAD_SM))

        ctk.CTkLabel(hdr_row, text=f"능력단위 {idx + 1}",
                     font=T.FONT_H2, text_color=T.PRIMARY).pack(side="left")

        # 제거 버튼
        ctk.CTkButton(
            hdr_row, text="제거", width=52, height=28,
            font=T.FONT_SMALL,
            fg_color=T.DANGER_BG, hover_color=T.DANGER,
            text_color=T.DANGER, border_width=1, border_color=T.DANGER,
            corner_radius=4,
            command=lambda d=unit_data: self._remove_unit(d),
        ).pack(side="right")

        # 파일 업로드 토글
        t_frame = ctk.CTkFrame(hdr_row, fg_color="transparent")
        t_frame.pack(side="right", padx=(0, T.PAD_SM))
        ctk.CTkSwitch(
            t_frame, variable=unit_data["upload_var"], text="",
            width=46, height=22,
            fg_color=T.BORDER, progress_color=T.SUCCESS,
            command=lambda ud=unit_data: self._on_unit_toggle(ud),
        ).pack(side="left")
        upload_lbl = ctk.CTkLabel(t_frame, text="파일 있음",
                                  font=T.FONT_SMALL, text_color=T.SUCCESS, width=60)
        upload_lbl.pack(side="left", padx=(6, 0))
        unit_data["upload_lbl"] = upload_lbl

        # 능력단위명 + 비율 입력 행
        info_row = ctk.CTkFrame(card, fg_color="transparent")
        info_row.pack(fill="x", padx=T.PAD_LG, pady=(0, T.PAD_SM))

        ctk.CTkLabel(info_row, text="능력단위명:", font=T.FONT_BODY,
                     text_color=T.TEXT_SUB, width=90, anchor="w").pack(side="left")
        ctk.CTkEntry(
            info_row, textvariable=unit_data["name_var"],
            width=200, height=T.INPUT_HEIGHT,
            font=T.FONT_BODY, corner_radius=6,
            fg_color=T.BG_MAIN, border_color=T.BORDER,
            text_color=T.TEXT_MAIN, placeholder_text="(선택사항)",
        ).pack(side="left", padx=(0, T.PAD_MD))

        ctk.CTkLabel(info_row, text="비율:", font=T.FONT_BODY,
                     text_color=T.TEXT_SUB).pack(side="left")
        w_entry = ctk.CTkEntry(
            info_row, textvariable=unit_data["weight_var"],
            width=72, height=T.INPUT_HEIGHT,
            font=T.FONT_BODY, corner_radius=6,
            fg_color=T.BG_MAIN, border_color=T.BORDER,
            text_color=T.TEXT_MAIN, justify="right",
        )
        w_entry.pack(side="left", padx=(T.PAD_SM, 4))
        w_entry.bind("<KeyRelease>", lambda e: self._on_change())
        unit_data["weight_entry"] = w_entry
        ctk.CTkLabel(info_row, text="%", font=T.FONT_BODY,
                     text_color=T.TEXT_SUB).pack(side="left")

        # 수행평가 섹션
        sub_section = ctk.CTkFrame(card, fg_color="transparent")
        sub_section.pack(fill="x")
        unit_data["sub_section"] = sub_section

        ctk.CTkFrame(sub_section, height=1, fg_color=T.BORDER).pack(
            fill="x", padx=T.PAD_LG, pady=(T.PAD_SM, 4))

        sub_hdr = ctk.CTkFrame(sub_section, fg_color="transparent")
        sub_hdr.pack(fill="x", padx=T.PAD_LG, pady=(0, 4))
        ctk.CTkLabel(sub_hdr, text="수행평가", font=("맑은 고딕", 11, "bold"),
                     text_color=T.TEXT_SUB).pack(side="left")
        max_lbl = ctk.CTkLabel(sub_hdr, text="만점 합계: 0 / 100",
                               font=T.FONT_SMALL, text_color=T.DANGER)
        max_lbl.pack(side="right")
        unit_data["max_lbl"] = max_lbl

        sub_container = ctk.CTkFrame(sub_section, fg_color="transparent")
        sub_container.pack(fill="x", padx=T.PAD_LG)
        unit_data["sub_container"] = sub_container

        ctk.CTkButton(
            sub_section, text="+ 수행평가 추가", font=T.FONT_SMALL,
            fg_color="transparent", text_color=T.PRIMARY,
            hover_color=T.PRIMARY_LIGHT, height=30, corner_radius=4,
            command=lambda d=unit_data: self._add_sub_eval(d),
        ).pack(anchor="w", padx=T.PAD_LG, pady=(T.PAD_SM, T.PAD_MD))

        self._units.append(unit_data)
        self._add_sub_eval(unit_data)
        self._on_change()

    def _remove_unit(self, unit_data: dict):
        if len(self._units) <= 1:
            return
        unit_data["frame"].destroy()
        self._units.remove(unit_data)
        self._on_change()

    def _on_unit_toggle(self, unit_data: dict):
        on = unit_data["upload_var"].get()
        lbl = unit_data.get("upload_lbl")
        if lbl:
            lbl.configure(text="파일 있음" if on else "제외",
                          text_color=T.SUCCESS if on else T.TEXT_MUTED)
        # 비율 입력 활성/비활성
        w_entry = unit_data.get("weight_entry")
        if w_entry:
            w_entry.configure(state="normal" if on else "disabled")
        # 수행평가 섹션 표시/숨김
        sub_section = unit_data.get("sub_section")
        if sub_section:
            if on:
                sub_section.pack(fill="x")
            else:
                sub_section.pack_forget()
        self._on_change()

    # ---- 수행평가 추가/제거 --------------------------------------------------

    def _add_sub_eval(self, unit_data: dict):
        idx = len(unit_data["sub_evals"])
        sub_data: dict = {
            "name_var":   tk.StringVar(value=""),
            "max_var":    tk.StringVar(value=""),
            "upload_var": tk.BooleanVar(value=True),
            "frame":      None,
            "upload_lbl": None,
            "max_entry":  None,   # 만점 입력 엔트리 참조
        }

        row = ctk.CTkFrame(unit_data["sub_container"], fg_color=T.BG_MAIN,
                           corner_radius=4)
        row.pack(fill="x", pady=2)
        sub_data["frame"] = row

        ctk.CTkLabel(row, text=f"{idx + 1}.", font=T.FONT_SMALL,
                     text_color=T.TEXT_MUTED, width=22).pack(side="left", padx=(6, 0))

        ctk.CTkLabel(row, text="이름:", font=T.FONT_SMALL,
                     text_color=T.TEXT_SUB).pack(side="left", padx=(4, 0))
        ctk.CTkEntry(
            row, textvariable=sub_data["name_var"],
            width=170, height=30,
            font=T.FONT_SMALL, corner_radius=4,
            fg_color=T.BG_CARD, border_color=T.BORDER,
            text_color=T.TEXT_MAIN, placeholder_text="(선택사항)",
        ).pack(side="left", padx=(4, T.PAD_SM))

        ctk.CTkLabel(row, text="만점:", font=T.FONT_SMALL,
                     text_color=T.TEXT_SUB).pack(side="left")
        max_entry = ctk.CTkEntry(
            row, textvariable=sub_data["max_var"],
            width=60, height=30,
            font=T.FONT_SMALL, corner_radius=4,
            fg_color=T.BG_CARD, border_color=T.BORDER,
            text_color=T.TEXT_MAIN, justify="right",
        )
        max_entry.pack(side="left", padx=(4, 2))
        max_entry.bind("<KeyRelease>", lambda e, ud=unit_data: self._on_change())
        sub_data["max_entry"] = max_entry
        ctk.CTkLabel(row, text="점", font=T.FONT_SMALL,
                     text_color=T.TEXT_SUB).pack(side="left")

        # x 버튼
        ctk.CTkButton(
            row, text="x", width=26, height=26,
            font=("맑은 고딕", 12, "bold"),
            fg_color="transparent", hover_color=T.DANGER_BG,
            text_color=T.TEXT_MUTED, border_width=0, corner_radius=4,
            command=lambda sd=sub_data, ud=unit_data: self._remove_sub_eval(ud, sd),
        ).pack(side="right", padx=(0, 4))

        # 파일 업로드 토글
        t_frame = ctk.CTkFrame(row, fg_color="transparent")
        t_frame.pack(side="right", padx=(0, T.PAD_SM))
        ctk.CTkSwitch(
            t_frame, variable=sub_data["upload_var"], text="",
            width=40, height=20,
            fg_color=T.BORDER, progress_color=T.SUCCESS,
            command=self._on_change,
        ).pack(side="left")
        upload_lbl = ctk.CTkLabel(t_frame, text="파일 있음",
                                  font=T.FONT_SMALL, text_color=T.SUCCESS, width=55)
        upload_lbl.pack(side="left", padx=(4, 0))
        sub_data["upload_lbl"] = upload_lbl
        sub_data["upload_var"].trace_add(
            "write", lambda *_, sd=sub_data: self._update_sub_toggle_label(sd))

        unit_data["sub_evals"].append(sub_data)
        self._on_change()

    def _update_sub_toggle_label(self, sub_data: dict):
        lbl = sub_data.get("upload_lbl")
        max_entry = sub_data.get("max_entry")
        if lbl is None:
            return
        on = sub_data["upload_var"].get()
        lbl.configure(text="파일 있음" if on else "제외",
                      text_color=T.SUCCESS if on else T.TEXT_MUTED)
        if max_entry:
            max_entry.configure(state="normal" if on else "disabled")

    def _remove_sub_eval(self, unit_data: dict, sub_data: dict):
        if len(unit_data["sub_evals"]) <= 1:
            return
        sub_data["frame"].destroy()
        unit_data["sub_evals"].remove(sub_data)
        self._on_change()

    # ---- 유효성 검사 ---------------------------------------------------------

    def _on_change(self):
        if self._lbl_total is None:
            return

        total_weight = 0.0
        valid = True
        unit_warn = ""

        # 정기시험 (토글 OFF 항목 제외)
        for name, var in self._exam_weight_vars.items():
            t_var = self._exam_toggle_vars.get(name)
            if t_var is not None and not t_var.get():
                continue  # 제외
            s = var.get().strip()
            if s == "":
                valid = False
            else:
                try:
                    v = float(s)
                    if v < 0:
                        raise ValueError
                    total_weight += v
                except ValueError:
                    valid = False

        # 능력단위
        for unit in self._units:
            unit_on = unit["upload_var"].get()
            if not unit_on:
                if unit["max_lbl"]:
                    unit["max_lbl"].configure(text="제외됨", text_color=T.TEXT_MUTED)
                continue  # 비율 검증 건너뜀

            w_str = unit["weight_var"].get().strip()
            if w_str == "":
                valid = False
            else:
                try:
                    w = float(w_str)
                    if w < 0:
                        raise ValueError
                    total_weight += w
                except ValueError:
                    valid = False

            active_subs = [s for s in unit["sub_evals"] if s["upload_var"].get()]
            all_sub_on = len(active_subs) == len(unit["sub_evals"])

            max_sum = 0.0
            max_ok = True
            for sub in active_subs:
                ms = sub["max_var"].get().strip()
                if ms == "":
                    max_ok = False
                    valid = False
                else:
                    try:
                        mv = float(ms)
                        if mv <= 0:
                            raise ValueError
                        max_sum += mv
                    except ValueError:
                        max_ok = False
                        valid = False

            if unit["max_lbl"]:
                if all_sub_on:
                    ok = max_ok and abs(max_sum - 100) < 0.001
                    unit["max_lbl"].configure(
                        text=f"만점 합계: {max_sum:.0f} / 100",
                        text_color=T.SUCCESS if ok else T.DANGER,
                    )
                    if max_ok and abs(max_sum - 100) > 0.001:
                        valid = False
                        unit_warn = "능력단위 내 수행평가 만점 합계가 100이 되어야 합니다."
                else:
                    unit["max_lbl"].configure(
                        text=f"만점 합계: {max_sum:.0f}점  ({len(active_subs)}개 활성)",
                        text_color=T.WARNING if max_ok else T.DANGER,
                    )

        color = T.SUCCESS if abs(total_weight - 100) < 0.001 else T.WARNING
        self._lbl_total.configure(text=f"합계: {total_weight:.1f} / 100", text_color=color)

        if not valid:
            self._lbl_warn.configure(
                text=f"  {unit_warn}" if unit_warn else "  모든 항목을 올바르게 입력하세요.")
            self._btn_next.configure(state="disabled")
            return

        if abs(total_weight - 100) > 0.001:
            self._lbl_warn.configure(
                text=f"  ℹ 비율 합계가 {total_weight:.1f}입니다. 입력된 합계를 기준으로 환산하여 계산됩니다.",
                text_color=T.WARNING)
        else:
            self._lbl_warn.configure(text="", text_color=T.DANGER)
        self._btn_next.configure(state="normal")

    # ---- 다음 단계 -----------------------------------------------------------

    def _on_next_click(self):
        eval_items = []

        # 정기시험 (토글 OFF 항목 제외)
        for name, var in self._exam_weight_vars.items():
            t_var = self._exam_toggle_vars.get(name)
            if t_var is not None and not t_var.get():
                continue
            eval_items.append(EvalItem(
                name=name,
                eval_type="exam",
                weight=float(var.get()),
                upload_enabled=True,
                files={},
            ))

        # 능력단위
        for i, unit in enumerate(self._units):
            unit_on = unit["upload_var"].get()
            unit_name = unit["name_var"].get().strip() or f"능력단위{i + 1}"
            weight_str = unit["weight_var"].get().strip()
            weight = float(weight_str) if weight_str else 0.0

            if not unit_on:
                eval_items.append(EvalItem(
                    name=unit_name,
                    eval_type="competency",
                    weight=weight,
                    upload_enabled=False,
                    files={},
                    sub_evals=[],
                ))
                continue

            sub_evals = []
            for j, sub in enumerate(unit["sub_evals"]):
                if not sub["upload_var"].get():
                    continue
                sub_name = sub["name_var"].get().strip()
                max_score = float(sub["max_var"].get())
                sub_evals.append(NCSSubEval(name=sub_name, max_score=max_score, files={}))

            eval_items.append(EvalItem(
                name=unit_name,
                eval_type="competency",
                weight=weight,
                upload_enabled=True,
                files={},
                sub_evals=sub_evals,
            ))

        self._on_next(eval_items)
