"""A count or token total as the panel prints it: plain below a thousand,
then `1.0k`, then `2.0M`, then `1.0B`.

A panel is read at a glance and `1,605,758` is not read at a glance; the
figure trades three significant digits for four characters of width.
"""

_THOUSAND = 1000
_SCALED = "{:.1f}{}"
_SCALES = ((_THOUSAND, "k"), (_THOUSAND ** 2, "M"), (_THOUSAND ** 3, "B"))


def short(value):
    """`value` at most six characters wide: 942, 1.0k, 383.4k, 2.0M, 1.0B.

    A scale is taken only where the rounded figure stays under a thousand of
    it, so 999,999 carries into 1.0M rather than printing as 1000.0k.
    """
    if value < _THOUSAND:
        return str(value)
    for divisor, suffix in _SCALES:
        if round(value / divisor, 1) < _THOUSAND:
            return _SCALED.format(value / divisor, suffix)
    return _SCALED.format(value / _SCALES[-1][0], _SCALES[-1][1])
