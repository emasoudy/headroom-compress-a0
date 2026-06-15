import json
import re
import time
import uuid
from pathlib import Path

from helpers.extension import Extension
from helpers.print_style import PrintStyle
from helpers import plugins, tokens as token_helper
from langchain_core.messages import HumanMessage


DATA_NAME_HEADROOM_STATS = "headroom_compression_stats"

# Persistent stats file — survives restarts
_PLUGIN_DIR = Path(__file__).resolve()
for _p in _PLUGIN_DIR.parents:
    if (_p / "plugin.yaml").exists():
        _PLUGIN_DIR = _p
        break
_STATS_FILE = _PLUGIN_DIR / "stats.json"

_MAX_RECENT_EVENTS = 20

# Match content wrapped in ```json ... ``` fences
_CODE_FENCE_RE = re.compile(r"^```(?:json)?\s*\n(.*?)\n```\s*$", re.DOTALL)


class HeadroomCompress(Extension):
    """Surgical field-level compression of tool outputs.

    Decomposes each HumanMessage, detects tool-result JSON, and compresses
    ONLY the tool_result field value. System prompts, user instructions,
    AI responses, and behavioral rules are left byte-for-byte identical.
    """

    async def execute(self, data: dict = None, **kwargs):
        if not self.agent or data is None:
            return

        messages = data.get("result")
        if not messages or not isinstance(messages, list):
            return

        # --- load plugin config ---
        try:
            cfg = plugins.get_plugin_config(
                "headroom_compress", agent=self.agent
            ) or {}
        except Exception:
            cfg = {}

        min_field_tokens = cfg.get("min_field_tokens", 200)
        log_stats = cfg.get("log_stats", True)
        fallback_model = cfg.get("fallback_model", "gpt-4o")
        target_ratio = cfg.get("target_ratio", 0.5)

        # --- check dependency ---
        try:
            from headroom import compress as hr_compress
        except ImportError:
            self._notify_missing_dep()
            return

        model_params = self._get_model_params(fallback_model)

        total_before = 0
        total_after = 0
        total_saved = 0
        all_transforms = []
        compressed_count = 0
        per_field_events = []

        # --- process each message surgically ---
        for i, msg in enumerate(messages):
            if not isinstance(msg, HumanMessage):
                continue

            content = msg.content
            if not isinstance(content, str):
                continue

            parsed, had_fences = self._try_parse_json(content)
            if parsed is None:
                continue

            if "tool_name" not in parsed or "tool_result" not in parsed:
                continue

            # Skip already-compressed fields (prevents duplicate events)
            if parsed.get("_hr_compressed"):
                continue

            tool_result_raw = parsed["tool_result"]
            if not isinstance(tool_result_raw, str) or not tool_result_raw.strip():
                continue

            # Content hash tracking — prevents re-compression across turns
            content_hash = hash(tool_result_raw)
            compressed_set = self.agent.get_data("_hr_compressed_hashes")
            if compressed_set is None:
                compressed_set = set()
                self.agent.set_data("_hr_compressed_hashes", compressed_set)
            if content_hash in compressed_set:
                continue

            field_tokens = token_helper.approximate_tokens(tool_result_raw)
            if field_tokens < min_field_tokens:
                continue

            # --- COMPRESS ONLY THIS FIELD ---
            try:
                result = hr_compress(
                    [{"role": "user", "content": tool_result_raw}],
                    compress_user_messages=True,
                    target_ratio=target_ratio,
                    **model_params,
                )
            except Exception as e:
                PrintStyle(font_color="orange", padding=True).print(
                    f"[headroom_compress] Field compression failed for "
                    f"'{parsed.get('tool_name', '?')}': {e}"
                )
                continue

            if result.tokens_saved <= 0:
                continue

            # --- RECOMPOSE ---
            compressed_value = result.messages[0]["content"]
            parsed["tool_result"] = compressed_value
            parsed["_hr_compressed"] = True
            compressed_set.add(content_hash)

            new_json = json.dumps(parsed, ensure_ascii=False)
            if had_fences:
                msg.content = "```json\n" + new_json + "\n```"
            else:
                msg.content = new_json

            total_before += result.tokens_before
            total_after += result.tokens_after
            total_saved += result.tokens_saved
            all_transforms.extend(result.transforms_applied)
            compressed_count += 1
            per_field_events.append({
                "tool_name": parsed.get("tool_name", "unknown"),
                "before": result.tokens_before,
                "after": result.tokens_after,
                "saved": result.tokens_saved,
                "timestamp": time.time(),
            })

        if compressed_count == 0:
            return

        # --- store in-memory stats ---
        ratio = total_saved / total_before if total_before else 0
        stats = {
            "tokens_before": total_before,
            "tokens_after": total_after,
            "tokens_saved": total_saved,
            "compression_ratio": ratio,
            "transforms": list(set(all_transforms)),
            "fields_compressed": compressed_count,
            "model": model_params.get("model", "unknown"),
        }
        self.agent.set_data(DATA_NAME_HEADROOM_STATS, stats)

        # --- persist cumulative stats to file ---
        self._persist_stats(total_before, total_after, total_saved,
                            compressed_count, per_field_events)

        # --- log to context ---
        if log_stats:
            pct = round(ratio * 100, 1)
            heading = (
                f"{self.agent.agent_name}: Headroom compressed "
                f"{compressed_count} tool result(s) — "
                f"{total_before:,} -> {total_after:,} tokens "
                f"(-{pct}%)"
            )
            try:
                self.agent.context.log.log(
                    type="info",
                    heading=heading,
                    content=f"Fields compressed: {compressed_count}\n"
                            f"Transforms: {', '.join(set(all_transforms))}",
                )
            except Exception as e:
                PrintStyle(font_color="orange", padding=True).print(
                    f"[headroom_compress] Log failed: {e}"
                )
            PrintStyle(font_color="#85C1E9", padding=True).print(heading)

    # ------------------------------------------------------------------
    # Stats persistence
    # ------------------------------------------------------------------

    def _persist_stats(self, before, after, saved, count, events):
        """Merge this compression event into the persistent stats file."""
        try:
            existing = self._load_stats_file()
            existing["total_tokens_before"] = existing.get("total_tokens_before", 0) + before
            existing["total_tokens_after"] = existing.get("total_tokens_after", 0) + after
            existing["total_tokens_saved"] = existing.get("total_tokens_saved", 0) + saved
            existing["total_compressions"] = existing.get("total_compressions", 0) + count
            existing["total_events"] = existing.get("total_events", 0) + 1
            if not existing.get("first_compression"):
                existing["first_compression"] = time.time()
            existing["last_compression"] = time.time()

            recent = existing.get("recent_events", [])
            recent = events + recent
            existing["recent_events"] = recent[:_MAX_RECENT_EVENTS]

            tmp = _STATS_FILE.with_suffix(".tmp")
            tmp.write_text(json.dumps(existing, indent=2, ensure_ascii=False))
            tmp.replace(_STATS_FILE)
        except Exception as e:
            PrintStyle(font_color="orange", padding=True).print(
                f"[headroom_compress] Stats persistence failed: {e}"
            )

    @staticmethod
    def _load_stats_file() -> dict:
        """Load cumulative stats from file, or return empty dict."""
        try:
            if _STATS_FILE.exists():
                return json.loads(_STATS_FILE.read_text())
        except Exception:
            pass
        return {}

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _notify_missing_dep(self):
        """Notify once per agent that headroom-ai is missing."""
        if self.agent.get_data("_headroom_dep_warned"):
            return
        self.agent.set_data("_headroom_dep_warned", True)
        PrintStyle(font_color="orange", padding=True).print(
            "[headroom_compress] headroom-ai not installed. "
            "Run plugin Setup or: pip install headroom-ai"
        )
        try:
            self.agent.context.log.log(
                type="warning",
                heading=f"{self.agent.agent_name}: Headroom not installed",
                content="headroom-ai package is missing. Compression disabled. "
                        "Run Setup from the Plugins UI.",
            )
        except Exception:
            pass

    def _get_model_params(self, fallback: str = "gpt-4o") -> dict:
        params = {"model": fallback}
        try:
            model = getattr(self.agent.config, "chat_model", None)
            if model:
                if hasattr(model, "name") and model.name and model.name.strip():
                    params["model"] = model.name.strip()
                if hasattr(model, "api_base") and model.api_base and model.api_base.strip():
                    params["api_base"] = model.api_base.strip()
                if hasattr(model, "api_key") and model.api_key and model.api_key.strip():
                    params["api_key"] = model.api_key.strip()
        except Exception:
            pass
        return params

    @staticmethod
    def _try_parse_json(content: str):
        """Try to parse content as JSON.

        Handles both raw JSON and code-fenced JSON.
        Returns (parsed_dict, had_fences) or (None, False).
        """
        if not content or not content.strip():
            return None, False

        stripped = content.strip()

        try:
            obj = json.loads(stripped)
            if isinstance(obj, dict):
                return obj, False
        except (json.JSONDecodeError, ValueError):
            pass

        match = _CODE_FENCE_RE.match(stripped)
        if match:
            try:
                obj = json.loads(match.group(1))
                if isinstance(obj, dict):
                    return obj, True
            except (json.JSONDecodeError, ValueError):
                pass

        return None, False
