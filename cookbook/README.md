# Cookbook

Verified questions about the organizational data contract (OCPCRT-1036). Each entry asks one question that a person or an assistant would ask, answers it with a GraphQL query and an equivalent Python snippet, and states the expected answer on a fixture revision. The same entries will feed the documentation, the MCP shortcut tools and the AI usability tests.

## Status

The entries are drafts, written ahead of the reader and the GraphQL service as the executable specification for the first end-to-end path (OCPCRT-1042). CI checks their shape today:

- each entry matches the model in `scripts/cookbook.py`, and its file name matches its ID;
- every GraphQL query parses, defines one operation and declares exactly the variables it receives;
- every Python snippet parses and ends in an expression, whose value is the result;
- every select path is well formed, and every namespaced ID exists in `fixture.yaml`;
- every answer names a revision of its publication, at most once per revision and evaluation date.

When the reader and the GraphQL service can load the fixture, CI will run both forms and compare them with the answers, and an entry moves from `draft` to `verified`. The GraphQL field names and the Python `view` methods in the drafts are proposals for OCPCRT-1027 and OCPCRT-1032. Running the entries will settle them.

## Entry format

One YAML file per entry in `entries/`, named after the entry ID.

| Field | Meaning |
|---|---|
| `id` | Lowercase words joined by hyphens |
| `question` | The question in plain language |
| `status` | `draft` or `verified` |
| `publication` | A publication in `fixture.yaml` |
| `mcp_tool` | Optional. The snake_case name of the MCP shortcut tool this entry becomes |
| `graphql` | `query`, its `variables`, and the `select` path that extracts the answer from `data` |
| `python` | `code` run with `view` bound to the revision's view, and the `select` path that extracts the answer from its result |
| `answers` | One per revision, or per revision and `evaluated_at` date when time matters |
| `why` | Why the answer is what it is, written for a reader with no context |

An answer sets exactly one kind:

- `ids`: namespaced IDs, compared as a set;
- `rows`: an ordered list of mappings;
- `data`: an exact value;
- `value`: a single scalar;
- `error`: a stable error code, matched against `extensions.code`.

A select path is a dotted list of field names, where `[]` flattens a list, for example `org.team.roleHolders.edges[].node.id`. For answers with an `evaluated_at` date, the runner provides it as the GraphQL variable `$evaluationTime` and as the Python name `evaluation_time`.

## Fixture

`fixture.yaml` lists each publication the answers refer to, with its revisions, its activations and every entity and principal ID it carries.

- `shared-org` is the shared organizational fixture of OCPCRT-1005. Revisions `a` and `b` differ in Bob becoming Alpha's manager. `move` reparents Gamma to Platform, and `owner-change` drops Beta's ownership of `widget-api`. Activations 41, 42 and 43 serve A, B and A again, as in the OCPCRT-1042 script.
- `coverage` is the ownership coverage fixture of OCPCRT-971, plus one more entry that gives two results before midnight on 30 June 2026 and three after.

## Choices the drafts propose

- The registry entity type `org` is generated as `Organization`, with the lookup `organization(id:)`, because `org` is already the root field.
- Extensible vocabularies, such as role types and component relation types, are string codes in filters, for example `{role: {eq: "manager"}}`.
- Relations read from either end: `owns` and `ownedBy`, `effectiveMembers` and `effectiveMemberOf`, and Jira mappings through `mappedBy` on the Jira entity.
- The team overview example from the revision 5 note joins the cookbook with OCPCRT-1042, once composite answers and as-of selection can run.
