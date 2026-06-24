"""
Tkinter UI (가벼운 HUD).

  상단 줄 : [ROI 지정] [감시 토글] (좌)  ······  시각 (우)
  표       : TF 라벨(1·3·5·10·30) 1회 · 위=매수/매도 캐스케이드 · 아래=6×5 그리드
  하단     : 좌측 상태줄(진입 신호) + 우측 범례 (한 줄)

위젯은 build_ui()에서 한 번만 생성하고, refresh_ui()는 텍스트/색만 갱신한다.
※ 모든 칸은 테두리 두께(highlightthickness)를 항상 2로 고정하고 '색'만 바꾼다.
   (두께를 토글하면 칸 크기가 변해 레이아웃이 세로로 늘어나는 버그가 생김)
※ 감시 토글은 '텍스트만'으로 상태 표시(▶ 감시 중 / ■ 감시 정지). 색은 바꾸지 않는다.
"""

from __future__ import annotations

import os
import time
import tkinter as tk

from model import GROUP_145, GROUP_157, INDICATORS, TIMEFRAMES, S

# ── 색 ─────────────────────────────────────────────────────────
BG = "#14161a"
PANEL = "#1b1e24"
FG = "#e6e6e6"
SUB = "#8b929c"
EMPTY = "#23272e"
GROUP_LINE = "#3a3f46"
BTN = "#2b2f37"
ACCENT = "#ffd24a"

CELL = {
    S.LONG: ("#c0392b", "#ffffff"),  # 빨강
    S.SHORT: ("#2471c0", "#ffffff"),  # 파랑
    S.NEUTRAL: ("#3a3f46", "#9aa0a6"),  # 회색(횡보)
    S.UNCERTAIN: ("#5e4b1f", "#e0c97a"),  # 노랑(검출 실패)
}

# 감시 토글 버튼 텍스트(색 변경 없이 텍스트만으로 상태 표시)
TXT_RUNNING = "▶ 감시 중"
TXT_STOPPED = "■ 감시 정지"

# 그룹 라벨은 각 그룹의 '가운데 행'에만 표시
GROUP_TAG = {GROUP_145[1]: "145", GROUP_157[1]: "157"}  # 양자 → 145, N-1 → 157

FONT = ("Malgun Gothic", 9)
FONT_B = ("Malgun Gothic", 9, "bold")
GRPW = 4  # 그룹 태그 열 너비 (좌측 정렬)
NAMW = 6  # 지표 이름 열 너비 (우측 정렬)


def _cell(parent):
    # 테두리 두께는 항상 2로 고정(색만 바꿔 강조) → 크기 불변, 레이아웃 안 흔들림
    return tk.Label(
        parent,
        width=9,
        font=FONT,
        bg=EMPTY,
        fg=FG,
        bd=0,
        padx=2,
        pady=3,
        anchor="center",
        highlightthickness=2,
        highlightbackground=EMPTY,
    )


def _btn(parent, text, cmd):
    return tk.Button(
        parent,
        text=text,
        command=cmd,
        font=FONT_B,
        bg=BTN,
        fg=FG,
        activebackground=GROUP_LINE,
        activeforeground=FG,
        relief="flat",
        bd=0,
        padx=12,
        pady=4,
        cursor="hand2",
    )


def _fmt(since: float) -> str:
    return time.strftime("%H:%M:%S", time.localtime(since)) if since else "·"


