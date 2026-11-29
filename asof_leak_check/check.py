from datetime import datetime
from decimal import Decimal
from typing import Dict, List, NamedTuple, Tuple
from .timeparse import parse_period_end, parse_timestamp, parse_value


class Finding(NamedTuple):
    file_index: int
    row: int
    kind: str
    reason: str


_ORDER = {'naive-time': 0, 'bad-vintage': 1, 'lookahead': 2, 'same-instant': 3, 'unmatched': 4}


def check_rows(vintages: List[List[str]], features: List[List[str]], allow_same_instant: bool) -> List[Finding]:
    findings = []  # type: List[Finding]
    earliest = {}  # type: Dict[Tuple[str, str, Decimal], Tuple[datetime, str]]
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
            key = (entity, field, number)
            if key not in earliest or instant < earliest[key][0]:
                earliest[key] = (instant, available)
    for row, (entity, decision, field, value) in enumerate(features, 1):
        instant = parse_timestamp(decision)
        if instant is None:
            findings.append(Finding(1, row, 'naive-time', 'decision_time is not RFC 3339 with an explicit offset or Z'))
            continue
        number = parse_value(value)
        match = earliest.get((entity, field, number)) if number is not None else None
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
