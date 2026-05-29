"""디자인 시스템 — 색상, 폰트, 공통 스타일 상수."""

# ── Colors ────────────────────────────────────────────────────────────────────
PRIMARY       = "#7C3AED"   # deep violet
PRIMARY_DARK  = "#6D28D9"
PRIMARY_LIGHT = "#EDE9FE"   # soft lavender

BG_MAIN  = "#F5F3FF"   # 연한 라벤더 배경
BG_CARD  = "#FFFFFF"
BORDER   = "#DDD6FE"   # violet-tinted border

TEXT_MAIN  = "#1E1B4B"   # dark indigo
TEXT_SUB   = "#6B7280"
TEXT_MUTED = "#9CA3AF"

SUCCESS      = "#10B981"
SUCCESS_BG   = "#ECFDF5"
WARNING      = "#F59E0B"
WARNING_BG   = "#FFFBEB"
DANGER       = "#EF4444"
DANGER_BG    = "#FEF2F2"

STEP_ACTIVE   = PRIMARY
STEP_DONE     = SUCCESS
STEP_INACTIVE = "#C4B5FD"   # muted violet

# ── Fonts (맑은 고딕 / Malgun Gothic) ─────────────────────────────────────────
FONT_TITLE  = ("맑은 고딕", 20, "bold")
FONT_H2     = ("맑은 고딕", 15, "bold")
FONT_BODY   = ("맑은 고딕", 13)
FONT_SMALL  = ("맑은 고딕", 11)
FONT_BADGE  = ("맑은 고딕", 12, "bold")

# ── Spacing ───────────────────────────────────────────────────────────────────
PAD_LG = 24
PAD_MD = 16
PAD_SM = 8

# ── Widget defaults ───────────────────────────────────────────────────────────
RADIUS      = 14    # 카드·일반 위젯 모서리 반지름
BTN_RADIUS  = 22    # 네비게이션 버튼 — pill 형태
BTN_HEIGHT  = 46
INPUT_HEIGHT = 38
