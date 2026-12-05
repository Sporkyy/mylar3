import pytest

import mylar
from mylar import nzbfile

NZB = (
    b'<?xml version="1.0" encoding="UTF-8"?>\n'
    b'<!DOCTYPE nzb PUBLIC "-//newzBin//DTD NZB 1.1//EN"'
    b' "http://www.newzbin.com/DTD/nzb/nzb-1.1.dtd">\n'
    b'<nzb xmlns="http://www.newzbin.com/DTD/2003/nzb">\n'
    b'<file poster="a" date="1" subject="b"></file>\n</nzb>\n'
)


@pytest.fixture(autouse=True)
def quiet_logger(monkeypatch):
    # Mylar's logger needs a level, which only a running Mylar sets
    monkeypatch.setattr(mylar, 'LOG_LEVEL', 0)


def newznab_error(description):
    return (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<error code="300" description="%s"/>' % description
    ).encode('utf-8')


@pytest.mark.unit
def test_accepts_nzb():
    assert nzbfile.nzb_problem(200, NZB) is None


@pytest.mark.unit
def test_accepts_nzb_with_bom_and_whitespace():
    assert nzbfile.nzb_problem(200, b'\xef\xbb\xbf\n  ' + NZB) is None


@pytest.mark.unit
def test_rejects_newznab_error():
    content = newznab_error('No such item &amp; gone')
    assert nzbfile.nzb_problem(200, content) == 'No such item & gone'


@pytest.mark.unit
def test_rejects_newznab_error_with_http_error():
    content = newznab_error('Request limit reached')
    assert nzbfile.nzb_problem(429, content) == 'Request limit reached'


@pytest.mark.unit
def test_rejects_http_error():
    assert 'HTTP 404' in nzbfile.nzb_problem(404, NZB)


@pytest.mark.unit
def test_rejects_html_page():
    content = b'<!DOCTYPE html><html><body>Log in</body></html>'
    assert 'not an NZB' in nzbfile.nzb_problem(200, content)


@pytest.mark.unit
def test_rejects_empty_body():
    assert 'not an NZB' in nzbfile.nzb_problem(200, b'')


@pytest.mark.unit
def test_rejects_nzb_tag_past_first_4_kb():
    content = b'<html>' + b' ' * 5000 + b'<nzb>'
    assert 'not an NZB' in nzbfile.nzb_problem(200, content)


@pytest.mark.unit
def test_cuts_long_description():
    problem = nzbfile.nzb_problem(200, newznab_error('x' * 500))
    assert 0 < len(problem) <= 200


@pytest.mark.unit
def test_removes_file(tmp_path):
    nzb = tmp_path / 'Some.Comic.001.nzb'
    nzb.write_bytes(NZB)
    nzbfile.remove_cached_nzb(str(nzb))
    assert not nzb.exists()


@pytest.mark.unit
def test_ignores_missing_file(tmp_path):
    nzbfile.remove_cached_nzb(str(tmp_path / 'gone.nzb'))


@pytest.mark.unit
def test_keeps_going_on_other_errors(tmp_path):
    folder = tmp_path / 'not-a-file.nzb'
    folder.mkdir()
    nzbfile.remove_cached_nzb(str(folder))
    assert folder.exists()
