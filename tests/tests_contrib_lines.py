"""Progress on append-only streams."""
import sys
from io import BytesIO

from tqdm.contrib.lines import tqdm, trange


def test_interleaved_stderr(caperr):
    for i in trange(2, bar_format='{n}/{total}', mininterval=0):
        print(f'item {i}', file=sys.stderr)
    assert caperr() == '0/2\nitem 0\n1/2\nitem 1\n2/2\n'


def test_throttled_progress(tmp_file):
    with tqdm(total=3, file=tmp_file, bar_format='{n}', mininterval=60) as bar:
        bar.update()
        bar.update()
        assert tmp_file.getvalue() == '0\n'
        bar.refresh()
        bar.update()
    assert tmp_file.getvalue() == '0\n2\n3\n'


def test_nested_progress(tmp_file):
    kwargs = {'file': tmp_file, 'bar_format': '{desc}: {n}', 'mininterval': 0}
    with tqdm(desc='outer', **kwargs) as outer:
        with tqdm(desc='inner', **kwargs) as inner:
            inner.update()
            inner.clear()
            tqdm.write('one\ntwo', file=tmp_file)
        outer.update()
    assert tmp_file.getvalue() == 'outer: 0\ninner: 0\ninner: 1\none\ntwo\nouter: 1\n'


def test_no_final_line(caperr):
    for kwargs in ({'delay': 60}, {'disable': True}):
        list(trange(2, **kwargs))
        assert not caperr()
    stream = BytesIO()
    list(trange(3, file=stream, write_bytes=True, bar_format='{n}', miniters=2,
                mininterval=0, leave=False))
    assert stream.getvalue() == b'0\n2\n'


def test_delayed_write(tmp_file):
    with tqdm(file=tmp_file, delay=60) as bar:
        bar.write('waiting', file=tmp_file)
    assert tmp_file.getvalue() == 'waiting\n'


def test_refresh_and_reset(caperr):
    with tqdm(total=2, postfix=['old'], bar_format='{postfix[0]} {n}/{total}') as bar:
        bar.postfix[0] = 'new'
        bar.refresh()
        bar.reset(total=3)
        bar.display('note')
    assert caperr() == 'old 0/2\nnew 0/2\nnew 0/3\nnote\n'


def test_close_after_last_update(caperr):
    with tqdm(total=1, mininterval=0, bar_format='{n} {elapsed}') as bar:
        start = bar.start_t
        bar._time = lambda: start + 1
        bar.update()
        bar._time = lambda: start + 2
    assert caperr() == '0 00:00\n1 00:01\n'
