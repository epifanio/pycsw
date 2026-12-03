# =================================================================
#
# Authors: Ricardo Garcia Silva <ricardo.garcia.silva@gmail.com>
#
# Copyright (c) 2017 Ricardo Garcia Silva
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
"""Unit tests for pycsw.opensearch"""

import pytest

from pycsw import opensearch

pytestmark = pytest.mark.unit


@pytest.mark.parametrize("bbox, expected", [
    ([10, 30, -10, -30], True),
    ([10.0, 30.0, -10.0, -30.0], True),
    (["10", "30", "-10", "-30"], True),
    ([-180, 30, -10, -30], True),
    ([180, 30, -10, -30], True),
    ([0, -90, -10, -30], True),
    ([0, 90, -10, -30], True),
    ([10, 30, -180, -30], True),
    ([10, 30, 180, -30], True),
    ([10, 30, -10, -90], True),
    ([10, 30, -10, 90], True),
    ([-190, 30, -10, -30], False),
    ([190, 30, -10, -30], False),
    ([10, 100, -10, -30], False),
    ([10, -100, -10, -30], False),
    ([10, 30, -190, -30], False),
    ([10, 30, 190, -30], False),
    ([10, 30, -10, -190], False),
    ([10, 30, -10, 190], False),
])
def test_validate_4326(bbox, expected):
    result = opensearch.validate_4326(bbox)

    assert result == expected


def test_kvp2filterxml_fes20_keeps_values():
    # FES 2.0 is made by renaming the elements of the FES 1.1 filter;
    # srsName and the q literal must not be touched
    from pycsw.core.config import StaticContext
    from pycsw.core.pygeofilter_ext import PycswCSWFES20Parser
    from pycsw.core.etree import etree

    kvp = {'q': 'urn:ogc:PropertyName', 'bbox': '10,76,20,80'}
    xml = opensearch.kvp2filterxml(kvp, StaticContext(), None, fes_version='2.0')
    root = etree.fromstring(xml)

    assert root.tag == '{http://www.opengis.net/fes/2.0}Filter'
    envelope = root.find('.//{http://www.opengis.net/gml/3.2}Envelope')
    assert envelope.get('srsName') == 'urn:ogc:def:crs:OGC:1.3:CRS84'
    literals = [el.text for el in root.iter('{http://www.opengis.net/fes/2.0}Literal')]
    assert 'urn:ogc:PropertyName' in literals
    assert not [el for el in root.iter() if 'opengis.net/ogc' in str(el.tag)]

    # an OpenSearch bbox is longitude first
    node = PycswCSWFES20Parser().parse(xml)
    geometries = []
    stack = [node]
    while stack:
        n = stack.pop()
        if isinstance(getattr(n, 'geometry', None), dict):
            geometries.append(n.geometry)
        stack.extend(v for v in vars(n).values() if hasattr(v, '__dict__'))
    from shapely.geometry import shape
    assert [tuple(round(v, 6) for v in shape(g).bounds) for g in geometries] == [(10, 76, 20, 80)]
