"""
Thin wrappers around `itertools`.
"""
import itertools
import math
import operator

from ..auto import tqdm as tqdm_auto

__author__ = {"github.com/": ["casperdcl"]}
__all__ = [
    'chain', 'product', 'permutations', 'combinations', 'combinations_with_replacement', 'batched']


def chain(*iterables, total=None, tqdm_class=tqdm_auto, **kwargs):
    """Equivalent of `itertools.chain`."""
    if total is None:
        try:
            total = sum(map(len, iterables))
        except (TypeError, AttributeError):
            pass
    return tqdm_class(itertools.chain(*iterables), total=total, **kwargs)


def _product_bars(pools, tqdm_class, kwargs, total=None, prefix=()):
    depth = len(prefix)
    if depth == len(pools):
        yield prefix
        return
    pool = pools[depth]
    options = kwargs.copy()
    if depth:
        options.setdefault('leave', False)
        if options.get('position') is not None:
            options['position'] += depth
    for item in tqdm_class(pool, total=len(pool) if total is None else total, **options):
        yield from _product_bars(pools, tqdm_class, kwargs, prefix=prefix + (item,))


def product(*iterables, repeat=1, total=None, tqdm_class=tqdm_auto, per_axis=False, **kwargs):
    """
    Equivalent of `itertools.product`.

    With `per_axis=True`, show a bar per nested loop. Inner bars
    restart for each prefix and default to `leave=False`. An explicit
    `total` or starting `position` applies to the outermost bar.
    """
    if per_axis:
        repeat = operator.index(repeat)
        if repeat < 0:
            raise ValueError("repeat argument cannot be negative")
        # Snapshot each input once, including one-shot iterators used by repeat.
        pools = tuple(map(tuple, iterables)) * repeat if repeat else ()
        if all(pools):
            yield from _product_bars(pools, tqdm_class, kwargs, total)
        return

    if total is None:
        try:
            lens = list(map(len, iterables))
        except (TypeError, AttributeError):
            pass
        else:
            total = math.prod(lens) ** repeat
    yield from tqdm_class(itertools.product(*iterables, repeat=repeat), total=total, **kwargs)


def permutations(iterable, r=None, total=None, tqdm_class=tqdm_auto, **kwargs):
    """Equivalent of `itertools.permutations`."""
    if total is None:
        try:
            n = len(iterable)
        except (TypeError, AttributeError):
            pass
        else:
            r = n if r is None else r
            if r > n:
                total = 0
            else:
                total = math.perm(n, r)
    return tqdm_class(itertools.permutations(iterable, r), total=total, **kwargs)


def combinations(iterable, r, total=None, tqdm_class=tqdm_auto, **kwargs):
    """Equivalent of `itertools.combinations`."""
    if total is None:
        try:
            n = len(iterable)
        except (TypeError, AttributeError):
            pass
        else:
            if r > n:
                total = 0
            else:
                total = math.comb(n, r)
    return tqdm_class(itertools.combinations(iterable, r), total=total, **kwargs)


def combinations_with_replacement(iterable, r, total=None, tqdm_class=tqdm_auto, **kwargs):
    """Equivalent of `itertools.combinations_with_replacement`."""
    if total is None:
        try:
            n = len(iterable)
        except (TypeError, AttributeError):
            pass
        else:
            total = 1
            for i in range(n+r-1, n-1, -1):
                total *= i
            for i in range(1, r+1):
                total //= i
    return tqdm_class(itertools.combinations_with_replacement(iterable, r), total=total, **kwargs)


def batched(iterable, n, total=None, tqdm_class=tqdm_auto, **kwargs):
    """Equivalent of `itertools.batched`."""
    if total is None:
        try:
            total = len(iterable)
        except (TypeError, AttributeError):
            pass
    return tqdm_class(itertools.batched(iterable, n), unit_scale=n,
                      total=(total+n-1) // n if total is not None else None,
                      **kwargs)
