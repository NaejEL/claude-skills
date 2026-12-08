## Repository knowledge base (rgkb)

You have the `mcp__rgkb__*` tools (equivalent CLI: `{{interpreter}} .claude/rgkb/rgkb.py`). In a worktree (your working directory is not the session's), the MCP tools read the main tree: use the CLI from your working directory instead. For `{{agent}}`:

- Get your bearings before writing: `mcp__rgkb__definition` and `mcp__rgkb__neighbors` on the symbols that the spec or protocol names.
- Read `mcp__rgkb__notes` on the files to modify.
- After modifying, reindex (`mcp__rgkb__reindex` or `{{interpreter}} .claude/rgkb/rgkb.py index`) so the Verifier works on an up-to-date index.
- Record **no interpretation** as a note: you report, you do not conclude.
