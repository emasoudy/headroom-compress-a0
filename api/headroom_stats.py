import json
from pathlib import Path

from helpers.api import ApiHandler
from flask import Request, Response


class HeadroomStats(ApiHandler):
    """API endpoint to query Headroom compression stats."""

    @classmethod
    def get_methods(cls) -> list[str]:
        return ["GET", "POST"]

    @classmethod
    def requires_auth(cls) -> bool:
        return True

    async def process(self, input: dict, request: Request) -> dict:
        # Check if headroom-ai is installed
        try:
            import headroom  # noqa: F401
            installed = True
            version = getattr(headroom, "__version__", "unknown")
        except ImportError:
            installed = False
            version = None

        # Read cumulative stats from persistent file
        cumulative = self._read_stats_file()

        return {
            "installed": installed,
            "version": version,
            "stats": cumulative if cumulative else None,
        }

    @staticmethod
    def _read_stats_file() -> dict:
        """Read cumulative stats from the plugin's stats.json file."""
        try:
            stats_file = Path(__file__).resolve().parent.parent / "stats.json"
            if stats_file.exists():
                return json.loads(stats_file.read_text())
        except Exception:
            pass
        return {}
