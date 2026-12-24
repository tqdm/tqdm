"""Exercise the combined print and logging redirection example."""
import logging

from examples.redirect_print import some_fun, std_out_err_redirect_tqdm
from tqdm import tqdm


def test_redirect_whole_lines(monkeypatch, caplog, capsys):
    caplog.set_level(logging.INFO)
    monkeypatch.setattr(logging.root, 'handlers', [])
    logging.basicConfig(format='%(message)s')
    with std_out_err_redirect_tqdm() as console, tqdm(
        total=1, file=console, bar_format='BAR {n}/{total}',
    ) as bar:
        some_fun()
        bar.update()
    print('restored')

    out, err = capsys.readouterr()
    assert out == 'restored\n'
    for message in ('A message on stdout', 'A message on stderr', 'A message from logging'):
        assert f'\r{message}\n\rBAR 0/1' in err
    assert 'BAR 1/1' in err
