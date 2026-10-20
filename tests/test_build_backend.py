# Tests for the SuperGenPass PEP 517 build backend
# Copyright (C) 2026  Paul Dunbar <merlin@ethernaut.net>
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this program.  If not, see <http://www.gnu.org/licenses/>.

import os
import sys
import unittest
from unittest import mock


# The build backend lives at the repository root, which is not guaranteed
# to be on sys.path when the tests are run (for example with `pytest`
# instead of `python -m pytest`).
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import build_backend  # noqa: E402
from setuptools import build_meta  # noqa: E402


class ReexportTest(unittest.TestCase):
    def test_unchanged_hooks_are_the_setuptools_ones(self):
        self.assertIs(build_backend.build_sdist, build_meta.build_sdist)
        self.assertIs(build_backend.get_requires_for_build_wheel,
                      build_meta.get_requires_for_build_wheel)
        self.assertIs(build_backend.get_requires_for_build_sdist,
                      build_meta.get_requires_for_build_sdist)
        self.assertIs(build_backend.prepare_metadata_for_build_wheel,
                      build_meta.prepare_metadata_for_build_wheel)


class BuildWheelTest(unittest.TestCase):
    def test_delegates_to_setuptools_and_returns_its_result(self):
        with mock.patch.object(build_meta, 'build_wheel',
                               return_value='supergenpass-0.1-py3-none-any.whl'
                               ) as delegate:
            name = build_backend.build_wheel('/tmp/wheels')
        self.assertEqual(name, 'supergenpass-0.1-py3-none-any.whl')
        delegate.assert_called_once_with('/tmp/wheels', None, None)

    def test_passes_config_settings_and_metadata_directory_through(self):
        with mock.patch.object(build_meta, 'build_wheel',
                               return_value='x.whl') as delegate:
            build_backend.build_wheel('/tmp/wheels',
                                      config_settings={'global-option': []},
                                      metadata_directory='/tmp/meta')
        delegate.assert_called_once_with('/tmp/wheels',
                                         {'global-option': []}, '/tmp/meta')

    def test_shortcut_is_created_on_windows(self):
        create = mock.Mock(return_value='C:\\Programs\\SuperGenPass.lnk')
        with mock.patch.object(sys, 'platform', 'win32'), \
                mock.patch.object(build_meta, 'build_wheel',
                                  return_value='x.whl'), \
                mock.patch('supergenpass.shortcut.create_start_menu_shortcut',
                           create):
            build_backend.build_wheel('/tmp/wheels')
        create.assert_called_once_with()

    def test_shortcut_is_not_created_off_windows(self):
        create = mock.Mock()
        with mock.patch.object(sys, 'platform', 'linux'), \
                mock.patch.object(build_meta, 'build_wheel',
                                  return_value='x.whl'), \
                mock.patch('supergenpass.shortcut.create_start_menu_shortcut',
                           create):
            build_backend.build_wheel('/tmp/wheels')
        create.assert_not_called()

    def test_shortcut_failure_does_not_fail_the_build(self):
        create = mock.Mock(side_effect=RuntimeError('powershell not found'))
        with mock.patch.object(sys, 'platform', 'win32'), \
                mock.patch.object(build_meta, 'build_wheel',
                                  return_value='x.whl'), \
                mock.patch('supergenpass.shortcut.create_start_menu_shortcut',
                           create):
            name = build_backend.build_wheel('/tmp/wheels')
        self.assertEqual(name, 'x.whl')


if __name__ == '__main__':
    unittest.main()
