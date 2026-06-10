# Natural-language Q&A with the Neo4j MCP server

The [official Neo4j MCP server](https://neo4j.com/docs/mcp/current/installation/)
lets an LLM (Claude in Cursor / Claude Desktop / VS Code) query the graph in
plain English. It inspects the schema and runs Cypher for you, so you can ask
the customer's questions live during the demo.

## Install

Already included in `requirements.txt`. To install standalone:

```bash
pip install neo4j-mcp-server      # provides `python -m neo4j_mcp_server` and the `neo4j-mcp` binary
# or
brew install neo4j-mcp
```

## Configure (Cursor)

A working config lives at the repo root in `.cursor/mcp.json` (gitignored
because it contains the password). To recreate it from scratch:

```bash
cp mcp/mcp.json.example .cursor/mcp.json
# then edit .cursor/mcp.json and fill in your Aura URI / username / password
```

Point `command` at the Python interpreter that has `neo4j-mcp-server` installed
(for this repo that is `.venv/bin/python`). `NEO4J_READ_ONLY: "true"` keeps the
demo safe by disabling write tools.

After editing, restart Cursor (or toggle the server in Settings -> MCP) and
confirm the `neo4j` server shows its tools.

## Configure (Claude Desktop)

Add the same `mcpServers` block to
`~/Library/Application Support/Claude/claude_desktop_config.json` and restart
Claude Desktop.

## Try these questions (map to the two use cases)

UC1 - Ownership, Influence & Relationship Intelligence:

- "Which sponsors co-invest with each other the most, and in which companies?"
- "Show me the companies owned both directly and through a co-investment vehicle."
- "Which entities have the highest influence score, and why?"
- "Find sponsors with very similar portfolios that aren't directly connected."
- "What sponsor ecosystems (communities) exist in the data?"

UC2 - Cross-Border Enterprise, Segment & Exposure View:

- "What is the total exposure of enterprise EN001 broken down by jurisdiction and currency?"
- "Show the cross-border legal-entity hierarchy for the largest enterprise."
- "Which legal entities have the highest systemic risk score?"
- "Is there a guarantee pathway connecting LE0001 and LE0050?"
- "Which legal entities cluster together across formal enterprise boundaries?"

> Tip: the graph already has `influenceScore`, `communityId`, `riskScore`,
> `exposureCommunity` and `SIMILAR_TO` written onto it by the AI lens, so the
> model can answer the "AI" questions directly from stored properties.
