# Spec: Fix unused-import false positive for module used in type comment

## Background

`unused-import` (W0611) incorrectly flags a module import as unused when the module
is only referenced via a dotted name in a `# type:` comment, e.g. `# type: abc.ABC`.

Root causes in `pylint/checkers/variables.py`:

1. `_store_type_annotation_names` (line 1845) only reads `node.type_annotation`
   (PEP 526 style), ignoring `node.type_comment` on `Assign`, `For`, and `With` nodes.
2. `_store_type_annotation_node` (line 1823) handles `astroid.Name` and
   `astroid.Subscript` but not `astroid.Attribute` — so dotted names like `abc.ABC`
   (parsed as `Attribute(expr=Name("abc"), attrname="ABC")`) never contribute the
   module name `"abc"` to `_type_annotation_names`.

## Files to modify

- `pylint/checkers/variables.py`
  - `_store_type_annotation_node` (line 1823): add an `astroid.Attribute` branch that
    appends `node.expr.name` when `node.expr` is an `astroid.Name`.
  - `_store_type_annotation_names` (line 1845): after the existing
    `node.type_annotation` check, also call `_store_type_annotation_node` on
    `node.type_comment` when that attribute exists and is not `None`.

- `tests/functional/u/unused/unused_typing_imports.py`
  - Add test cases that cover module-qualified names in type comments on
    assignment, for-loop, and with-statement nodes.

## Context files

- `pylint/checkers/variables.py:849–857` — `leave_functiondef` already calls
  `_store_type_annotation_node` on `node.type_comment_returns` /
  `node.type_comment_args`; follow the same pattern for assignment nodes.
- `tests/functional/u/unused/unused_typing_imports.rc` — test config (min Python 3.6).
- `tests/functional/u/unused/unused_import.py` + `.txt` — example of how `.txt`
  expected-output files work (blank = no warnings expected).

## Acceptance criteria

- [ ] Given `import abc` and `X = ...  # type: abc.ABC`, no `unused-import` is emitted.
- [ ] Given `import abc` and `for x in []:  # type: abc.ABC`, no `unused-import` is emitted.
- [ ] Given `import abc` and `with ctx() as x:  # type: abc.ABC`, no `unused-import` is emitted.
- [ ] `from abc import ABC` with `Y = ...  # type: ABC` continues to produce no warning (pre-existing behaviour, must not regress).
- [ ] `import abc` with no usage still produces `unused-import` (true positive must not be suppressed).
- [ ] All existing tests in `tests/functional/u/unused/` continue to pass.

## Build/test

```bash
cd /home/agent/workspace
python -m pytest tests/functional/u/unused/unused_typing_imports.py -v
python -m pytest tests/functional/u/unused/ -v
python -m pytest tests/ -x -q
```

To run the functional test harness directly:
```bash
python -m pytest tests/test_functional.py -k "unused_typing_imports" -v
```

## Tests

Add to `tests/functional/u/unused/unused_typing_imports.py` a new section that
reproduces the exact scenario from the bug report:

```python
import abc as _abc_module
from abc import ABC as _ABC_class

_X = ...  # type: _abc_module.ABC
_Y = ...  # type: _ABC_class
```

No lines in the new section should appear in the expected-output `.txt` file (or the
file should remain absent, meaning zero warnings).

Also add:
- A for-loop variant: `for _val in []:  # type: _abc_module.ABC`
- A with-statement variant: `with ContextManager() as _ctx:  # type: _abc_module.ABC`

**Property to verify**: for every import name `n` that appears as the leading segment
of a dotted type comment (`# type: n.Something`), `n` must NOT appear in the emitted
`unused-import` messages. Test by asserting the functional output file lists zero new
warnings.

## Invariants

BehaviorPreservation(`_store_type_annotation_names`, extended version):
- The function must still populate `_type_annotation_names` for all previously handled
  cases (`node.type_annotation`, existing `astroid.Name` / `astroid.Subscript` nodes).
  No pre-existing passing test may regress.

TotalCoverage(`_store_type_annotation_node`, `astroid` node types):
- Before implementing, enumerate every `astroid` node type that can appear as the
  top-level annotation in a type comment: `Name`, `Attribute`, `Subscript`,
  `Const` (for string annotations), `BinOp` (for `X | Y` in newer Python).
  The implementation must handle or explicitly ignore each type.

## Patterns

- **Follow the existing pattern** in `variables.py:853-857` (`leave_functiondef`):
  call `_store_type_annotation_node(node.type_comment)` directly, mirroring how
  `node.type_comment_returns` is handled for functions.
- **Extend `_store_type_annotation_node`** with an `astroid.Attribute` branch before
  the early-return for non-`Subscript` types. For a dotted name `a.B`, append
  `type_annotation.expr.name` to `_type_annotation_names`. For deeper chains
  (`a.b.C`), walk `expr` recursively until reaching an `astroid.Name`.

## Enumerations

**Exit paths / node branches in `_store_type_annotation_node`** — agent must handle
all of the following before coding:
1. `isinstance(type_annotation, astroid.Name)` — already handled (append `.name`)
2. `isinstance(type_annotation, astroid.Attribute)` — **new branch needed** (append module name)
3. `isinstance(type_annotation, astroid.Subscript)` with `typing.` prefix — already handled
4. `isinstance(type_annotation, astroid.Subscript)` general case — already handled (extend with all `Name` children)
5. Anything else (e.g. `Const`, `BinOp`) — currently falls through silently; must remain safe (no crash)

**Callers of `_store_type_annotation_names`** — all must gain the `type_comment` fix:
1. `leave_for` (line 719)
2. `leave_assign` (line 1243)
3. `leave_with` (line 1246)
(All three already call `_store_type_annotation_names`; fixing the method body covers them.)

**Nodes that carry `type_comment` in astroid** (agent must verify each is covered):
- `astroid.Assign` — has `type_comment` attribute
- `astroid.For` — has `type_comment` attribute
- `astroid.With` — has `type_comment` attribute
- `astroid.FunctionDef` — already handled via `type_comment_returns` / `type_comment_args`; do NOT change that path

## DO NOT change

- `leave_functiondef` type-comment handling (lines 853-857) — already correct, must not be touched.
- `visit_arguments` type-comment handling (line 1249) — out of scope.
- The `.txt` expected-output files for any test other than `unused_typing_imports` —
  only add new no-warning cases; do not remove existing expected warnings.
- Checker message IDs, message text, or any message definitions.

## Configuration

No configuration values are involved. Do not introduce any.
