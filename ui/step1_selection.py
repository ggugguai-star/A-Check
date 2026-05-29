"""Step 1 -- 과목 유형 및 평가 종류 선택."""
from __future__ import annotations
import tkinter as tk
import customtkinter as ctk
from ui import theme as T


class Step1Frame(ctk.CTkFrame):
    def __init__(self, master, on_next):
        """
        on_next(subject_type, include_1st, include_2nd, perf_count)
          subject_type : "general" | "ncs"
          perf_count   : NCS 모드에서는 0 (무시)
        """
        super().__init__(master, fg_color=T.BG_MAIN)
        self._on_next = on_next
        self._subject_type = "general"
        self._build()

    def _build(self):
        card = ctk.CTkFrame(self, fg_color=T.BG_CARD, corner_radius=T.RADIUS,
                            border_width=1, border_color=T.BORDER)
        card.pack(fill="both", expand=True, padx=T.PAD_LG, pady=T.PAD_LG)

        _title = ctk.CTkFrame(card, fg_color="transparent")
        _title.pack(fill="x", padx=T.PAD_LG, pady=(T.PAD_LG, 4))
        ctk.CTkFrame(_title, width=4, height=26, fg_color=T.PRIMARY,
                     corner_radius=2).pack(side="left", padx=(0, T.PAD_SM))
        ctk.CTkLabel(_title, text="과목 유형 및 평가 종류 선택",
                     font=T.FONT_TITLE, text_color=T.TEXT_MAIN).pack(side="left")
        ctk.CTkLabel(card, text="A-Check에 포함할 평가를 선택하세요.",
                     font=T.FONT_BODY, text_color=T.TEXT_SUB).pack(
            anchor="w", padx=T.PAD_LG, pady=(0, T.PAD_SM))

        # ---- 나이스 안내 배너 -------------------------------------------------
        notice = ctk.CTkFrame(card, fg_color=T.PRIMARY_LIGHT, corner_radius=6,
                              border_width=1, border_color=T.PRIMARY)
        notice.pack(fill="x", padx=T.PAD_LG, pady=(0, T.PAD_MD))
        ctk.CTkLabel(notice,
                     text="ℹ  A-Check 할 평가를 선택해주세요.",
                     font=("맑은 고딕", 12, "bold"), text_color=T.PRIMARY).pack(
            anchor="w", padx=T.PAD_MD, pady=T.PAD_SM)

        ctk.CTkFrame(card, height=1, fg_color=T.BORDER).pack(
            fill="x", padx=T.PAD_LG, pady=(0, T.PAD_MD))

        # ---- 과목 유형 선택 --------------------------------------------------
        ctk.CTkLabel(card, text="과목 유형", font=("맑은 고딕", 11, "bold"),
                     text_color=T.TEXT_SUB).pack(anchor="w", padx=T.PAD_LG, pady=(0, 6))

        type_row = ctk.CTkFrame(card, fg_color="transparent")
        type_row.pack(anchor="w", padx=T.PAD_LG, pady=(0, T.PAD_MD))

        self._btn_general = ctk.CTkButton(
            type_row, text="일반 과목", width=130, height=38,
            font=T.FONT_BODY,
            fg_color=T.PRIMARY, text_color="white",
            hover_color=T.PRIMARY_DARK, corner_radius=T.BTN_RADIUS,
            command=lambda: self._set_type("general"),
        )
        self._btn_general.pack(side="left", padx=(0, T.PAD_SM))

        self._btn_ncs = ctk.CTkButton(
            type_row, text="NCS 과목", width=130, height=38,
            font=T.FONT_BODY,
            fg_color=T.BG_MAIN, text_color=T.TEXT_SUB,
            border_width=1, border_color=T.BORDER,
            hover_color=T.PRIMARY_LIGHT, corner_radius=T.BTN_RADIUS,
            command=lambda: self._set_type("ncs"),
        )
        self._btn_ncs.pack(side="left")

        ctk.CTkFrame(card, height=1, fg_color=T.BORDER).pack(
            fill="x", padx=T.PAD_LG, pady=(0, T.PAD_MD))

        # ---- 정기시험 (공통) -------------------------------------------------
        ctk.CTkLabel(card, text="정기시험", font=("맑은 고딕", 11, "bold"),
                     text_color=T.TEXT_SUB).pack(anchor="w", padx=T.PAD_LG, pady=(0, 6))

        self._var_1st = tk.BooleanVar(value=False)
        self._var_2nd = tk.BooleanVar(value=False)

        for var, label in [(self._var_1st, "1차 정기시험"),
                           (self._var_2nd, "2차 정기시험")]:
            ctk.CTkCheckBox(
                card, text=label, variable=var,
                font=T.FONT_BODY, text_color=T.TEXT_MAIN,
                fg_color=T.PRIMARY, hover_color=T.PRIMARY_DARK,
                checkmark_color="white",
                command=self._on_change,
            ).pack(anchor="w", padx=T.PAD_LG, pady=(0, T.PAD_SM))

        ctk.CTkFrame(card, height=1, fg_color=T.BORDER).pack(
            fill="x", padx=T.PAD_LG, pady=(0, T.PAD_MD))

        # ---- 조건부 영역 컨테이너 -------------------------------------------
        self._cond_area = ctk.CTkFrame(card, fg_color="transparent")
        self._cond_area.pack(fill="x", padx=T.PAD_LG)

        # 일반 과목 수행평가 섹션
        self._general_section = ctk.CTkFrame(self._cond_area, fg_color="transparent")
        ctk.CTkLabel(self._general_section, text="수행평가",
                     font=("맑은 고딕", 11, "bold"), text_color=T.TEXT_SUB).pack(
            anchor="w", pady=(0, 6))

        self._var_perf = tk.BooleanVar(value=False)
        self._var_perf_count = tk.StringVar(value="1")

        perf_row = ctk.CTkFrame(self._general_section, fg_color="transparent")
        perf_row.pack(anchor="w")

        self._cb_perf = ctk.CTkCheckBox(
            perf_row, text="수행평가", variable=self._var_perf,
            font=T.FONT_BODY, text_color=T.TEXT_MAIN,
            fg_color=T.PRIMARY, hover_color=T.PRIMARY_DARK,
            checkmark_color="white",
            command=self._on_change,
        )
        self._cb_perf.pack(side="left")

        ctk.CTkLabel(perf_row, text="  횟수:", font=T.FONT_BODY,
                     text_color=T.TEXT_SUB).pack(side="left")

        self._entry_count = ctk.CTkEntry(
            perf_row, textvariable=self._var_perf_count,
            width=60, height=T.INPUT_HEIGHT,
            font=T.FONT_BODY, corner_radius=6,
            fg_color=T.BG_MAIN, border_color=T.BORDER,
            text_color=T.TEXT_MAIN, state="disabled",
        )
        self._entry_count.pack(side="left", padx=(T.PAD_SM, 0))
        ctk.CTkLabel(perf_row, text="회", font=T.FONT_BODY,
                     text_color=T.TEXT_SUB).pack(side="left", padx=(4, 0))

        # NCS 안내 섹션
        self._ncs_section = ctk.CTkFrame(
            self._cond_area, fg_color=T.PRIMARY_LIGHT, corner_radius=8,
            border_width=1, border_color=T.PRIMARY)
        ctk.CTkLabel(
            self._ncs_section,
            text="NCS 과목 선택됨\n능력단위 및 수행평가 비율은 다음 단계에서 입력합니다.",
            font=T.FONT_BODY, text_color=T.PRIMARY, justify="left",
        ).pack(padx=T.PAD_MD, pady=T.PAD_MD)

        # 경고 + 다음 버튼
        self._lbl_warn = ctk.CTkLabel(card, text="", font=T.FONT_SMALL,
                                      text_color=T.DANGER)
        self._lbl_warn.pack(anchor="w", padx=T.PAD_LG, pady=(T.PAD_SM, 0))

        self._btn_next = ctk.CTkButton(
            card, text="다음 단계  →", font=T.FONT_BODY,
            fg_color=T.PRIMARY, hover_color=T.PRIMARY_DARK,
            height=T.BTN_HEIGHT, corner_radius=T.BTN_RADIUS,
            command=self._on_next_click, state="disabled",
        )
        self._btn_next.pack(anchor="e", padx=T.PAD_LG, pady=T.PAD_LG)

        self._set_type("general")

    # ---- 과목 유형 전환 -------------------------------------------------------

    def _set_type(self, subject_type: str):
        self._subject_type = subject_type
        if subject_type == "general":
            self._btn_general.configure(fg_color=T.PRIMARY, text_color="white",
                                        border_width=0)
            self._btn_ncs.configure(fg_color=T.BG_MAIN, text_color=T.TEXT_SUB,
                                    border_width=1, border_color=T.BORDER)
            self._ncs_section.pack_forget()
            self._general_section.pack(fill="x")
        else:
            self._btn_ncs.configure(fg_color=T.PRIMARY, text_color="white",
                                    border_width=0)
            self._btn_general.configure(fg_color=T.BG_MAIN, text_color=T.TEXT_SUB,
                                        border_width=1, border_color=T.BORDER)
            self._general_section.pack_forget()
            self._ncs_section.pack(fill="x", pady=(0, T.PAD_SM))
        self._on_change()

    # ---- 유효성 검사 ----------------------------------------------------------

    def _on_change(self):
        if self._subject_type == "general":
            perf_on = self._var_perf.get()
            self._entry_count.configure(state="normal" if perf_on else "disabled")
            any_selected = self._var_1st.get() or self._var_2nd.get() or perf_on
            if not any_selected:
                self._lbl_warn.configure(text="평가를 하나 이상 선택하세요.")
                self._btn_next.configure(state="disabled")
                return
            if perf_on:
                try:
                    cnt = int(self._var_perf_count.get())
                    if not (1 <= cnt <= 9):
                        raise ValueError
                except ValueError:
                    self._lbl_warn.configure(text="수행평가 횟수는 1~9 사이의 숫자로 입력하세요.")
                    self._btn_next.configure(state="disabled")
                    return
        # NCS: 정기시험 선택 여부와 무관하게 진행 가능 (능력단위는 Step2에서)

        self._lbl_warn.configure(text="")
        self._btn_next.configure(state="normal")

    def _on_next_click(self):
        perf_count = 0
        if self._subject_type == "general" and self._var_perf.get():
            try:
                perf_count = int(self._var_perf_count.get())
            except ValueError:
                perf_count = 1
        self._on_next(
            subject_type=self._subject_type,
            include_1st=self._var_1st.get(),
            include_2nd=self._var_2nd.get(),
            perf_count=perf_count,
        )
