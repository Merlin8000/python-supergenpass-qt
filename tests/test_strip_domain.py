# Tests for the SuperGenPass domain stripping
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

import unittest

from supergenpass import strip_domain


class StripDomainTest(unittest.TestCase):
    """strip_domain must reduce a URL or FQDN to its base domain, and
    return None for anything that is not a domain name or url."""

    def test_urls(self):
        cases = [
            ("https://example.com", "example.com"),
            ("https://example.com:8080/path", "example.com"),
            ("https://example.com:443/", "example.com"),
            ("https://user:pass@example.com/", "example.com"),
            ("https://user:pass@example.com:8080/", "example.com"),
            ("ftp://example.com", "example.com"),
            ("//example.com", "example.com"),
            ("https://sub.example.com./", "example.com"),
            ("https://EXAMPLE.COM:8080/PAGE?X=1#Y", "example.com"),
            ("https://clipboard.example/page", "clipboard.example"),
            ("https://example.com.evil.com/", "evil.com"),
            ("http://192.168.1.1:8080/", "192.168.1.1"),
            ("https://[::1]:8080/", "::1"),
            ("https://[2001:db8::1]/", "2001:db8::1"),
        ]
        for text, want in cases:
            with self.subTest(text=text):
                self.assertEqual(strip_domain(text), want)

    def test_bare_hosts(self):
        cases = [
            ("example.com", "example.com"),
            ("example.com\n", "example.com"),
            ("  https://example.com  ", "example.com"),
            ("example.com:8080", "example.com"),
            ("example.com?q=1", "example.com"),
            ("example.com#frag", "example.com"),
            ("user@example.com", "example.com"),
            ("user@example.com:8080", "example.com"),
            ("user@sub.example.com", "example.com"),
            ("@example.com", "example.com"),
            ("sub.example.com", "example.com"),
            ("example.co.uk", "example.co.uk"),
            ("foo.bar", "foo.bar"),
            ("123.com", "123.com"),
            ("192.168.1.1", "192.168.1.1"),
            ("0.0.0.0", "0.0.0.0"),
            ("[::1]", "::1"),
            ("[::1]:8080", "::1"),
        ]
        for text, want in cases:
            with self.subTest(text=text):
                self.assertEqual(strip_domain(text), want)

    def test_not_domains(self):
        cases = [
            None,
            "",
            "   ",
            "localhost",
            "foo",
            "999.999.999.999",
            "192.168.001.1",
            "mailto:foo@example.com",
            "example.com:abc",
            "example.com:",
            ":8080",
            "https://:8080/",
            "https://example.com:8080:9090/",
            "https://[::1",
            "https://[::1]:abc/",
            "[::1]:abc",
            "example.com@",
            "example.org/path?q=1",
            "ty. ill let you know. im going to get them to seal up the holes in the back next week and see if it stops him, or hes living in the building",
            "example.com/",
            "sub.example.com./",
            "file:///etc/passwd",
            "https:///path",
            "///",
            "https://@/",
            "?q=1",
            "#",
        ]
        for text in cases:
            with self.subTest(text=text):
                self.assertIsNone(strip_domain(text))
