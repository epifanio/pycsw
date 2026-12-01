# =================================================================
#
# Copyright (c) 2026 epifanio
#
# Permission is hereby granted, free of charge, to any person
# obtaining a copy of this software and associated documentation
# files (the "Software"), to deal in the Software without
# restriction, including without limitation the rights to use,
# copy, modify, merge, publish, distribute, sublicense, and/or sell
# copies of the Software, and to permit persons to whom the
# Software is furnished to do so, subject to the following
# conditions:
#
# The above copyright notice and this permission notice shall be
# included in all copies or substantial portions of the Software.
#
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND,
# EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES
# OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND
# NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT
# HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY,
# WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING
# FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR
# OTHER DEALINGS IN THE SOFTWARE.
#
# =================================================================
"""PYCSW_MATCH_CAP: a capped count, and a sort only under the cap."""

import io
from xml.etree import ElementTree as etree

import pytest

from pycsw.core import repository
from pycsw.server import Csw

pytestmark = pytest.mark.functional

NS = {
    'csw': 'http://www.opengis.net/cat/csw/2.0.2',
    'dc': 'http://purl.org/dc/elements/1.1/',
}

GETRECORDS = '''<?xml version="1.0" encoding="UTF-8"?>
<csw:GetRecords xmlns:csw="http://www.opengis.net/cat/csw/2.0.2"
    xmlns:ogc="http://www.opengis.net/ogc" service="CSW" version="2.0.2"
    resultType="results" maxRecords="20" outputSchema="http://www.opengis.net/cat/csw/2.0.2">
  <csw:Query typeNames="csw:Record">
    <csw:ElementSetName>summary</csw:ElementSetName>
    <ogc:SortBy><ogc:SortProperty><ogc:PropertyName>dc:title</ogc:PropertyName>
      <ogc:SortOrder>DESC</ogc:SortOrder></ogc:SortProperty></ogc:SortBy>
  </csw:Query>
</csw:GetRecords>'''


def _getrecords(config):
    environ = {
        'REQUEST_METHOD': 'POST', 'PATH_INFO': '/csw', 'QUERY_STRING': '',
        'CONTENT_TYPE': 'application/xml',
        'CONTENT_LENGTH': str(len(GETRECORDS)),
        'wsgi.input': io.BytesIO(GETRECORDS.encode()),
        'SERVER_NAME': 'localhost', 'SERVER_PORT': '80',
        'HTTP_HOST': 'localhost', 'wsgi.url_scheme': 'http',
        'SCRIPT_NAME': '', 'REMOTE_ADDR': '127.0.0.1',
        'local.app_root': '.',
    }
    status, content = Csw(config, environ).dispatch_wsgi()
    doc = etree.fromstring(content)
    results = doc.find('csw:SearchResults', NS)
    titles = [(r.findtext('dc:title', default='', namespaces=NS))
              for r in results.findall('csw:SummaryRecord', NS)]
    return int(results.get('numberOfRecordsMatched')), titles


@pytest.mark.parametrize('raw, cap', [
    (None, 0), ('', 0), ('0', 0), ('5', 5), (' 12 ', 12), ('-3', 0), ('many', 0),
])
def test_match_cap_from_env(monkeypatch, raw, cap):
    if raw is None:
        monkeypatch.delenv('PYCSW_MATCH_CAP', raising=False)
    else:
        monkeypatch.setenv('PYCSW_MATCH_CAP', raw)
    assert repository.match_cap_from_env() == cap


def test_no_cap_counts_and_sorts_every_match(config, monkeypatch):
    monkeypatch.delenv('PYCSW_MATCH_CAP', raising=False)
    matched, titles = _getrecords(config)
    assert matched == 12
    assert titles == sorted(titles, reverse=True)


def test_under_the_cap_the_count_is_exact_and_the_page_sorted(config, monkeypatch):
    monkeypatch.delenv('PYCSW_MATCH_CAP', raising=False)
    _, expected = _getrecords(config)
    monkeypatch.setenv('PYCSW_MATCH_CAP', '12')
    matched, titles = _getrecords(config)
    assert matched == 12
    assert titles == expected


def test_past_the_cap_the_count_stops_at_cap_plus_one(config, monkeypatch):
    monkeypatch.setenv('PYCSW_MATCH_CAP', '5')
    matched, titles = _getrecords(config)
    assert matched == 6
    assert len(titles) == 10  # the page is the server's maxrecords, as without a cap