def build_ui(root: tk.Tk, on_roi, on_toggle) -> dict:
    root.title("PST 모니터링")
    root.configure(bg=BG)
    root.attributes("-topmost", True)

    # 창/작업표시줄 아이콘 (파일이 있으면 적용, 없으면 무시)
    _here = os.path.dirname(os.path.abspath(__file__))
    try:
        root.iconbitmap(os.path.join(_here, "icon.ico"))
    except Exception:
        try:
            root.iconphoto(True, tk.PhotoImage(file=os.path.join(_here, "icon.png")))
        except Exception:
            pass

    w: dict = {"buy": {}, "sell": {}, "grid": {}}

    # ── 상단 줄: 버튼(좌) + 시각(우) ──────────────────────────
    bar = tk.Frame(root, bg=BG)
    bar.grid(row=0, column=0, sticky="ew", padx=12, pady=(8, 4))
    bar.columnconfigure(0, weight=1)

    left = tk.Frame(bar, bg=BG)
    left.grid(row=0, column=0, sticky="w")
    _btn(left, "ROI 지정", on_roi).pack(side="left", padx=(0, 6))
    w["toggle"] = _btn(left, TXT_STOPPED, on_toggle)  # 시작 시 감시 OFF(정지)
    w["toggle"].pack(side="left")
    w["roi_info"] = tk.Label(left, text="", font=FONT, bg=BG, fg=SUB)
    w["roi_info"].pack(side="left", padx=12)

    w["clock"] = tk.Label(bar, text="", font=FONT_B, bg=BG, fg=SUB)
    w["clock"].grid(row=0, column=1, sticky="e")

    # ── 표 ────────────────────────────────────────────────────
    t = tk.Frame(root, bg=PANEL, padx=10, pady=10)
    t.grid(row=1, column=0, padx=6, pady=6)
    ncols = len(TIMEFRAMES)
    TFCOL = 2  # TF 셀이 시작하는 열 (0=그룹, 1=이름)

    # 헤더 (TF 라벨 1회)
    tk.Label(t, text="", bg=PANEL).grid(row=0, column=0, columnspan=2)
    for j, tf in enumerate(TIMEFRAMES):
        tk.Label(t, text=f"{tf}분", width=9, font=FONT_B, bg=PANEL, fg=SUB).grid(
            row=0, column=j + TFCOL, pady=(0, 4)
        )

    # 매수 / 매도 (라벨은 라벨영역 가운데 정렬, 좌우여백 최소)
    for r, (name, key, color) in enumerate(
        [("매수", "buy", "#c0392b"), ("매도", "sell", "#2471c0")], start=1
    ):
        tk.Label(t, text=name, font=FONT_B, bg=PANEL, fg=color, anchor="center").grid(
            row=r, column=0, columnspan=2
        )
        for j, tf in enumerate(TIMEFRAMES):
            lbl = _cell(t)
            lbl.grid(row=r, column=j + TFCOL, padx=2, pady=2)
            w[key][tf] = lbl

    # 구분선
    tk.Frame(t, bg=GROUP_LINE, height=2).grid(
        row=3, column=0, columnspan=ncols + TFCOL, sticky="ew", pady=6
    )

    # 그리드: 6개 지표 (그룹·이름 모두 가운데 정렬)
    for i, ind in enumerate(INDICATORS):
        row = 4 + i
        tk.Label(
            t,
            text=GROUP_TAG.get(ind, ""),
            width=GRPW,
            font=FONT,
            bg=PANEL,
            fg=SUB,
            anchor="center",
        ).grid(row=row, column=0)
        tk.Label(
            t, text=ind, width=NAMW, font=FONT, bg=PANEL, fg=FG, anchor="center"
        ).grid(row=row, column=1)
        for j, tf in enumerate(TIMEFRAMES):
            lbl = _cell(t)
            lbl.grid(row=row, column=j + TFCOL, padx=2, pady=2)
            w["grid"][(tf, ind)] = lbl

    # ── 하단: 상태줄(좌) + 범례(우) 한 줄 ─────────────────────
    bottom = tk.Frame(root, bg=BG)
    bottom.grid(row=2, column=0, sticky="ew", padx=14, pady=(2, 10))
    bottom.columnconfigure(0, weight=1)
    w["status"] = tk.Label(
        bottom, text="대기 중", font=FONT_B, bg=BG, fg=SUB, anchor="w"
    )
    w["status"].grid(row=0, column=0, sticky="w")
    legend = tk.Frame(bottom, bg=BG)
    legend.grid(row=0, column=1, sticky="e")
    for txt, st in [
        ("롱", S.LONG),
        ("숏", S.SHORT),
        ("횡보", S.NEUTRAL),
        ("검출실패", S.UNCERTAIN),
    ]:
        bg, fg = CELL[st]
        tk.Label(legend, text=f" {txt} ", font=FONT, bg=bg, fg=fg, padx=4).pack(
            side="left", padx=3
        )

    return w


def refresh_ui(w: dict, cells, chains, triggers) -> None:
    # 그리드: 개별 지표 상태 (테두리는 bg와 같은 색 → 보이지 않음)
    for (tf, ind), lbl in w["grid"].items():
        c = cells[(tf, ind)]
        bg, fg = CELL[c.state]
        if c.state in (S.LONG, S.SHORT):
            text = _fmt(c.since)
        elif c.state == S.NEUTRAL:
            text = "횡보"
        else:
            text = "?"
        lbl.config(text=text, bg=bg, fg=fg, highlightbackground=bg)

    # 스트립: 방향별 체인 → TF 슬롯 (진입 시 1분 칸 '색'만 강조, 크기 불변)
    for key, direction in (("buy", S.LONG), ("sell", S.SHORT)):
        chain = dict(chains[direction])
        bg_on, fg_on = CELL[direction]
        trig = triggers[direction]
        for tf, lbl in w[key].items():
            if tf in chain:
                hot = trig and tf == 1
                lbl.config(
                    text=_fmt(chain[tf]),
                    bg=bg_on,
                    fg=fg_on,
                    highlightbackground=ACCENT if hot else bg_on,
                )
            else:
                lbl.config(text="·", bg=EMPTY, fg=SUB, highlightbackground=EMPTY)

    # 상태줄
    msgs = []
    if triggers[S.LONG]:
        msgs.append("▶ 매수 진입 신호")
    if triggers[S.SHORT]:
        msgs.append("▶ 매도 진입 신호")
    w["status"].config(
        text="   ".join(msgs) if msgs else "대기 중", fg=ACCENT if msgs else SUB
    )
