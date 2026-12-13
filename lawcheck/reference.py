"""Manual transcription of agency guidance. No import from Semantica or its models."""
from itertools import product


def cases(key):
    if key == '3':
        # Registration and all unrelated requirements held satisfied.
        for age, citizen in product(range(16, 21), (False, True)):
            yield dict(age=age, citizen=citizen, on_polling_day=True), citizen and age in (18,19,20)
        return
    for months in range(3 if key == '230(1.1)' else 12, 145):
        years = months // 12
        if key in ('184', '184.01'):
            weeks = 2 if years < 5 else (3 if years < 10 else 4)
            yield dict(months=months), weeks if key == '184' else {2:4, 3:6, 4:8}[weeks]
        elif key == '230(1.1)':
            yield dict(months=months), min(8, max(2, years))
        elif key == '235(1)':
            for cause in (False, True):
                yield dict(months=months, just_cause=cause), 0 if cause else max(5, 2*years)
        else:
            raise ValueError(key)
