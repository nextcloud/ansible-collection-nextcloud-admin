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

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True, slots=True)
class OptionSpec:
    name: str
    shortcut: str | None
    accepts_value: bool
    value_required: bool
    repeatable: bool
    default: Any


@dataclass(frozen=True, slots=True)
class ArgumentSpec:
    name: str
    required: bool
    variadic: bool
    default: Any


@dataclass(frozen=True, slots=True)
class CommandSpec:
    name: str
    hidden: bool
    arguments: tuple[ArgumentSpec, ...] = ()
    options: dict[str, OptionSpec] = field(default_factory=dict)


def parse_occ_list(raw: dict[str, Any]) -> dict[str, CommandSpec]:
    """
    Process the command specs received from "occ list --format=json".

    The specs are filtered and adapted so they can be used to generate
    the Python interface for occ commands:
        - unused fields (help text, usage, descriptions) are removed;
        - aliases and version-specific option names are resolved;
        - format quirks are handled (e.g. an empty list where an object is expected);
        - a CommandSpec is produced for each command.

    Arguments:
        raw: Parsed JSON output of "occ list --format=json".

    Returns:
        A mapping from command name to its CommandSpec.

    See specs/001-occ-interface/spec.md for this feature and
    .specify/memory/constitution.md for the project constraints.
    """
    pass
