"""
화면 영역(ROI) 드래그 선택기 — 외부 패키지 없이 tkinter만 사용.

전체화면 반투명 오버레이를 띄우고 드래그한 사각형의 화면 좌표를 반환한다.
반환 형식은 mss 호환: {"left","top","width","height"} (취소 시 None).
캘리브레이터에서 30개 ROI를 잡을 때 그대로 재사용한다.

※ 현재는 주 모니터 기준. 멀티모니터 음수 좌표 보정은 캘리브레이터 단계에서 다듬는다.
"""

from __future__ import annotations

import tkinter as tk

ACCENT = "#ffd24a"


def select_roi(parent: tk.Misc) -> dict | None:
    ov = tk.Toplevel(parent)
    ov.attributes("-fullscreen", True)
    ov.attributes("-topmost", True)
    try:
        ov.attributes("-alpha", 0.30)  # 반투명 (아래 화면이 비쳐 보임)
    except tk.TclError:
        pass
    ov.configure(bg="black", cursor="crosshair")

    cv = tk.Canvas(ov, highlightthickness=0, bg="black")
    cv.pack(fill="both", expand=True)
    cv.create_text(
        20,
        20,
        anchor="nw",
        fill=ACCENT,
        font=("Malgun Gothic", 12),
        text="드래그하여 영역을 선택하세요 · ESC 취소",
    )

    st = {"cx": 0, "cy": 0, "sx": 0, "sy": 0, "rect": None, "res": None}

    def press(e):
        st["cx"], st["cy"] = e.x, e.y  # 캔버스 좌표(사각형 그리기용)
        st["sx"], st["sy"] = e.x_root, e.y_root  # 화면 절대 좌표(결과용)
        if st["rect"]:
            cv.delete(st["rect"])
        st["rect"] = cv.create_rectangle(e.x, e.y, e.x, e.y, outline=ACCENT, width=2)

    def drag(e):
        if st["rect"]:
            cv.coords(st["rect"], st["cx"], st["cy"], e.x, e.y)

    def release(e):
        left, top = min(st["sx"], e.x_root), min(st["sy"], e.y_root)
        width, height = abs(e.x_root - st["sx"]), abs(e.y_root - st["sy"])
        if width > 4 and height > 4:
            st["res"] = {"left": left, "top": top, "width": width, "height": height}
        ov.destroy()

    def cancel(_=None):
        ov.destroy()

    cv.bind("<ButtonPress-1>", press)
    cv.bind("<B1-Motion>", drag)
    cv.bind("<ButtonRelease-1>", release)
    ov.bind("<Escape>", cancel)
    ov.grab_set()
    parent.wait_window(ov)
    return st["res"]
