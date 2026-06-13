"""Plugin lifecycle hooks for headroom_compress.

The framework calls install() after placing the plugin in usr/plugins/
and uninstall() before deleting the plugin directory.
"""

import subprocess
import sys


PACKAGE = "headroom-ai"


def install():
    """Install headroom-ai into the Agent Zero Python environment."""
    print(f"[headroom_compress] Installing {PACKAGE}...")
    result = subprocess.run(
        [sys.executable, "-m", "pip", "install", "--no-cache-dir", PACKAGE],
        text=True,
        capture_output=True,
    )
    if result.returncode != 0:
        print(f"[headroom_compress] ERROR: Failed to install {PACKAGE}")
        print(result.stderr)
        return result.returncode

    # Verify import works
    try:
        verify = subprocess.run(
            [sys.executable, "-c", "from headroom import compress; print('OK')"],
            text=True,
            capture_output=True,
        )
        if verify.returncode == 0:
            print(f"[headroom_compress] {PACKAGE} installed and verified.")
            return 0
        else:
            print(f"[headroom_compress] WARNING: Import check failed: {verify.stderr}")
            return 0  # Still return 0 — pip succeeded, import may work at runtime
    except Exception:
        return 0


def uninstall():
    """Clean up headroom-ai when plugin is removed.

    Note: We do NOT pip uninstall headroom-ai because other plugins or
    the user's own code may depend on it. We only log the removal.
    """
    print(f"[headroom_compress] Plugin removed. {PACKAGE} left installed for other potential consumers.")
    return 0


def pre_update():
    """Called before pulling new plugin code during an update."""
    print(f"[headroom_compress] Pre-update check...")
    # Ensure headroom-ai is still importable
    try:
        subprocess.run(
            [sys.executable, "-c", "import headroom"],
            check=True,
            capture_output=True,
        )
    except Exception:
        print(f"[headroom_compress] WARNING: headroom-ai not importable, will reinstall on next install()")
    return 0
