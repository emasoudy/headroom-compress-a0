"""Manual setup and maintenance script for headroom_compress.

Users trigger this from the A0 Plugins UI (Run Setup button).
It installs headroom-ai, verifies the import, and prints status.
Safe to run multiple times.
"""

import subprocess
import sys


PACKAGE = "headroom-ai"


def main():
    print("[headroom_compress] Checking installation...")

    # Check if headroom-ai is already installed
    check = subprocess.run(
        [sys.executable, "-c", "import headroom; print(headroom.__version__)"],
        text=True,
        capture_output=True,
    )

    if check.returncode == 0:
        version = check.stdout.strip()
        print(f"[headroom_compress] {PACKAGE} v{version} already installed.")
    else:
        print(f"[headroom_compress] {PACKAGE} not found. Installing...")
        result = subprocess.run(
            [sys.executable, "-m", "pip", "install", "--no-cache-dir", PACKAGE],
            text=True,
        )
        if result.returncode != 0:
            print(f"[headroom_compress] ERROR: Failed to install {PACKAGE}")
            return result.returncode
        print(f"[headroom_compress] {PACKAGE} installed successfully.")

    # Verify compress() works
    print("[headroom_compress] Verifying compress()...")
    verify = subprocess.run(
        [
            sys.executable,
            "-c",
            "from headroom import compress; "
            "r = compress([{'role':'user','content':'test'}], model='gpt-4o'); "
            "print(f'tokens_before={r.tokens_before}, tokens_after={r.tokens_after}')",
        ],
        text=True,
        capture_output=True,
    )

    if verify.returncode == 0:
        print(f"[headroom_compress] Verification passed: {verify.stdout.strip()}")
        print("[headroom_compress] Plugin is ready.")
        return 0
    else:
        print(f"[headroom_compress] WARNING: Verification failed: {verify.stderr.strip()}")
        print("[headroom_compress] The package is installed but may need additional system dependencies.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
