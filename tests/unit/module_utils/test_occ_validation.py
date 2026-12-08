#!/usr/bin/env python
# -*- coding: utf-8 -*-

# Copyright: (c) 2026, Marc Crébassa <aalaesar@gmail.com>
# Redistribution and use in source and binary forms, with or without
# modification, are permitted provided that the following conditions are met:

# * Redistributions of source code must retain the above copyright notice, this
#   list of conditions and the following disclaimer.

# * Redistributions in binary form must reproduce the above copyright notice,
#   this list of conditions and the following disclaimer in the documentation
#   and/or other materials provided with the distribution.

# THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS "AS IS"
# AND ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT LIMITED TO, THE
# IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A PARTICULAR PURPOSE ARE
# DISCLAIMED. IN NO EVENT SHALL THE COPYRIGHT HOLDER OR CONTRIBUTORS BE LIABLE
# FOR ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL, EXEMPLARY, OR CONSEQUENTIAL
# DAMAGES (INCLUDING, BUT NOT LIMITED TO, PROCUREMENT OF SUBSTITUTE GOODS OR
# SERVICES; LOSS OF USE, DATA, OR PROFITS; OR BUSINESS INTERRUPTION) HOWEVER
# CAUSED AND ON ANY THEORY OF LIABILITY, WHETHER IN CONTRACT, STRICT LIABILITY,
# OR TORT (INCLUDING NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY OUT OF THE USE
# OF THIS SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGE.

"""Replay the occ validation fixture against the occ interface.

The fixture `fixtures/occ/validation_cases.json` holds invocations that the real
occ parser accepted or rejected. For each case, this module:

- turns the recorded argv into the arguments a caller would pass (`--opt=value`
  becomes `opt="value"`, `--flag` becomes `flag=True`, other tokens are positionals);
- checks `NCServer.build_occ_args()` against the recorded outcome:
  - parser_accepted: the argument list must match the recorded one (option order
    is ignored until the ordering rule is specified);
  - parser_rejected: `OccSpecError` must be raised;
  - conditional: the argument list must be built, the refusal comes from occ at
    execution time and is not tested here.

The test methods are generated at import time, one per case, so a failure names
its case (index, command, kind). `run_occ` is mocked: nothing runs against a server.
"""

from __future__ import annotations

import json
import unittest
from collections.abc import Callable
from pathlib import Path
from typing import Any
from unittest import TestCase
from unittest.mock import MagicMock, patch

from ansible_collections.nextcloud.admin.plugins.module_utils.exceptions import (
    OccSpecError,
)
from ansible_collections.nextcloud.admin.plugins.module_utils.server import NCServer

SERVER_MODULE = "ansible_collections.nextcloud.admin.plugins.module_utils.server"
FIXTURES = Path(__file__).parent / "fixtures" / "occ"

STATUS = {
    "installed": True,
    "version": "35.0.1.1",
    "versionstring": "35.0.1",
    "edition": "",
    "maintenance": False,
    "needsDbUpgrade": False,
    "productname": "Nextcloud",
    "extendedSupport": False,
}


def split_argv(argv: list[str]) -> tuple[str, list[str], list[str]]:
    """Split a recorded occ invocation into its three parts.

    The first element is the command name. Every other token starting with `--`
    is an option (kept whole, with its `=value` if any). Every remaining token is
    a positional argument, in the order it appears.

    Example: ["user:add", "bob", "--display-name=Bob"]
    gives ("user:add", ["bob"], ["--display-name=Bob"]).
    """
    command, tokens = argv[0], argv[1:]
    positionals = [t for t in tokens if not t.startswith("--")]
    options = [t for t in tokens if t.startswith("--")]
    return command, positionals, options


