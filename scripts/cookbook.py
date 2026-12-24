"""Cookbook of verified questions about the organizational data contract (OCPCRT-1036).

Each entry asks one question, answers it with a GraphQL query and an equivalent Python snippet, and
states the expected answer on a fixture revision. Draft entries are written ahead of the reader and
the GraphQL service (OCPCRT-1042), so the checks here validate the entries themselves.
"""

from __future__ import annotations

import ast
import json
import re
from datetime import date, datetime
from enum import StrEnum
from pathlib import Path
from typing import Any

import yaml
from graphql import GraphQLSyntaxError, OperationDefinitionNode, parse
from pydantic import BaseModel, ConfigDict, Field, model_validator

COOKBOOK_DIR = Path(__file__).resolve().parent.parent / "cookbook"
ENTRIES_DIR = COOKBOOK_DIR / "entries"
FIXTURE_FILE = COOKBOOK_DIR / "fixture.yaml"

# The runner provides this variable from an answer's evaluation date.
EVALUATION_TIME_VARIABLE = "evaluationTime"
ANSWER_KINDS = ("ids", "rows", "data", "value", "error")
ENTRY_ID = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
TOOL_NAME = re.compile(r"^[a-z][a-z0-9]*(?:_[a-z0-9]+)*$")
# Dotted field names, where [] flattens a list, for example org.team.roleHolders.edges[].node.id
SELECT_PATH = re.compile(r"^(?:\[\]|[A-Za-z_]\w*(?:\[\])?)(?:\.[A-Za-z_]\w*(?:\[\])?)*$")
NAMESPACED_ID = re.compile(r"\b(?:id|ldap|gh|jira):[A-Za-z0-9][\w./-]*")


class Status(StrEnum):
    DRAFT = "draft"
    VERIFIED = "verified"


class _Model(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class GraphQLForm(_Model):
    query: str
    variables: dict[str, Any] = Field(default_factory=dict)
    select: str


class PythonForm(_Model):
    code: str
    select: str


class Answer(_Model):
    """The expected result on one revision, at one evaluation date when time matters. Exactly one kind is set."""

    revision: str
    evaluated_at: date | None = None
    ids: frozenset[str] | None = None
    rows: tuple[dict[str, Any], ...] | None = None
    data: Any = None
    value: bool | int | str | None = None
    error: str | None = None

    @model_validator(mode="after")
    def _exactly_one_kind(self) -> Answer:
        kinds = [kind for kind in ANSWER_KINDS if kind in self.model_fields_set]
        if len(kinds) != 1:
            raise ValueError(f"an answer sets exactly one of {', '.join(ANSWER_KINDS)}, not {kinds or 'none'}")
        return self


class Entry(_Model):
    id: str
    question: str
    status: Status
    publication: str
    graphql: GraphQLForm
    python: PythonForm
    answers: tuple[Answer, ...] = Field(min_length=1)
    why: str
    mcp_tool: str | None = None


class FixtureEntity(_Model):
    type: str
    name: str
    path: str | None = None


class Activation(_Model):
    sequence: int
    at: datetime
    revision: str


class Publication(_Model):
    source: str
    revisions: tuple[str, ...]
    activations: tuple[Activation, ...] = ()
    entities: dict[str, FixtureEntity]
    principals: dict[str, str]

    def known_ids(self) -> frozenset[str]:
        return frozenset(self.entities) | frozenset(self.principals)


class Fixture(_Model):
    publications: dict[str, Publication]


def load_fixture() -> Fixture:
    return Fixture.model_validate(yaml.safe_load(FIXTURE_FILE.read_text()))


def load_entries(entries_dir: Path = ENTRIES_DIR) -> dict[str, Entry]:
    """Every cookbook entry, keyed by its file name without the extension."""
    return {
        path.stem: Entry.model_validate(yaml.safe_load(path.read_text())) for path in sorted(entries_dir.glob("*.yaml"))
    }


def referenced_ids(entry: Entry) -> frozenset[str]:
    """Namespaced IDs an entry mentions in its query, variables, snippet or answers."""
    texts = [entry.graphql.query, json.dumps(entry.graphql.variables), entry.python.code]
    texts.extend(json.dumps(answer.model_dump(mode="json")) for answer in entry.answers)
    return frozenset(match for text in texts for match in NAMESPACED_ID.findall(text))


def entry_problems(entry: Entry, fixture: Fixture) -> list[str]:
    """What is wrong with an entry, as readable messages. An empty list means it is well formed."""
    problems: list[str] = []
    if not ENTRY_ID.match(entry.id):
        problems.append(f"entry ID {entry.id!r} is not lowercase words joined by hyphens")
    if entry.mcp_tool is not None and not TOOL_NAME.match(entry.mcp_tool):
        problems.append(f"MCP tool name {entry.mcp_tool!r} is not snake_case")
    publication = fixture.publications.get(entry.publication)
    if publication is None:
        return [*problems, f"unknown publication {entry.publication!r}"]

    runner_variables = {EVALUATION_TIME_VARIABLE} if any(a.evaluated_at for a in entry.answers) else set()
    problems.extend(_graphql_problems(entry.graphql, runner_variables))
    problems.extend(_python_problems(entry.python))
    for form, path in (("graphql", entry.graphql.select), ("python", entry.python.select)):
        if not SELECT_PATH.match(path):
            problems.append(f"{form} select path {path!r} is not dotted field names with optional []")

    problems.extend(f"unknown ID {unknown}" for unknown in sorted(referenced_ids(entry) - publication.known_ids()))
    for answer in entry.answers:
        if answer.revision not in publication.revisions:
            problems.append(f"answer for unknown revision {answer.revision!r}")
    occasions = [(answer.revision, answer.evaluated_at) for answer in entry.answers]
    if len(occasions) != len(set(occasions)):
        problems.append("two answers for the same revision and evaluation date")
    return problems


def _graphql_problems(form: GraphQLForm, runner_variables: set[str]) -> list[str]:
    try:
        document = parse(form.query)
    except GraphQLSyntaxError as error:
        return [f"GraphQL does not parse: {error.message}"]
    operations = [node for node in document.definitions if isinstance(node, OperationDefinitionNode)]
    if len(operations) != 1:
        return [f"GraphQL defines {len(operations)} operations instead of one"]
    declared = {definition.variable.name.value for definition in operations[0].variable_definitions or ()}
    problems = [
        f"GraphQL variable ${name} has no value" for name in sorted(declared - set(form.variables) - runner_variables)
    ]
    problems.extend(f"value for undeclared GraphQL variable ${name}" for name in sorted(set(form.variables) - declared))
    return problems


def _python_problems(form: PythonForm) -> list[str]:
    try:
        module = ast.parse(form.code)
    except SyntaxError as error:
        return [f"Python does not parse: {error.msg}"]
    if not module.body or not isinstance(module.body[-1], ast.Expr):
        return ["Python snippet does not end in an expression that gives the result"]
    return []
