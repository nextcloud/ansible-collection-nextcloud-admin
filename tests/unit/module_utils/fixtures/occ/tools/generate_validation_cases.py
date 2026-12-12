#!/usr/bin/env python3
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

"""Generate validation cases by asking the real occ parser to accept or reject them.

The script reads `occ list --format=json`, builds one invocation per rule
(minimal call, missing argument, unknown option, flag given a value, value
option without its value, bool-default option, variadic argument) and submits
each invocation to occ. The outcome is taken from occ's parser messages only:
parser_accepted, parser_rejected, or conditional when occ refuses a call that
the JSON allows. Hidden commands, config:*, app_api:*, *:worker and the _global
namespace are skipped. Options with the same shape are tested once.

Run it on the Nextcloud host, as the owner of occ (usually www-data). It needs
only PHP and the Nextcloud path. From a container, copy it in and run it as
www-data. Commands that change the server are only executed with
--execute-mutating, so use that flag on test instances only. Without it, cases
that occ would accept on a mutating command are recorded as not_run.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import signal
import subprocess
import sys
from pathlib import Path
from typing import Any

EXCLUDED_PREFIXES = ("config:", "app_api:")
GLOBAL_OPTIONS = {
    "help",
    "quiet",
    "verbose",
    "version",
    "ansi",
    "no-ansi",
    "no-interaction",
    "silent",
    "no-warnings",
}
READ_ONLY = re.compile(
    r"(^|:|-)(list|info|check|match|status|get|help|setupchecks|show)($|:|-)"
)
PARSE_ERRORS = re.compile(
    r"option does not exist|option does not accept a value|option requires a value|"
    r"Not enough arguments|Too many arguments|Command \".*\" is not defined"
)
RUN_SUFFIX = ["--no-ansi", "--no-interaction", "--no-warnings"]
# Unknown-option refusal is generic Symfony behaviour: a few commands are enough.
UNKNOWN_OPTION_SAMPLE = {"user:add", "app:list", "files:scan"}


def parse_args() -> argparse.Namespace:
    """Read command line arguments."""
    parser = argparse.ArgumentParser(
        description="Generate occ validation cases from the real occ parser."
    )
    parser.add_argument(
        "--nextcloud-path",
        required=True,
        type=Path,
        help="Nextcloud root, containing occ",
    )
    parser.add_argument("--php", default="php", help="PHP binary (default: php)")
    parser.add_argument("--output", required=True, type=Path, help="JSON file to write")
    parser.add_argument(
        "--only", default="", help="comma-separated command names to restrict to"
    )
    parser.add_argument(
        "--timeout", type=int, default=120, help="seconds before a command is killed"
    )
    parser.add_argument(
        "--execute-mutating",
        action="store_true",
        help="also execute accepted cases on commands that change the server (test instances only)",
    )
    return parser.parse_args()


def occ(
    php: str, nextcloud_path: Path, argv: list[str], timeout: int
) -> tuple[int, str]:
    """Run occ and return (returncode, combined output). Kill the whole process group on timeout."""
    full = [php, str(nextcloud_path / "occ"), *argv, *RUN_SUFFIX]
    proc = subprocess.Popen(
        full,
        cwd=nextcloud_path,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        start_new_session=True,
    )
    try:
        stdout, stderr = proc.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        os.killpg(proc.pid, signal.SIGKILL)
        proc.communicate()
        return -1, "TIMEOUT"
    return proc.returncode, (stdout + stderr).strip()


def load_commands(php: str, nextcloud_path: Path) -> tuple[dict[str, Any], set[str]]:
    """Return the raw occ list data and the names of the general (_global) commands."""
    _, raw = occ(php, nextcloud_path, ["list", "--format=json"], timeout=60)
    data = json.loads(raw)
    general = set(
        next(n["commands"] for n in data["namespaces"] if n["id"] == "_global")
    )
    return data, general


def in_scope(cmd: dict[str, Any], general: set[str]) -> bool:
    """Keep commands that are neither hidden, excluded by prefix, general, nor workers."""
    name = cmd["name"]
    return (
        not cmd["hidden"]
        and not name.startswith(EXCLUDED_PREFIXES)
        and not name.endswith(":worker")
        and name not in general
    )


def option_signature(kind: str, opt: dict[str, Any]) -> str:
    """Identify an option shape, so that the same shape is tested once."""
    return f"{kind}|{opt['name']}|{opt['is_multiple']}|{type(opt['default']).__name__}"


def cases_for(cmd: dict[str, Any]) -> list[dict[str, Any]]:
    """Build the invocations to submit for one command."""
    name = cmd["name"]
    args = cmd["definition"]["arguments"] or {}
    required = [a for a in args.values() if a["is_required"] and not a["is_array"]]
    variadic = [a for a in args.values() if a["is_array"]]
    required_variadic = [a for a in variadic if a["is_required"]]
    dummy = ["x"] * (len(required) + (1 if required_variadic else 0))
    options = {
        k: o for k, o in cmd["definition"]["options"].items() if k not in GLOBAL_OPTIONS
    }
    read_only = bool(READ_ONLY.search(name))

    out: list[dict[str, Any]] = []

    def add(
        kind: str,
        argv: list[str],
        expected: str,
        run: bool,
        signature: str | None = None,
    ) -> None:
        out.append(
            {
                "command": name,
                "kind": kind,
                "argv": [name, *argv],
                "expected": expected,
                "run": run,
                "signature": signature,
            }
        )

    add("minimal", dummy, "parser_accepted", read_only)

    if required:
        add("missing_required_arg", [], "parser_rejected", True)

    if name in UNKNOWN_OPTION_SAMPLE:
        add("unknown_option", dummy + ["--zz-unknown-option"], "parser_rejected", True)

    for opt in options.values():
        if not opt["accept_value"]:
            add(
                "flag_with_value",
                dummy + [f"{opt['name']}=x"],
                "parser_rejected",
                True,
                option_signature("flag_with_value", opt),
            )
        elif opt["is_value_required"]:
            add(
                "value_required_missing",
                dummy + [opt["name"]],
                "parser_rejected",
                True,
                option_signature("value_required_missing", opt),
            )
        if opt["accept_value"] and isinstance(opt["default"], bool):
            for literal in ("true", "false"):
                add(
                    f"bool_{literal}",
                    dummy + [f"{opt['name']}={literal}"],
                    "parser_accepted",
                    read_only,
                )

    if variadic:
        add("variadic_one", dummy + ["x"], "parser_accepted", read_only)

    return out


def classify(message: str, expected: str, has_optional_positional: bool) -> str:
    """Return accepted, rejected, conditional or timeout, from occ messages only.

    A refusal for a missing argument, on a command that declares optional
    positional arguments, is conditional: the JSON marks the argument optional,
    but the command enforces it at execution time.
    """
    if message == "TIMEOUT":
        return "timeout"
    refused = bool(PARSE_ERRORS.search(message))
    if (
        refused
        and expected == "parser_accepted"
        and has_optional_positional
        and "Not enough arguments" in message
    ):
        return "conditional"
    return "parser_rejected" if refused else "parser_accepted"


def main() -> int:
    """Generate the cases and write them to --output."""
    args = parse_args()
    data, general = load_commands(args.php, args.nextcloud_path)
    _, status = occ(
        args.php, args.nextcloud_path, ["status", "--output", "json"], timeout=60
    )

    only = {n for n in args.only.split(",") if n}
    commands = [
        c
        for c in data["commands"]
        if in_scope(c, general) and (not only or c["name"] in only)
    ]

    results: list[dict[str, Any]] = []
    seen: set[str] = set()
    for cmd in commands:
        for case in cases_for(cmd):
            signature = case.pop("signature")
            if signature is not None:
                if signature in seen:
                    continue
                seen.add(signature)
            if not case["run"] and not args.execute_mutating:
                case["outcome"] = "not_run"
                case["executed"] = False
            else:
                rc, message = occ(
                    args.php, args.nextcloud_path, case["argv"], args.timeout
                )
                has_optional = any(
                    not a["is_required"]
                    for a in (cmd["definition"]["arguments"] or {}).values()
                )
                case["outcome"] = classify(message, case["expected"], has_optional)
                case["executed"] = True
                case["rc"] = rc
            case.pop("expected", None)
            case.pop("run", None)
            results.append(case)

    payload = {
        "semantics": (
            "outcome is occ's parser decision: parser_accepted means the arguments were valid, "
            "not that the command succeeded. rc is the exit code when executed is true."
        ),
        "status": json.loads(status),
        "cases": results,
    }
    args.output.write_text(json.dumps(payload, indent=1, ensure_ascii=False) + "\n")
    print(f"wrote {len(results)} cases to {args.output}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
