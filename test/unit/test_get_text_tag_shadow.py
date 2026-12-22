# -*- coding: utf-8 -*-
# --------------------------
# Copyright © 2014 -            Qentinel Group.
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
# ---------------------------
"""GetText <attribute value> tag=<tag> while ShadowDOM is on.

Two defects, both met by QForce's ``GetText appName tag=h1`` on Salesforce
Lightning (``<h1 class="appName slds-truncate">``):
1. with ShadowDOM on, attribute values were matched exactly, while the light DOM
   branch of the same keyword follows PartialMatch;
2. an empty result was indexed, which raised a bare IndexError that the timeout
   decorator does not retry.
"""
from unittest import mock

import pytest

from QWeb.internal import text as internal_text
from QWeb.internal.config_defaults import CONFIG
from QWeb.internal.exceptions import QWebElementNotFoundError
from QWeb.keywords import text as text_kw


@pytest.fixture
def shadow_on():
    prev = CONFIG["ShadowDOM"]
    CONFIG.set_value("ShadowDOM", True)
    with mock.patch("QWeb.internal.frame.wait_page_loaded"), \
         mock.patch("QWeb.internal.browser.get_current_browser", return_value=mock.MagicMock()), \
         mock.patch("QWeb.internal.util.is_safari", return_value=False), \
         mock.patch.object(text_kw.element, "draw_borders"):
        yield
    CONFIG.set_value("ShadowDOM", prev)


def test_empty_shadow_result_is_not_found_not_index_error(shadow_on):
    with mock.patch.object(internal_text, "get_items_including_shadow_dom", return_value=[]):
        with pytest.raises(QWebElementNotFoundError):
            text_kw.get_text("appName", tag="h1", timeout=0.3)


def test_shadow_branch_passes_the_configured_partial_match(shadow_on):
    el = mock.MagicMock(text="Marketing CRM Classic")
    with mock.patch.object(internal_text, "get_items_including_shadow_dom", return_value=[el]) as found:
        assert text_kw.get_text("appName", tag="h1", timeout=1) == "Marketing CRM Classic"
    assert found.call_args.kwargs["partial_match"] == CONFIG["PartialMatch"]


def test_explicit_partial_match_is_respected(shadow_on):
    el = mock.MagicMock(text="x")
    with mock.patch.object(internal_text, "get_items_including_shadow_dom", return_value=[el]) as found:
        text_kw.get_text("appName", tag="h1", timeout=1, partial_match=False)
    assert found.call_args.kwargs["partial_match"] is False


def test_shadow_item_search_stays_exact_by_default():
    # The frame-walking decorator needs a browser; test the function it wraps.
    search = getattr(internal_text.get_items_including_shadow_dom, "__wrapped__",
                     internal_text.get_items_including_shadow_dom)
    with mock.patch.object(internal_text.javascript, "get_item_elements_from_shadow_dom", return_value=["e"]), \
         mock.patch.object(internal_text.element, "get_visible_elements_from_elements", return_value=["e"]), \
         mock.patch.object(internal_text.javascript, "get_by_attributes",
                           return_value={"full": [], "partial": []}) as by_attr:
        search("col", "sb-option-cell")
    assert by_attr.call_args.args[2] is False
