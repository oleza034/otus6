import logging
import math
import pytest

logger = logging.getLogger(__name__)


def fail(msg: str):
    logger.error(msg)
    pytest.fail(msg)


def xfail(msg: str, bug=None):
    if bug:
        msg = f'{bug}: {msg}'
    logger.warning(msg)
    pytest.xfail(msg)


def get_dict_keys(result: list[dict] | dict, *keys):
    """returns a list of results with specified keys"""
    if isinstance(result, dict):
        return {
            k: v for k, v in result.items() if k in keys
        }
    if not isinstance(result, list):
        return None
    result = [
        get_dict_keys(r, *keys)
        for r in result if isinstance(r, dict)
    ]
    return [r for r in result if r]


def chk_sort(result: list[dict], sort: str, fields=None):
    """
    Checks that result is sorted by according to sort criteria. Replace fields names by fields option.
    :param result: list of dict that should be checked
    :param sort: sort criteria like, 'country,state,city,type:desc,name:asc'
    :param fields: list of fields that are different in sort and result,
    in format: {<field in sort criteria>: <field in result>}
    """
    fields = fields if isinstance(fields, dict) else {}
    # creating dict: {<key in result>: <sorting_criteria>}
    keys = {
        k.split(':')[0]:
            k.split(':')[1] if ':' in k else 'asc'
        for k in sort.split(',')
    }
    keys = {fields.get(k, k): v == 'asc' for k, v in keys.items()}

    # remove from result all fields that are not in keys
    result = get_dict_keys(result, *list(keys))
    logger.debug(f'chk_sort(): {sort=}, {keys=}')
    logger.debug(f'new {result=}')

    prev_result = result[0]
    err = False
    i, k, s = 0, None, True
    v0, v1 = None, None

    # compare each next result with previous
    for i in range(1, len(result)):
        # check that all fields in result are sorted correctly
        # assuming NULLS LAST
        for k, s in keys.items():
            v0 = prev_result.get(k)
            v1 = result[i].get(k)
            err = v0 != v1 and v1 is not None
            if err:
                if all(isinstance(v, str) for v in [v0, v1]) or \
                        all(isinstance(v, (int, float)) for v in [v0, v1]):
                    err = (v0 < v1) != s
            if err:
                break
        if err:
            break

    gt_lt = 'greater than' if s else 'less than'
    if err:
        return f'Error in {i} result in field {k}: {v0!r} is not {gt_lt} {v1!r}'
    return ''


def distance(a: str | tuple, b: str | tuple) -> float | None:
    """returns distance between two coordinates in format '<latitude>,<longitude>'"""
    # BACKGROUND: because the distance between longitudes depends on latitudes,
    # we cannot use normal formula: d = sqrt(dx ^ 2 + dy ^ 2)
    def radians(deg: float) -> float:
        """convert degrees to radians"""
        return math.radians(deg)

    # φ (phi) = latitude; λ (lam) = longitude
    # 1. calculate coordinates in degrees
    try:
        phi1, lam1 = [float(x) for x in a.split(',')] if isinstance(a, str) else a
        phi2, lam2 = [float(x) for x in b.split(',')] if isinstance(b, str) else b
    except ValueError:
        return None

    # calculating using Haversine formula (perfectly works with short distances)
    # PS: I've tried haversine library (2.9.0) but it doesn't calculate accurate so it's better to use correct method
    # 2. convert degrees to radians
    phi1, lam1, phi2, lam2 = map(radians, (phi1, lam1, phi2, lam2))
    dphi = abs(phi1 - phi2)
    dlam = abs(lam1 - lam2)

    # 3. intermediate value of a
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlam / 2) ** 2

    # 4. central angle c
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))

    # 5. distance d
    # r = Earth radius (km)
    r = 6371
    d = r * c
    return d