def to_call(argv: list[str]) -> tuple[str, list[str], dict[str, Any]]:
    """Turn a recorded invocation into the arguments a caller would pass.

    The result is what `build_occ_args(command, *positionals, **kwargs)` receives:
    - `--name=value` becomes the keyword `name="value"` (value kept as a string);
    - `--name` on its own becomes the keyword `name=True`;
    - dashes in option names become underscores (`--display-name` -> `display_name`);
    - positionals are passed as they are.

    Example: ["user:add", "bob", "--group=staff", "--password-from-env"]
    gives ("user:add", ["bob"], {"group": "staff", "password_from_env": True}).

    The conversion is deliberately naive: it does not know which options take a
    value. That is the point, since the build function must decide, not the test.
    """
    command, positionals, options = split_argv(argv)
    kwargs: dict[str, Any] = {}
    for token in options:
        if "=" in token:
            name, value = token[2:].split("=", 1)
            kwargs[name.replace("-", "_")] = value
        else:
            kwargs[token[2:].replace("-", "_")] = True
    return command, positionals, kwargs


CORE: dict[str, Any] = json.loads((FIXTURES / "occ_list_core.json").read_text())
CASES: list[dict[str, Any]] = json.loads(
    (FIXTURES / "validation_cases.json").read_text()
)["cases"]


class TestOccValidationCases(TestCase):
    """Replay the occ validation fixture: one generated test method per case.

    The methods named `test_NNN_...` are not written in this class. They are
    attached by the loop at the end of the module, from `CASES`. This class only
    provides the shared setup.
    """

    module: MagicMock
    server: NCServer

    def setUp(self) -> None:
        """Create an NCServer whose occ calls are answered from the fixtures.

        `run_occ` is patched for the whole test, so no command reaches a server.
        Two calls are expected from NCServer: `status` (answered with STATUS) and
        `list` (answered with the core command list). Any other call fails the test.
        """
        self.module = MagicMock()
        patcher = patch(f"{SERVER_MODULE}.run_occ")
        self.mock_run_occ = patcher.start()
        self.addCleanup(patcher.stop)

        def fake_occ(
            module: Any, command: list[str], **kwargs: Any
        ) -> tuple[int, str, str, bool]:
            """Stand-in for run_occ: returns (rc, stdout, stderr, maintenance_mode)."""
            if command[0] == "status":
                return (0, json.dumps(STATUS), "", False)
            if command[0] == "list":
                return (0, json.dumps(CORE), "", False)
            raise AssertionError(f"unexpected occ call: {command}")

        self.mock_run_occ.side_effect = fake_occ
        self.server = NCServer(self.module)


def make_test(case: dict[str, Any]) -> Callable[[TestOccValidationCases], None]:
    """Build the test method for one validation case.

    The returned function closes over `case`, so each generated method checks its
    own case. Without this factory, every method would see the last case of the
    loop (a classic closure pitfall).

    The method does this:
    - `parser_rejected`: the call must raise `OccSpecError`;
    - otherwise: the call must return a list whose command, positionals and
      options match the recorded argv (options compared without order).
    """

    def test(self: TestOccValidationCases) -> None:
        """Run build_occ_args with the recorded arguments and check the outcome."""
        command, positionals, kwargs = to_call(case["argv"])
        if case["outcome"] == "parser_rejected":
            with self.assertRaises(OccSpecError):
                self.server.build_occ_args(command, *positionals, **kwargs)
            return

        result = self.server.build_occ_args(command, *positionals, **kwargs)
        _, expected_positionals, expected_options = split_argv(case["argv"])
        self.assertEqual(result[0], command)
        self.assertEqual(
            [t for t in result[1:] if not t.startswith("--")], expected_positionals
        )
        self.assertEqual(
            sorted(t for t in result[1:] if t.startswith("--")),
            sorted(expected_options),
        )

    test.__doc__ = f"{case['outcome']}: {case['argv']}"
    return test


# Generate one test method per case, at import time. The name carries the index,
# so a failure shows where the case is in the fixture, and the command and kind
# make it readable. Example: test_412_files_scan_bool_true.
for _index, _case in enumerate(CASES):
    _name = f"test_{_index:03d}_{_case['command'].replace(':', '_').replace('-', '_')}_{_case['kind']}"
    setattr(TestOccValidationCases, _name, make_test(_case))


if __name__ == "__main__":
    unittest.main()
