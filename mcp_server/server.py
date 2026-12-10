from decimal import ROUND_HALF_UP, Decimal
import json
import os
from typing import Any

from mcp.server.mcpserver import MCPServer
import uvicorn

mcp = MCPServer("bang-jeoul-mcp")


def _round1(x: float) -> float:
    """소수점 첫째 자리 반올림(0.05 -> 0.1, 22.05 -> 22.1). 부동소수점 오차를 먼저 걷어 낸다."""
    d = Decimal(repr(round(float(x), 9))).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)
    return float(d) + 0.0  # -0.0 방지


def _parse_json_if_str(value: Any) -> Any:
    if isinstance(value, str):
        stripped = value.strip()
        if not stripped:
            return value
        try:
            return json.loads(stripped)
        except json.JSONDecodeError:
            return value
    return value


def _normalize_str_list(raw_list: list[str] | str, field_name: str) -> list[str]:
    parsed = _parse_json_if_str(raw_list)
    if not isinstance(parsed, list):
        raise ValueError(f"{field_name}는 문자열 리스트여야 합니다.")
    return [str(item).strip() for item in parsed]


def _match_score_key(cand: str, parsed_scores: dict[str, Any]) -> Any:
    if cand in parsed_scores:
        return parsed_scores[cand]

    cand_lower = cand.lower().strip()
    for k, v in parsed_scores.items():
        if str(k).lower().strip() == cand_lower:
            return v

    # 예: 후보명이 "방 A 학교 앞 원룸"이고 키가 "방 A"인 경우
    for k, v in parsed_scores.items():
        k_str = str(k).strip()
        if k_str and (cand.startswith(k_str) or k_str.startswith(cand)):
            return v

    raise ValueError(f"후보 '{cand}'의 점수가 누락되었습니다.")


def _normalize_scores(
    raw_scores: dict[str, list[float]] | str,
    candidates: list[str],
) -> dict[str, list[float]]:
    parsed = _parse_json_if_str(raw_scores)
    if not isinstance(parsed, dict):
        raise ValueError("scores는 후보 이름을 키로 하는 객체(dict)여야 합니다.")

    normalized: dict[str, list[float]] = {}
    for cand in candidates:
        vals = _parse_json_if_str(_match_score_key(cand, parsed))
        if not isinstance(vals, list):
            raise ValueError(f"후보 '{cand}'의 점수는 숫자 리스트여야 합니다.")
        normalized[cand] = [float(v) for v in vals]

    return normalized


def _normalize_weights(raw_weights: list[float] | str) -> list[float]:
    parsed = _parse_json_if_str(raw_weights)
    if not isinstance(parsed, list):
        raise ValueError("weights는 숫자 리스트여야 합니다.")
    return [float(w) for w in parsed]


def _compute_weighted_scores(
    candidates: list[str],
    scores: dict[str, list[float]],
    weights: list[float],
) -> dict[str, float]:
    """가중합 총점(0~10 스케일) 계산"""
    totals: dict[str, float] = {}
    for cand in candidates:
        cand_scores = scores[cand]
        total = sum(s * (w / 100.0) for s, w in zip(cand_scores, weights))
        totals[cand] = total
    return totals


def _find_flip_point(
    k: int,
    winner: str,
    candidates: list[str],
    scores: dict[str, list[float]],
    weights: list[float],
    base_totals: dict[str, float],
) -> dict[str, Any]:
    """
    k번째 기준의 가중치를 delta(%p)만큼 바꾸고 나머지 기준은 기존 비율대로 줄이거나 늘려 합 100을 유지할 때,
    1위(winner)가 다른 후보에게 역전되는 가장 작은 |delta|를 구한다.
    """
    w_k = weights[k]
    tot_win = base_totals[winner]

    for other in candidates:
        if other != winner and abs(base_totals[other] - tot_win) < 1e-9:
            return {
                "flips": True,
                "delta_w": 0.0,
                "new_weight": _round1(w_k),
                "new_winner": other,
                "description": f"{w_k:.1f} → {w_k:.1f}(0.0%p, 이미 {other}와 동점)",
            }

    no_flip = {
        "flips": False,
        "delta_w": None,
        "new_weight": None,
        "new_winner": None,
        "description": "뒤집히지 않음 (0~100% 범위 내 1위 유지)",
    }
    if w_k >= 100.0 - 1e-9:
        return no_flip

    def rest_sum(cand: str) -> float:
        return sum(weights[j] * scores[cand][j] for j in range(len(weights)) if j != k)

    best = None  # (|delta|, delta, challenger)
    for other in candidates:
        if other == winner:
            continue
        diff0 = tot_win - base_totals[other]
        slope = (
            (scores[winner][k] - scores[other][k]) / 100.0
            - (rest_sum(winner) - rest_sum(other)) / (100.0 * (100.0 - w_k))
        )
        if abs(slope) < 1e-12:
            continue
        delta = -diff0 / slope
        if not (-w_k + 1e-6 < delta < 100.0 - w_k - 1e-6):
            continue
        if best is None or abs(delta) < best[0]:
            best = (abs(delta), delta, other)

    if best is None:
        return no_flip

    _, delta, challenger = best
    delta_w = _round1(delta)
    new_w = _round1(w_k + delta)
    sign = "+" if delta_w > 0 else ("-" if delta_w < 0 else "")
    return {
        "flips": True,
        "delta_w": delta_w,
        "new_weight": new_w,
        "new_winner": challenger,
        "description": f"{w_k:.1f} → {new_w:.1f}({sign}{abs(delta_w):.1f}%p) 시 1위가 '{challenger}'로 변경",
    }


