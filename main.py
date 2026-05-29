"""A-Check -- 진입점 및 위자드 컨트롤러."""
from __future__ import annotations
import sys
import os

if getattr(sys, "frozen", False):
    BASE_DIR = sys._MEIPASS  # type: ignore[attr-defined]
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))

sys.path.insert(0, BASE_DIR)

import customtkinter as ctk
from ui import theme as T
from ui.step1_selection import Step1Frame
from ui.step2_weights import Step2Frame
from ui.step3_upload import Step3Frame
from ui.step4_results import Step4Frame
from core.grade_calculator import EvalItem, calculate
from version import VERSION, GITHUB_OWNER, GITHUB_REPO
from core.updater import check_update as _check_update_async

ctk.set_appearance_mode("light")
ctk.set_default_color_theme("blue")

WINDOW_W = 860
WINDOW_H = 700
TITLE    = "A-Check"
STEPS    = ["평가 선택", "비율 입력", "파일 업로드", "결과 확인"]

_1ST_EXAM = "1차 정기시험"
_2ND_EXAM = "2차 정기시험"


class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        try:
            from tkinterdnd2 import TkinterDnD
            TkinterDnD._require(self)
        except Exception:
            pass

        self.title(TITLE)
        self.geometry(f"{WINDOW_W}x{WINDOW_H}")
        self.minsize(720, 580)
        self.configure(fg_color=T.BG_MAIN)

        # ---- 업데이트 상태 ---------------------------------------------------
        self._release_url: str = ""

        # ---- 공통 상태 -------------------------------------------------------
        self._subject_type: str = "general"

        # 일반 과목 상태
        self._eval_names: list[str] = []
        self._eval_types: dict[str, str] = {}
        self._weights: dict[str, float] = {}
        self._upload_needed: list[str] = []
        self._file_map: dict[str, dict[str, str]] = {}

        # NCS 과목 상태
        self._ncs_include_1st: bool = False
        self._ncs_include_2nd: bool = False
        self._ncs_eval_items: list[EvalItem] = []

        self._build_header()
        self._content = ctk.CTkFrame(self, fg_color=T.BG_MAIN)
        self._content.pack(fill="both", expand=True)
        self._go_step1()
        self.after(2000, self._check_update)  # UI 로드 완료 후 업데이트 확인

    # ---- 헤더 ----------------------------------------------------------------

    def _open_manual(self):
        import webbrowser
        if getattr(sys, "frozen", False):
            html_path = os.path.join(sys._MEIPASS, "help.html")
        else:
            html_path = os.path.join(BASE_DIR, "help.html")
        webbrowser.open(f"file:///{html_path}")

    def _check_update(self):
        _check_update_async(
            GITHUB_OWNER, GITHUB_REPO, VERSION,
            lambda v, url: self.after(0, self._show_update_banner, v, url),
        )

    def _show_update_banner(self, version: str, url: str):
        self._release_url = url
        self._update_lbl.configure(text=f"🔔  새 버전 v{version} 출시")
        self._update_pill.pack(side="left", padx=(T.PAD_SM, 0))

    def _open_release_page(self):
        import webbrowser
        webbrowser.open(
            self._release_url or
            f"https://github.com/{GITHUB_OWNER}/{GITHUB_REPO}/releases/latest"
        )

    def _build_header(self):
        # 상단 액센트 바 (4px 바이올렛 스트라이프)
        ctk.CTkFrame(self, height=4, fg_color=T.PRIMARY,
                     corner_radius=0).pack(fill="x", side="top")

        hdr = ctk.CTkFrame(self, fg_color=T.BG_CARD, corner_radius=0, border_width=0)
        hdr.pack(fill="x", side="top")

        inner = ctk.CTkFrame(hdr, fg_color="transparent")
        inner.pack(fill="x", padx=T.PAD_LG, pady=T.PAD_SM)

        ctk.CTkLabel(inner, text=TITLE, font=T.FONT_H2,
                     text_color=T.PRIMARY).pack(side="left")
        ctk.CTkButton(
            inner, text="사용 설명서", font=("맑은 고딕", 10),
            fg_color=T.PRIMARY_LIGHT, text_color=T.PRIMARY,
            hover_color=T.BORDER,
            border_width=1, border_color=T.PRIMARY,
            height=26, width=86, corner_radius=13,
            command=self._open_manual,
        ).pack(side="left", padx=(T.PAD_SM, 0))

        # ---- 업데이트 알림 (숨겨진 상태로 시작) ----------------------------
        self._update_pill = ctk.CTkFrame(
            inner, fg_color=T.WARNING_BG, corner_radius=14,
            border_width=1, border_color=T.WARNING)
        self._update_lbl = ctk.CTkLabel(
            self._update_pill, text="",
            font=("맑은 고딕", 10), text_color=T.WARNING)
        self._update_lbl.pack(side="left", padx=(10, 4), pady=4)
        ctk.CTkButton(
            self._update_pill, text="다운로드", font=("맑은 고딕", 10, "bold"),
            fg_color=T.WARNING, text_color="white",
            hover_color="#D97706",
            height=22, width=72, corner_radius=11,
            command=self._open_release_page,
        ).pack(side="left", padx=(0, 8), pady=4)
        # _update_pill 은 pack 하지 않음 — 업데이트 발견 시에만 표시

        step_row = ctk.CTkFrame(inner, fg_color="transparent")
        step_row.pack(side="right")

        self._step_circles: list[ctk.CTkLabel] = []
        self._step_name_labels: list[ctk.CTkLabel] = []

        for i, name in enumerate(STEPS):
            if i > 0:
                ctk.CTkFrame(step_row, width=36, height=2,
                             fg_color=T.PRIMARY_LIGHT).pack(side="left", pady=(0, 16))

            col = ctk.CTkFrame(step_row, fg_color="transparent")
            col.pack(side="left")

            circle = ctk.CTkLabel(
                col, text=str(i + 1),
                width=28, height=28,
                font=("맑은 고딕", 11, "bold"),
                fg_color=T.STEP_INACTIVE, text_color="white",
                corner_radius=14,
            )
            circle.pack()

            name_lbl = ctk.CTkLabel(
                col, text=name,
                font=("맑은 고딕", 10),
                text_color=T.STEP_INACTIVE,
            )
            name_lbl.pack(pady=(3, 0))

            self._step_circles.append(circle)
            self._step_name_labels.append(name_lbl)

        ctk.CTkFrame(self, height=1, fg_color=T.BORDER).pack(fill="x", side="top")

    def _set_step(self, active: int):
        for i, (circle, lbl) in enumerate(
                zip(self._step_circles, self._step_name_labels)):
            if i < active:
                circle.configure(fg_color=T.SUCCESS, text="✓",
                                 font=("맑은 고딕", 12, "bold"))
                lbl.configure(text_color=T.SUCCESS, font=("맑은 고딕", 10))
            elif i == active:
                circle.configure(fg_color=T.PRIMARY, text=str(i + 1),
                                 font=("맑은 고딕", 11, "bold"))
                lbl.configure(text_color=T.PRIMARY, font=("맑은 고딕", 10, "bold"))
            else:
                circle.configure(fg_color=T.STEP_INACTIVE, text=str(i + 1),
                                 font=("맑은 고딕", 11, "bold"))
                lbl.configure(text_color=T.STEP_INACTIVE, font=("맑은 고딕", 10))

    def _clear_content(self):
        for w in self._content.winfo_children():
            w.destroy()

    # ---- Step 1 --------------------------------------------------------------

    def _go_step1(self):
        self._clear_content()
        self._set_step(0)
        Step1Frame(self._content, on_next=self._step1_done).pack(
            fill="both", expand=True)

    def _step1_done(self, subject_type: str, include_1st: bool,
                    include_2nd: bool, perf_count: int):
        self._subject_type = subject_type

        if subject_type == "ncs":
            self._ncs_include_1st = include_1st
            self._ncs_include_2nd = include_2nd
        else:
            names, types = [], {}
            if include_1st:
                names.append(_1ST_EXAM); types[_1ST_EXAM] = "exam"
            if include_2nd:
                names.append(_2ND_EXAM); types[_2ND_EXAM] = "exam"
            for i in range(1, perf_count + 1):
                n = f"수행평가{i}"
                names.append(n); types[n] = "performance"
            self._eval_names = names
            self._eval_types = types

        self._go_step2()

    # ---- Step 2 --------------------------------------------------------------

    def _go_step2(self):
        self._clear_content()
        self._set_step(1)

        if self._subject_type == "ncs":
            from ui.step2_ncs import Step2NCSFrame
            Step2NCSFrame(
                self._content,
                include_1st=self._ncs_include_1st,
                include_2nd=self._ncs_include_2nd,
                on_next=self._step2_ncs_done,
                on_back=self._go_step1,
            ).pack(fill="both", expand=True)
        else:
            Step2Frame(
                self._content,
                eval_names=self._eval_names,
                on_next=self._step2_done,
                on_back=self._go_step1,
            ).pack(fill="both", expand=True)

    def _step2_done(self, weights: dict[str, float], upload_needed: list[str],
                    name_map: dict[str, str] | None = None):
        if name_map:
            self._eval_names = [name_map.get(n, n) for n in self._eval_names]
            self._eval_types = {name_map.get(n, n): t for n, t in self._eval_types.items()}
        self._weights = weights
        self._upload_needed = upload_needed
        self._go_step3()

    def _step2_ncs_done(self, eval_items: list[EvalItem]):
        self._ncs_eval_items = eval_items
        self._go_step3()

    # ---- Step 3 --------------------------------------------------------------

    def _go_step3(self):
        self._clear_content()
        self._set_step(2)

        if self._subject_type == "ncs":
            from ui.step3_ncs import Step3NCSFrame
            Step3NCSFrame(
                self._content,
                eval_items=self._ncs_eval_items,
                on_next=self._step3_ncs_done,
                on_back=self._go_step2,
            ).pack(fill="both", expand=True)
        else:
            Step3Frame(
                self._content,
                upload_needed=self._upload_needed,
                on_next=self._step3_done,
                on_back=self._go_step2,
            ).pack(fill="both", expand=True)

    def _step3_done(self, file_map: dict[str, dict[str, str]]):
        self._file_map = file_map
        self._go_step4()

    def _step3_ncs_done(self, eval_items: list[EvalItem]):
        self._ncs_eval_items = eval_items
        self._go_step4()

    # ---- Step 4 --------------------------------------------------------------

    def _go_step4(self):
        self._clear_content()
        self._set_step(3)

        if self._subject_type == "ncs":
            ncs_items = self._ncs_eval_items

            def calc_fn():
                return calculate(ncs_items)

        else:
            predict_2nd = (_1ST_EXAM in self._eval_names and
                           _2ND_EXAM in self._eval_names)

            def calc_fn():
                eval_items = []
                for name in self._eval_names:
                    if name not in self._weights:
                        continue  # 2차 정기시험 등 비율 입력 없는 항목 제외
                    if name == _2ND_EXAM and predict_2nd:
                        files   = self._file_map.get(_1ST_EXAM, {})
                        enabled = True
                    else:
                        files   = self._file_map.get(name, {})
                        enabled = name in self._upload_needed

                    eval_items.append(EvalItem(
                        name=name,
                        eval_type=self._eval_types[name],
                        weight=self._weights[name],
                        upload_enabled=enabled,
                        files=files,
                    ))
                return calculate(eval_items)

        Step4Frame(
            self._content,
            calc_fn=calc_fn,
            on_restart=self._go_step1,
        ).pack(fill="both", expand=True)


if __name__ == "__main__":
    app = App()
    app.mainloop()
