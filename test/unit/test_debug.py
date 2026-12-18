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
"""Debug Off must close the shell without sending a keystroke."""

from unittest.mock import Mock

import pytest

from QWeb.keywords import debug

_CONFIG_KEYS = ("SearchMode", "DefaultTimeout", "Debug_Run")


@pytest.fixture(autouse=True)
def restore_debug_state():
    """debug_on/debug_off write process-wide config. Put it back after each test."""
    saved_config = {name: debug.CONFIG.get_value(name) for name in _CONFIG_KEYS}
    saved_shell = debug._shell  # pylint: disable=protected-access
    saved_mode = debug.cur_mode
    saved_timeout = debug.cur_timeout
    try:
        yield
    finally:
        debug._shell = saved_shell  # pylint: disable=protected-access
        debug.cur_mode = saved_mode
        debug.cur_timeout = saved_timeout
        for name, value in saved_config.items():
            debug.CONFIG.set_value(name, value)


def test_debug_off_queues_shell_exit():
    cmd = Mock()
    shell = Mock(debug_cmd=cmd)
    debug._shell = shell  # pylint: disable=protected-access
    debug.debug_off()
    cmd.append_exit.assert_called_once_with()


def test_debug_on_restores_settings_when_shell_returns(monkeypatch):
    class _SilentShell:
        debug_cmd = None

        def debug(self):
            return None

    monkeypatch.setattr(debug, "RobotDebug", _SilentShell)
    saved = {name: debug.CONFIG.get_value(name) for name in _CONFIG_KEYS}
    debug.debug_on("debug")
    assert debug.CONFIG.get_value("SearchMode") == saved["SearchMode"]
    assert debug.CONFIG.get_value("DefaultTimeout") == saved["DefaultTimeout"]
    assert debug.CONFIG.get_value("Debug_Run") is False


def test_debug_off_without_shell_does_not_raise():
    debug._shell = None  # pylint: disable=protected-access
    debug.debug_off()
