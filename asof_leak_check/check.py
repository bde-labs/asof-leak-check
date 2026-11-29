from decimal import Decimal
from typing import Dict, List, NamedTuple, Tuple
from .timeparse import Instant, parse_period_end, parse_timestamp, parse_value


class Finding(NamedTuple):
    file_index: int
    row: int
    kind: str
    reason: str


_ORDER = {'naive-time': 0, 'bad-vintage': 1, 'lookahead': 2, 'same-instant': 3, 'unmatched': 4, 'ambiguous-period': 5}


def check_rows(vintages: List[List[str]], features: List[List[str]], allow_same_instant: bool) -> List[Finding]:
    findings = []  # type: List[Finding]
    earliest = {}  # type: Dict[Tuple[str, str, Decimal, Instant], Tuple[Instant, str]]
    periods = {}  # type: Dict[Tuple[str, str, Decimal], set[Instant]]
    for row, (entity, field, period, value, available) in enumerate(vintages, 1):
        end = parse_period_end(period)
        instant = parse_timestamp(available)
        number = parse_value(value)
        if end is None:
            findings.append(Finding(0, row, 'naive-time', 'period_end is not a date or RFC 3339 timestamp with an explicit offset or Z'))
        if not available:
            findings.append(Finding(0, row, 'bad-vintage', 'available_at is empty'))
        elif instant is None:
            findings.append(Finding(0, row, 'naive-time', 'available_at is not RFC 3339 with an explicit offset or Z'))
        if number is None:
            findings.append(Finding(0, row, 'bad-vintage', 'value is not a finite decimal'))
        if end is not None and instant is not None and instant < end:
            findings.append(Finding(0, row, 'bad-vintage', 'available_at is earlier than period_end'))
        if end is not None and instant is not None and number is not None:
            base = (entity, field, number)
            key = (entity, field, number, end)
            periods.setdefault(base, set()).add(end)
            if key not in earliest or instant < earliest[key][0]:
                earliest[key] = (instant, available)
    for row, feature in enumerate(features, 1):
        entity, decision, field, value = feature[:4]
        instant = parse_timestamp(decision)
        if instant is None:
            findings.append(Finding(1, row, 'naive-time', 'decision_time is not RFC 3339 with an explicit offset or Z'))
            continue
        number = parse_value(value)
        base = (entity, field, number)
        if len(feature) == 5:
            period = parse_period_end(feature[4])
            if period is None:
                findings.append(Finding(1, row, 'naive-time', 'period_end is not a date or RFC 3339 timestamp with an explicit offset or Z'))
                continue
        else:
            candidates = periods.get(base, set()) if number is not None else set()
            if len(candidates) > 1:
                findings.append(Finding(1, row, 'ambiguous-period', 'matching value appears in multiple periods; specify period_end'))
                continue
            period = next(iter(candidates), None)
        match = earliest.get((entity, field, number, period)) if number is not None and period is not None else None
        if match is None:
            findings.append(Finding(1, row, 'unmatched', 'no usable vintage has this entity, field and value'))
        elif match[0] < instant:
            continue
        elif match[0] == instant:
            if not allow_same_instant:
                findings.append(Finding(1, row, 'same-instant', 'matching vintage became available at decision_time'))
        else:
            findings.append(Finding(1, row, 'lookahead', 'value first available at ' + match[1] + ', after decision_time'))
    return sorted(findings, key=lambda f: (f.file_index, f.row, _ORDER[f.kind], f.reason))
