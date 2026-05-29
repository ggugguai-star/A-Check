"""Step 4 — 성적 결과 표시."""
from __future__ import annotations
import threading
import tkinter as tk
from tkinter import filedialog, messagebox
import customtkinter as ctk
from ui import theme as T
from core.grade_calculator import CalcResult, RATIO_THRESHOLD


class Step4Frame(ctk.CTkFrame):
    def __init__(self, master, calc_fn, on_restart):
        super().__init__(master, fg_color=T.BG_MAIN)
        self._calc_fn = calc_fn
        self._on_restart = on_restart
        self._result: CalcResult | None = None
        self._build_loading()
        self._run_calc()

    def _build_loading(self):
        self._loading_frame = ctk.CTkFrame(self, fg_color=T.BG_CARD,
                                           corner_radius=T.RADIUS,
                                           border_width=1, border_color=T.BORDER)
        self._loading_frame.pack(fill="both", expand=True,
                                 padx=T.PAD_LG, pady=T.PAD_LG)
        ctk.CTkLabel(self._loading_frame, text="성적 계산 중...",
                     font=T.FONT_TITLE, text_color=T.TEXT_MAIN).pack(
            expand=True, pady=(80, T.PAD_MD))
        self._progress = ctk.CTkProgressBar(self._loading_frame,
                                            width=400, mode="indeterminate",
                                            fg_color=T.BORDER,
                                            progress_color=T.PRIMARY)
        self._progress.pack(expand=True, pady=(0, T.PAD_MD))
        self._progress.start()
        self._lbl_status = ctk.CTkLabel(self._loading_frame, text="파일을 읽는 중입니다...",
                                        font=T.FONT_BODY, text_color=T.TEXT_SUB)
        self._lbl_status.pack(expand=True, pady=(0, 80))

    def _run_calc(self):
        def worker():
            try:
                result = self._calc_fn()
                self.after(0, lambda: self._show_results(result))
            except Exception as exc:
                self.after(0, lambda: self._show_error(str(exc)))
        threading.Thread(target=worker, daemon=True).start()

    def _show_results(self, result: CalcResult):
        self._result = result
        self._progress.stop()
        self._loading_frame.destroy()

        scroll = ctk.CTkScrollableFrame(self, fg_color=T.BG_MAIN, corner_radius=0)
        scroll.pack(fill="both", expand=True, padx=0, pady=0)

        summary = ctk.CTkFrame(scroll, fg_color=T.BG_CARD, corner_radius=T.RADIUS,
                               border_width=1, border_color=T.BORDER)
        summary.pack(fill="x", padx=T.PAD_LG, pady=(T.PAD_LG, T.PAD_SM))

        is_prediction = result.effective_max < 99.99
        title_text = "A-Check 결과  (예측)" if is_prediction else "A-Check 결과"
        _title = ctk.CTkFrame(summary, fg_color="transparent")
        _title.pack(fill="x", padx=T.PAD_LG, pady=(T.PAD_LG, 4))
        ctk.CTkFrame(_title, width=4, height=26, fg_color=T.PRIMARY,
                     corner_radius=2).pack(side="left", padx=(0, T.PAD_SM))
        ctk.CTkLabel(_title, text=title_text,
                     font=T.FONT_TITLE, text_color=T.TEXT_MAIN).pack(side="left")

        if is_prediction:
            pred_bar = ctk.CTkFrame(summary, fg_color=T.WARNING_BG,
                                    corner_radius=6, border_width=1,
                                    border_color=T.WARNING)
            pred_bar.pack(fill="x", padx=T.PAD_LG, pady=(4, T.PAD_SM))
            ctk.CTkLabel(
                pred_bar,
                text=f"만점 {result.effective_max:.0f}점 기준 예측 성적입니다."
                     f"  (미포함 평가: {100 - result.effective_max:.0f}점)",
                font=T.FONT_SMALL, text_color=T.WARNING,
            ).pack(padx=T.PAD_MD, pady=6)
        else:
            ctk.CTkFrame(summary, height=4, fg_color="transparent").pack()

        stats = ctk.CTkFrame(summary, fg_color="transparent")
        stats.pack(fill="x", padx=T.PAD_LG, pady=(0, T.PAD_MD))

        self._stat_card(stats, "전체 학생 수", f"{result.total}명", 0, T.TEXT_MUTED)
        self._stat_card(stats, "90% 이상",
                        f"{result.above_90}명  ({result.ratio:.1f}%)", 1, T.PRIMARY)
        self._stat_card(stats, "허용 기준", f"{RATIO_THRESHOLD}% 이하", 2, T.SUCCESS)

        # 기준 충족 → 초록 배지 / 초과 → 배지 없이 아래 카드에 통합
        if not result.exceeded:
            badge = ctk.CTkFrame(summary, fg_color=T.SUCCESS_BG,
                                 corner_radius=6, border_width=1, border_color=T.SUCCESS)
            badge.pack(fill="x", padx=T.PAD_LG, pady=(0, T.PAD_LG))
            ctk.CTkLabel(badge, text=f"✓  기준 충족  ({result.ratio:.1f}%)",
                         font=T.FONT_BADGE, text_color=T.SUCCESS).pack(
                padx=T.PAD_MD, pady=T.PAD_SM)
        else:
            ctk.CTkFrame(summary, height=T.PAD_SM, fg_color="transparent").pack()

        if result.exceeded and result.excess_list:
            excess_count = len(result.excess_list)
            min_count = result.excess_min_count
            has_ties = excess_count > min_count
            tie_count = excess_count - min_count

            excess_card = ctk.CTkFrame(scroll, fg_color=T.BG_CARD,
                                       corner_radius=T.RADIUS,
                                       border_width=1, border_color=T.DANGER)
            excess_card.pack(fill="x", padx=T.PAD_LG, pady=(0, T.PAD_SM))

            # ── 통합 배너: 초과 현황 + 세부 인원 (동일 비중) ──────────────────
            banner = ctk.CTkFrame(excess_card, fg_color=T.DANGER_BG, corner_radius=0)
            banner.pack(fill="x")

            ctk.CTkLabel(
                banner,
                text=f"⚠  23.9% 초과  ({result.ratio:.1f}%)  —  조정 필요",
                font=T.FONT_BADGE, text_color=T.DANGER,
            ).pack(anchor="w", padx=T.PAD_LG, pady=(T.PAD_MD, 4))

            if has_ties:
                boundary = result.excess_list[-1].final_score
                detail = (
                    f"최소 조정 인원  {min_count}명  ·  "
                    f"경계 점수({boundary:.2f}점)에 동점자 {tie_count}명 포함  ·  "
                    f"조정 가능 대상 총  {excess_count}명"
                )
            else:
                detail = f"조정 대상 총  {excess_count}명"

            ctk.CTkLabel(
                banner, text=detail,
                font=T.FONT_BADGE, text_color=T.DANGER,
            ).pack(anchor="w", padx=T.PAD_LG, pady=(0, T.PAD_MD))

            ctk.CTkFrame(excess_card, height=1, fg_color=T.DANGER).pack(fill="x")

            # ── 명단 타이틀 ───────────────────────────────────────────────────
            _title = ctk.CTkFrame(excess_card, fg_color="transparent")
            _title.pack(fill="x", padx=T.PAD_LG, pady=(T.PAD_MD, 4))
            ctk.CTkFrame(_title, width=4, height=20, fg_color=T.DANGER,
                         corner_radius=2).pack(side="left", padx=(0, T.PAD_SM))
            ctk.CTkLabel(_title, text="조정 대상 학생 명단",
                         font=T.FONT_H2, text_color=T.DANGER).pack(side="left")

            # ── 테이블 ────────────────────────────────────────────────────────
            tbl = ctk.CTkFrame(excess_card, fg_color="transparent")
            tbl.pack(fill="x", padx=T.PAD_LG, pady=(T.PAD_SM, T.PAD_MD))

            for col, (header, w) in enumerate([("반", 80), ("번호", 80), ("성적비율(%)", 140)]):
                ctk.CTkLabel(tbl, text=header, font=("맑은 고딕", 11, "bold"),
                             text_color=T.PRIMARY, width=w, anchor="center",
                             fg_color=T.PRIMARY_LIGHT, corner_radius=4).grid(
                    row=0, column=col, padx=2, pady=2, sticky="ew")

            for r_idx, rec in enumerate(result.excess_list, start=1):
                bg = T.BG_CARD if r_idx % 2 == 0 else T.BG_MAIN
                for col, (val, w) in enumerate([
                    (f"{rec.class_num}반", 80),
                    (f"{rec.student_num}번", 80),
                    (f"{rec.final_score:.2f}%", 140),
                ]):
                    ctk.CTkLabel(tbl, text=val, font=T.FONT_BODY,
                                 text_color=T.TEXT_MAIN, width=w, anchor="center",
                                 fg_color=bg, corner_radius=4).grid(
                        row=r_idx, column=col, padx=2, pady=1, sticky="ew")

        btn_bar = ctk.CTkFrame(self, fg_color=T.BG_CARD,
                               border_width=1, border_color=T.BORDER,
                               corner_radius=0)
        btn_bar.pack(fill="x", side="bottom")

        btn_inner = ctk.CTkFrame(btn_bar, fg_color="transparent")
        btn_inner.pack(fill="x", padx=T.PAD_LG, pady=T.PAD_MD)

        ctk.CTkButton(
            btn_inner, text="처음으로", font=T.FONT_BODY,
            fg_color=T.BG_MAIN, hover_color=T.PRIMARY_LIGHT,
            text_color=T.PRIMARY, border_width=1, border_color=T.BORDER,
            height=T.BTN_HEIGHT, corner_radius=T.BTN_RADIUS,
            command=self._on_restart,
        ).pack(side="left")

        ctk.CTkButton(
            btn_inner, text="결과 Excel 저장", font=T.FONT_BODY,
            fg_color=T.SUCCESS, hover_color="#059669",
            height=T.BTN_HEIGHT, corner_radius=T.BTN_RADIUS,
            command=self._save_excel,
        ).pack(side="right")

    def _stat_card(self, parent, label: str, value: str, col: int,
                   accent: str = T.PRIMARY):
        card = ctk.CTkFrame(parent, fg_color=T.BG_CARD,
                            corner_radius=8, border_width=1,
                            border_color=T.BORDER)
        card.grid(row=0, column=col, padx=(0, T.PAD_SM), sticky="ew")
        parent.grid_columnconfigure(col, weight=1)
        # 상단 컬러 바
        ctk.CTkFrame(card, height=4, fg_color=accent,
                     corner_radius=4).pack(fill="x")
        ctk.CTkLabel(card, text=value,
                     font=("맑은 고딕", 16, "bold"),
                     text_color=T.TEXT_MAIN).pack(padx=T.PAD_MD, pady=(T.PAD_SM, 2))
        ctk.CTkLabel(card, text=label,
                     font=T.FONT_SMALL,
                     text_color=T.TEXT_SUB).pack(padx=T.PAD_MD, pady=(0, T.PAD_SM))

    def _show_error(self, msg: str):
        self._progress.stop()
        self._loading_frame.destroy()

        err = ctk.CTkFrame(self, fg_color=T.DANGER_BG, corner_radius=T.RADIUS,
                           border_width=1, border_color=T.DANGER)
        err.pack(fill="both", expand=True, padx=T.PAD_LG, pady=T.PAD_LG)

        ctk.CTkLabel(err, text="오류가 발생했습니다",
                     font=T.FONT_TITLE, text_color=T.DANGER).pack(
            expand=True, pady=(80, T.PAD_MD))
        ctk.CTkLabel(err, text=msg, font=T.FONT_BODY,
                     text_color=T.TEXT_MAIN, wraplength=500).pack(
            expand=True, pady=(0, T.PAD_MD))
        ctk.CTkButton(err, text="처음으로", font=T.FONT_BODY,
                      fg_color=T.DANGER, hover_color="#DC2626",
                      height=T.BTN_HEIGHT, corner_radius=T.BTN_RADIUS,
                      command=self._on_restart).pack(expand=True, pady=(0, 80))

    def _save_excel(self):
        if self._result is None:
            return
        try:
            import openpyxl
            from openpyxl.styles import Font, PatternFill, Alignment
        except ImportError:
            messagebox.showerror("오류", "openpyxl이 설치되어 있지 않습니다.")
            return

        path = filedialog.asksaveasfilename(
            defaultextension=".xlsx",
            filetypes=[("Excel 파일", "*.xlsx")],
            title="결과 파일 저장",
        )
        if not path:
            return

        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "성적 결과"

        header_font = Font(bold=True, color="FFFFFF")
        header_fill = PatternFill("solid", fgColor="3B82F6")
        center = Alignment(horizontal="center")

        ws.append(["반", "번호", "최종성적"])
        for cell in ws[1]:
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = center

        for rec in self._result.records:
            ws.append([rec.class_num, rec.student_num, rec.final_score])

        ws2 = wb.create_sheet("요약")
        ws2.append(["항목", "값"])
        ws2.append(["전체 학생 수", self._result.total])
        ws2.append(["산출 기준 만점 (weight 합계)", self._result.effective_max])
        ws2.append(["90% 이상 인원", self._result.above_90])
        ws2.append(["90% 이상 비율 (%)", self._result.ratio])
        ws2.append(["기준 초과 여부", "초과" if self._result.exceeded else "충족"])

        if self._result.exceeded and self._result.excess_list:
            ws3 = wb.create_sheet("조정 대상")
            ws3.append(["반", "번호", "성적비율(%)"])
            for rec in self._result.excess_list:
                ws3.append([rec.class_num, rec.student_num, rec.final_score])

        wb.save(path)
        messagebox.showinfo("저장 완료", f"결과가 저장되었습니다.\n{path}")