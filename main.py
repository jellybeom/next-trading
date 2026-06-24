"""
진입점.

  uv run main.py

현재는 더미 상태(mock)로 UI/캐스케이드 로직을 검증하는 단계.
검출 엔진이 준비되면 `import mock`을 `import detector as mock` 식으로 교체.
시작 시 감시는 '정지' 상태이며, [감시 토글] 버튼으로 시작/정지한다.
"""

from __future__ import annotations

import threading
import time
import tkinter as tk

import mock
from model import Model, S
from roi_select import select_roi
from ui import TXT_RUNNING, TXT_STOPPED, build_ui, refresh_ui

REFRESH_MS = 250  # UI 갱신 주기 (시계 = 살아있음 표시 겸용)


def _enable_dpi_awareness() -> None:
    """윈도우에서 텍스트가 흐려지지 않게."""
    try:
        from ctypes import windll

        windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass


def main() -> None:
    _enable_dpi_awareness()

    model = Model()
    running = threading.Event()  # 초기값: 정지(set 안 함)

    root = tk.Tk()
    ref: dict = {}

    def on_roi() -> None:
        roi = select_roi(root)
        if roi:
            ref["w"]["roi_info"].config(text="ROI 설정됨")
            print("[ROI]", roi)  # 좌표는 추후 config.json 저장으로 연결
        else:
            ref["w"]["roi_info"].config(text="ROI 선택 취소")

    def on_toggle() -> None:
        if running.is_set():
            running.clear()
            ref["w"]["toggle"].config(text=TXT_STOPPED)
        else:
            running.set()
            ref["w"]["toggle"].config(text=TXT_RUNNING)

    widgets = build_ui(root, on_roi, on_toggle)
    ref["w"] = widgets
    stop = mock.start(model, running)  # 더미 상태 공급 (감시 정지 중엔 대기)

    prev = {S.LONG: False, S.SHORT: False}

    def tick() -> None:
        cells, chains, triggers = model.evaluate()
        refresh_ui(widgets, cells, chains, triggers)
        widgets["clock"].config(text=time.strftime("%Y-%m-%d %H:%M:%S"))
        for d in (S.LONG, S.SHORT):
            if triggers[d] and not prev[d]:  # 진입 신호 상승엣지
                print(f"[진입 신호] {d.value} 캐스케이드 1분 편입")
                # TODO: notifier(로컬 비프 + Discord) 연결
            prev[d] = triggers[d]
        root.after(REFRESH_MS, tick)

    def on_close() -> None:
        stop.set()
        root.destroy()

    root.protocol("WM_DELETE_WINDOW", on_close)
    tick()
    root.mainloop()


if __name__ == "__main__":
    main()
