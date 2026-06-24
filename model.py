"""
핵심 상태/캐스케이드 로직 (GUI·검출과 무관한 순수 로직).

- 지표 6개 × 타임프레임 5개 = 30개 셀의 상태를 보관
- TF 집계 조건: 한 타임프레임의 6개 지표가 모두 같은 방향(AND)
- 캐스케이드: 방향별 내림차순 체인 구성 (README 섹션 4 규칙)
  ※ 빌드 순서는 내림차순(상위 TF 우선)이고, 화면 표시 순서만 1→30로 통일한다.

검출 엔진(또는 mock)이 다른 스레드에서 set_cell()로 상태를 써넣고,
UI는 evaluate()로 스냅샷을 읽는다.
"""

from __future__ import annotations

import threading
import time
from dataclasses import dataclass
from enum import Enum

# ── 감시 대상 정의 ──────────────────────────────────────────────
TIMEFRAMES = [1, 3, 5, 10, 30]  # 표시 순서(오름차순) — 스트립·그리드 공통

GROUP_145 = ["잠재", "양자", "메타"]  # 3-상태 (LONG/SHORT/NEUTRAL)
GROUP_157 = ["N-2", "N-1", "N"]  # 2-상태 (LONG/SHORT) — 횡보 없음
INDICATORS = GROUP_145 + GROUP_157  # 그리드 행 순서 (위→아래)


class S(str, Enum):
    LONG = "LONG"  # 매수 (빨강)
    SHORT = "SHORT"  # 매도 (파랑)
    NEUTRAL = "NEUTRAL"  # 횡보 (정상 상태, 그룹 145만)
    UNCERTAIN = "UNCERTAIN"  # 검출 실패 (어느 지표든 가능)


@dataclass
class Cell:
    state: S = S.UNCERTAIN
    since: float = 0.0  # 현재 상태로 전환된 시각 (epoch seconds)


class Model:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self.cells: dict[tuple[int, str], Cell] = {
            (tf, ind): Cell() for tf in TIMEFRAMES for ind in INDICATORS
        }

    # ── 쓰기 (검출/mock 스레드) ─────────────────────────────────
    def set_cell(self, tf: int, ind: str, state: S, now: float | None = None) -> None:
        now = time.time() if now is None else now
        with self._lock:
            c = self.cells[(tf, ind)]
            if c.state != state:  # 상태가 바뀔 때만 시각 갱신
                c.state = state
                c.since = now

    def _snapshot(self) -> dict[tuple[int, str], Cell]:
        with self._lock:
            return {k: Cell(v.state, v.since) for k, v in self.cells.items()}

    # ── 집계 / 캐스케이드 ───────────────────────────────────────
    @staticmethod
    def _tf_condition(cells, tf: int, direction: S) -> float | None:
        """TF의 6개 지표가 모두 direction이면 만족 시각(가장 마지막 합류)을 반환, 아니면 None."""
        latest = 0.0
        for ind in INDICATORS:
            c = cells[(tf, ind)]
            if c.state != direction:  # 반대/횡보/검출실패 → 미성립
                return None
            latest = max(latest, c.since)
        return latest

    def _chain(self, cells, direction: S) -> list[tuple[int, float]]:
        """방향별 내림차순 체인. (tf, 만족시각) 리스트를 내림차순 TF 순으로 반환."""
        cands = []
        for tf in TIMEFRAMES:
            sat = self._tf_condition(cells, tf, direction)
            if sat is not None:
                cands.append((tf, sat))
        cands.sort(key=lambda x: x[1])  # 만족 시각 오름차순(먼저 만족된 것부터)
        chain: list[tuple[int, float]] = []
        for tf, sat in cands:
            if not chain or tf < chain[-1][0]:  # 직전보다 낮은 TF만 추가(건너뛰기 허용)
                chain.append((tf, sat))
        return chain

    def evaluate(self):
        """UI/알림이 호출. (cells, chains, triggers) 반환."""
        cells = self._snapshot()
        chains = {
            S.LONG: self._chain(cells, S.LONG),
            S.SHORT: self._chain(cells, S.SHORT),
        }
        # 진입: 체인이 1분으로 끝나고 상위 TF가 1개 이상 (길이 >= 2)
        triggers = {
            d: (bool(ch) and ch[-1][0] == 1 and len(ch) >= 2)
            for d, ch in chains.items()
        }
        return cells, chains, triggers
