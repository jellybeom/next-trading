"""
더미 상태 공급기 — 검출 엔진(detector.py)을 붙이기 전 UI/로직 검증용 임시 드라이버.

  start(model, running) 로 시작. running(Event)이 set이면 갱신, clear면 일시정지.
  (감시 시작/중지 버튼이 running을 토글한다.)

시나리오 반복:
  1) 노이즈: 무작위 셀 변경 (145는 횡보까지, 모든 지표는 검출실패까지 가능)
  2) 캐스케이드 데모: 한 방향으로 여러 TF를 내림차순 정렬 → 진입 신호 확인
  3) 체인 해제: 1분을 반대로 뒤집어 신호가 사라지는지 확인

나중에 이 파일을 실제 detector.py로 교체하면 된다.
"""

from __future__ import annotations

import random
import threading

from model import GROUP_145, INDICATORS, TIMEFRAMES, S


def _set_tf(model, tf: int, direction: S) -> None:
    for ind in INDICATORS:
        model.set_cell(tf, ind, direction)


def _opts(ind: str):
    # 145: 롱/숏/횡보/검출실패  |  157: 롱/숏/검출실패 (횡보 없음)
    if ind in GROUP_145:
        return [S.LONG, S.SHORT, S.NEUTRAL, S.UNCERTAIN]
    return [S.LONG, S.SHORT, S.UNCERTAIN]


def _gate(stop: threading.Event, running: threading.Event) -> bool:
    """일시정지면 재개될 때까지 대기. 종료 요청이면 True."""
    while not running.is_set():
        if stop.wait(0.1):
            return True
    return stop.is_set()


def _loop(model, stop: threading.Event, running: threading.Event) -> None:
    demos = [[10, 5, 3, 1], [30, 10, 5, 3, 1], [5, 3, 1], [10, 1], [30, 5, 3, 1]]
    while not stop.is_set():
        # 1) 노이즈
        for _ in range(8):
            if _gate(stop, running):
                return
            ind = random.choice(INDICATORS)
            model.set_cell(random.choice(TIMEFRAMES), ind, random.choice(_opts(ind)))
            if stop.wait(0.25):
                return

        # 2) 내림차순 캐스케이드 데모
        direction = random.choice([S.LONG, S.SHORT])
        for tf in random.choice(demos):
            if _gate(stop, running):
                return
            _set_tf(model, tf, direction)
            if stop.wait(0.8):
                return
        if stop.wait(2.5):
            return

        # 3) 체인 해제 (1분을 반대로)
        if _gate(stop, running):
            return
        _set_tf(model, 1, S.SHORT if direction == S.LONG else S.LONG)
        if stop.wait(1.5):
            return


def start(model, running: threading.Event) -> threading.Event:
    stop = threading.Event()
    threading.Thread(target=_loop, args=(model, stop, running), daemon=True).start()
    return stop
