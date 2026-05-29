"""
성적 계산 모듈.

[일반 과목 계산 공식]
  정기시험 기여도  = 학생점수 x weight / 100
  수행평가 기여도  = 학생점수  (weight = 만점)
  최종 성적(%)    = sigma기여도 / effective_max x 100

[NCS 과목 계산 공식]
  정기시험 기여도  = 학생점수 x weight / 100
  능력단위 기여도  = sigma(하위 수행평가 점수) x 능력단위_weight / 100
  effective_max   = sigma weight (항상 100)
  최종 성적(%)    = sigma기여도 / 100 x 100 = sigma기여도

  A등급 기준: 최종 성적(%) >= 90%
"""
from __future__ import annotations
import math
from dataclasses import dataclass, field
from typing import Dict, List

from core.file_parser import ScoreMap, parse_score_file

RATIO_THRESHOLD   = 23.9   # A등급 허용 비율 상한 (%)
GRADE_A_THRESHOLD = 90.0   # A등급 기준 (최종 성적 %)


@dataclass
class NCSSubEval:
    """NCS 능력단위 내 개별 수행평가."""
    name: str           # 빈 문자열 허용 -> 표시 시 "수행평가N" 자동 부여
    max_score: float    # 능력단위 내 배점 (단위 내 합계 = 100)
    files: Dict[str, str] = field(default_factory=dict)


@dataclass
class EvalItem:
    name: str
    eval_type: str        # "exam" | "performance" | "competency"
    weight: float         # 비율 (전체 합계 = 100)
    upload_enabled: bool  # False = 계산에서 제외
    files: Dict[str, str] = field(default_factory=dict)
    sub_evals: List[NCSSubEval] = field(default_factory=list)  # competency 전용


@dataclass
class StudentRecord:
    class_num: int
    student_num: int
    final_score: float    # 최종 성적(%), 0~100 범위


@dataclass
class CalcResult:
    records: List[StudentRecord]
    total: int
    above_90: int          # 최종 성적 >= 90% 인원
    ratio: float           # above_90 / total x 100
    exceeded: bool         # ratio > 23.9%
    excess_list: List[StudentRecord]   # 조정 대상 (동점자 포함, 성적 오름차순)
    excess_min_count: int  # 동점 미포함 최소 조정 인원수
    effective_max: float   # 선택된 평가 weight 합계


def calculate(eval_items: List[EvalItem]) -> CalcResult:
    # effective_max: 활성화된 평가의 실제 기여 가능 최대점 합계
    # - exam / performance: weight 그대로
    # - competency: (활성 수행평가 만점 합계 / 100) × unit_weight
    effective_max = 0.0
    for i in eval_items:
        if not i.upload_enabled:
            continue
        if i.eval_type == "competency":
            sub_max_sum = sum(sub.max_score for sub in i.sub_evals)
            effective_max += (sub_max_sum / 100.0) * i.weight
        else:
            effective_max += i.weight

    if effective_max == 0:
        raise ValueError("유효한 평가 항목이 없습니다. 최소 하나 이상의 평가 파일을 업로드하세요.")

    raw_totals: Dict[tuple, float] = {}

    for item in eval_items:
        if not item.upload_enabled:
            continue

        if item.eval_type == "exam":
            for filepath in item.files.values():
                score_map: ScoreMap = parse_score_file(filepath)
                for class_num, students in score_map.items():
                    for student_num, raw_score in students.items():
                        key = (class_num, student_num)
                        raw_totals[key] = raw_totals.get(key, 0.0) + raw_score * item.weight / 100.0

        elif item.eval_type == "performance":
            for filepath in item.files.values():
                score_map: ScoreMap = parse_score_file(filepath)
                for class_num, students in score_map.items():
                    for student_num, raw_score in students.items():
                        key = (class_num, student_num)
                        raw_totals[key] = raw_totals.get(key, 0.0) + raw_score

        elif item.eval_type == "competency":
            unit_scores: Dict[tuple, float] = {}
            for sub in item.sub_evals:
                for filepath in sub.files.values():
                    score_map = parse_score_file(filepath)
                    for class_num, students in score_map.items():
                        for student_num, raw_score in students.items():
                            key = (class_num, student_num)
                            unit_scores[key] = unit_scores.get(key, 0.0) + raw_score
            for key, unit_score in unit_scores.items():
                raw_totals[key] = raw_totals.get(key, 0.0) + unit_score * item.weight / 100.0

    records = [
        StudentRecord(
            class_num=k[0],
            student_num=k[1],
            final_score=round(v / effective_max * 100.0, 2),
        )
        for k, v in raw_totals.items()
    ]
    records.sort(key=lambda r: (r.class_num, r.student_num))

    total = len(records)
    above_90_records = [r for r in records if r.final_score >= GRADE_A_THRESHOLD]
    above_90 = len(above_90_records)
    ratio = (above_90 / total * 100) if total > 0 else 0.0
    exceeded = ratio > RATIO_THRESHOLD

    excess_list: List[StudentRecord] = []
    excess_min_count: int = 0
    if exceeded:
        sorted_above = sorted(above_90_records, key=lambda r: r.final_score)
        max_allowed = math.floor(total * RATIO_THRESHOLD / 100)
        excess_min_count = above_90 - max_allowed
        base_list = sorted_above[:excess_min_count]
        if base_list:
            boundary_score = base_list[-1].final_score
            excess_list = [r for r in sorted_above if r.final_score <= boundary_score]
        else:
            excess_list = []

    return CalcResult(
        records=records,
        total=total,
        above_90=above_90,
        ratio=round(ratio, 2),
        exceeded=exceeded,
        excess_list=excess_list,
        excess_min_count=excess_min_count,
        effective_max=round(effective_max, 1),
    )