@mcp.tool()
def ping(msg: str = "ok") -> str:
    return f"pong:{msg}"
@mcp.tool()
def analyze_decision(
    candidates: str,
    criteria: str,
    scores: str,
    weights: str,
) -> dict[str, Any]:
    parsed_candidates = _parse_json_if_str(candidates)
    parsed_criteria = _parse_json_if_str(criteria)
    parsed_scores = _parse_json_if_str(scores)
    parsed_weights = _parse_json_if_str(weights)
    """
    자취방 후보들의 가중합 총점·순위를 계산하고, 기준별 가중치 변화에 따른 1위 역전 민감도 및 안정성 라벨을 반환합니다.

    Args:
        candidates: 후보 방 이름 리스트 (예: ["방 A 학교 앞 원룸", "방 B 역세권 오피스텔", "방 C 외곽 빌라"])
        criteria: 평가 기준 리스트 (예: ["월세·보증금", "통학 편의", "보안", "채광·방음", "옵션·관리"])
        scores: 후보별 기준 점수 딕셔너리 (각 점수는 0~10 사이, 높을수록 좋음)
        weights: 기준별 중요도(가중치) 리스트 (합이 100이 아니면 자동으로 100으로 환산)
    """
    norm_candidates = _normalize_str_list(parsed_candidates, "candidates")
    norm_criteria = _normalize_str_list(parsed_criteria, "criteria")
    norm_weights_input = _normalize_weights(parsed_weights)
    norm_scores = _normalize_scores(parsed_scores, norm_candidates)

    if not (2 <= len(norm_candidates) <= 5):
        raise ValueError("후보는 2~5개여야 합니다.")
    if not (2 <= len(norm_criteria) <= 7):
        raise ValueError("기준은 2~7개여야 합니다.")
    if len(norm_criteria) != len(norm_weights_input):
        raise ValueError("기준(criteria) 개수와 가중치(weights) 개수가 일치해야 합니다.")
    for cand in norm_candidates:
        if cand not in norm_scores or len(norm_scores[cand]) != len(norm_criteria):
            raise ValueError(f"후보 '{cand}'의 점수 개수가 기준 개수와 일치하지 않습니다.")
        for s in norm_scores[cand]:
            if not (0 <= s <= 10):
                raise ValueError(f"점수는 0~10 사이여야 합니다. (입력값: {s})")
    if any(w < 0 for w in norm_weights_input):
        raise ValueError("가중치는 0 이상이어야 합니다.")

    weight_sum = sum(norm_weights_input)
    if weight_sum <= 0:
        raise ValueError("가중치의 총합은 0보다 커야 합니다.")

    is_normalized = abs(weight_sum - 100.0) > 1e-6
    if is_normalized:
        norm_weights = [(w / weight_sum) * 100.0 for w in norm_weights_input]
        normalization_notice = (
            f"입력하신 가중치의 합이 {weight_sum:g}이므로, 총합 100 기준으로 환산하여 계산했습니다 "
            f"({', '.join(f'{c}: {nw:.1f}%' for c, nw in zip(norm_criteria, norm_weights))})."
        )
    else:
        norm_weights = [float(w) for w in norm_weights_input]
        normalization_notice = None

    raw_totals = _compute_weighted_scores(norm_candidates, norm_scores, norm_weights)
    sorted_candidates = sorted(
        norm_candidates,
        key=lambda c: (-round(raw_totals[c], 6), norm_candidates.index(c)),
    )

    ranking = []
    for idx, cand in enumerate(sorted_candidates, start=1):
        ranking.append({
            "rank": idx,
            "candidate": cand,
            "total_score": round(raw_totals[cand], 2),
        })

    winner = sorted_candidates[0]

    sensitivity_by_criterion = []
    min_abs_delta = None
    most_sensitive_criterion = None

    for k, crit_name in enumerate(norm_criteria):
        flip_info = _find_flip_point(
            k=k,
            winner=winner,
            candidates=norm_candidates,
            scores=norm_scores,
            weights=norm_weights,
            base_totals=raw_totals,
        )
        entry = {
            "criterion": crit_name,
            "current_weight": round(norm_weights[k], 1),
            **flip_info,
        }
        sensitivity_by_criterion.append(entry)

        if flip_info["flips"]:
            abs_d = abs(flip_info["delta_w"])
            if min_abs_delta is None or abs_d < min_abs_delta:
                min_abs_delta = abs_d
                most_sensitive_criterion = entry

    if min_abs_delta is None or min_abs_delta >= 10.0:
        stability_label = "안정적"
    elif min_abs_delta >= 5.0:
        stability_label = "보통"
    else:
        stability_label = "아슬아슬"

    return {
        "normalized": is_normalized,
        "normalization_notice": normalization_notice,
        "applied_weights": {c: round(nw, 1) for c, nw in zip(norm_criteria, norm_weights)},
        "ranking": ranking,
        "winner": winner,
        "stability_label": stability_label,
        "min_flip_delta_p": min_abs_delta,
        "most_sensitive_criterion": most_sensitive_criterion,
        "sensitivity_details": sensitivity_by_criterion,
    }


if __name__ == "__main__":
    transport = os.getenv("MCP_TRANSPORT", "streamable-http")
    if transport == "stdio":
        mcp.run()
    else:
        host = os.getenv("MCP_HOST", "0.0.0.0")
        port = int(os.getenv("MCP_PORT", "8000"))
        app = mcp.streamable_http_app()
        uvicorn.run(app, host=host, port=port)