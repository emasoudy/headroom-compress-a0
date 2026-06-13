# Roadmap & Future Enhancements

## Current Release — v1.0.0 ✅

Surgical field-level compression of tool outputs in Agent Zero conversations.

- [x] Automatic compression of `tool_result` fields before each LLM call
- [x] System prompts, user instructions, and behavioral rules are never touched
- [x] Persistent stats dashboard (tokens saved, compression rate, recent activity)
- [x] Auto-install of headroom-ai dependency via Setup button
- [x] Content hash tracking to prevent duplicate compression events
- [x] Works with any LLM provider — no pricing assumptions, just tokens

---

## Planned Releases

### v1.1 — Visibility Toggle

**Goal:** Let users control where compression events appear.

- [ ] `show_in_chat` config setting (default: `false`)
  - `false`: Compression logs are info-level entries in the A0 log panel
  - `true`: Compression events appear as prominent expandable steps in the chat UI
- [ ] Compact badge in chat showing per-turn savings: `🔥 4.2K tokens saved`

### v1.2 — Compression Profiles

**Goal:** Fine-grained control over which tools get compressed and how aggressively.

- [ ] Per-tool compression rules in settings UI
  - Example: `code_execution_tool: aggressive` (target_ratio: 0.3)
  - Example: `search_engine: moderate` (target_ratio: 0.6)
  - Example: `text_editor: conservative` (target_ratio: 0.7)
- [ ] Whitelist/blacklist mode for specific tools
- [ ] Per-conversation compression history view

### v1.3 — Smart History Compression

**Goal:** Integrate with A0's own context management system.

- [ ] Hook into A0's `compress_large_messages()` — use Headroom instead of truncation
- [ ] Hook into A0's `summarize()` — use Headroom SmartCrusher before LLM summarization
- [ ] Configurable: replace vs supplement A0's built-in compression
- [ ] Reduces LLM calls for utility-model summarization

### v2.0 — MCP Tool Support

**Goal:** Extend compression to MCP (Model Context Protocol) tool outputs.

- [ ] Detect and compress MCP tool result fields
- [ ] MCP-specific content routing (PDFs, images, structured data)
- [ ] Support for MCP compression profiles

### v2.1 — Code-Aware Compression

**Goal:** Language-specific compression that understands code structure.

- [ ] Python: Preserve imports, function signatures, docstrings; compress function bodies
- [ ] JavaScript/TypeScript: Preserve exports, type definitions; compress implementations
- [ ] Go/Rust: Preserve struct definitions, trait declarations; compress bodies
- [ ] JSON: Preserve keys, compress large string values
- [ ] Logs: Pattern detection and deduplication

### v2.2 — Compression Quality Scoring

**Goal:** Verify compressed content preserves critical information.

- [ ] Post-compression quality check using lightweight utility model
- [ ] Auto-detect information loss risk (e.g., compressed code that no longer parses)
- [ ] Confidence score shown in dashboard
- [ ] Auto-fallback to original content if quality check fails

---

## Community Ideas

Ideas contributed by the community will be listed here. Open an issue at
https://github.com/emasoudy/headroom-compress-a0/issues with the `enhancement` label.

### Under Consideration

- **Cost estimation**: Optional per-model pricing configuration for dollar savings display
- **Compression warm-up**: Pre-compress common tool outputs at agent startup
- **Browser tool compression**: Compress HTML/DOM screenshots and page content
- **Subordinate agent awareness**: Pass compression stats to parent agent for context
- **Compression budget**: Maximum tokens to spend on compression per session
- **Export stats**: CSV/JSON export of compression history for analysis
- **A/B testing**: Compare agent responses with and without compression to verify quality

---

## Versioning Policy

We follow [Semantic Versioning](https://semver.org/):

- **MAJOR** (x.0.0): Breaking changes, fundamental architecture shifts
- **MINOR** (0.x.0): New features, backward compatible
- **PATCH** (0.0.x): Bug fixes, performance improvements, documentation

## Contributing

Found a bug or have an idea?

1. Open an issue: https://github.com/emasoudy/headroom-compress-a0/issues
2. Fork the repo and submit a PR
3. Star the project if you find it useful ⭐

## License

MIT — see [LICENSE](LICENSE)
