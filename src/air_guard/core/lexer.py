"""Small deterministic lexer for AIR source.

The parser is intentionally line-oriented, but this lexer is useful for syntax
diagnostics and tests that need token positions.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Token:
    kind: str
    value: str
    line: int
    column: int


SYMBOLS = set("()[],:|=<>")


def strip_line_comment(line: str) -> str:
    in_string = False
    escape = False
    for index, char in enumerate(line):
        if escape:
            escape = False
            continue
        if char == "\\" and in_string:
            escape = True
            continue
        if char == '"':
            in_string = not in_string
            continue
        if not in_string and char == "#":
            return line[:index]
        if not in_string and line[index : index + 2] == "//":
            return line[:index]
    return line


def lex(text: str) -> list[Token]:
    tokens: list[Token] = []
    for line_no, raw_line in enumerate(text.splitlines(), start=1):
        line = strip_line_comment(raw_line)
        index = 0
        while index < len(line):
            char = line[index]
            column = index + 1
            if char.isspace():
                index += 1
                continue
            if char == '"':
                start = index
                index += 1
                escape = False
                while index < len(line):
                    current = line[index]
                    if escape:
                        escape = False
                    elif current == "\\":
                        escape = True
                    elif current == '"':
                        index += 1
                        break
                    index += 1
                tokens.append(Token("STRING", line[start:index], line_no, column))
                continue
            if line[index : index + 2] in {"->", ">=", "<=", "==", "!="}:
                tokens.append(Token("SYMBOL", line[index : index + 2], line_no, column))
                index += 2
                continue
            if char in SYMBOLS:
                tokens.append(Token("SYMBOL", char, line_no, column))
                index += 1
                continue
            start = index
            while index < len(line) and not line[index].isspace() and line[index] not in SYMBOLS:
                if line[index : index + 2] == "->":
                    break
                index += 1
            tokens.append(Token("WORD", line[start:index], line_no, column))
    return tokens
