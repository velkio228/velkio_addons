from datetime import timedelta


def closure_extra_days(start, end, periods):
    """Days to add to ``end`` so that a lead time running from ``start`` to
    ``end`` skips every closure period the vendor does not work in.

    ``periods`` is an iterable of ``(date_from, date_to)`` pairs (inclusive).
    A closure that starts before ``start`` only counts from ``start``. When the
    end moves, closures that now fall inside the longer window count as well.
    """
    if not start or not end or end < start:
        return 0
    extra = 0
    for date_from, date_to in sorted(periods):
        if date_to < start:
            continue
        if date_from > end + timedelta(days=extra):
            break
        extra += (date_to - max(date_from, start)).days + 1
    return extra


def next_open_date(day, periods):
    """First day on or after ``day`` that is outside every closure period."""
    for date_from, date_to in sorted(periods):
        if date_from <= day <= date_to:
            day = date_to + timedelta(days=1)
    return day
