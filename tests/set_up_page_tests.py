"""Set up what the workbench page's browser tests need, run with the network before the tests (the setup command).

The tests drive the page in a headless Chromium, contained and offline. This installs that browser, and keeps a copy
of each library the page loads from the CDN by a <script> tag (marked, DOMPurify), read from the page itself so the
pins live in one place. The tests answer the page's requests for them from these copies. Both go under the home
directory: in a run that is the codebase's own home, which the setup command fills and the tests only read.

Monaco is not copied: it loads many files through its own loader, and no browser test needs the editor yet.
"""
import re
import subprocess
import sys
import urllib.request
from pathlib import Path

PAGE = Path(__file__).resolve().parent.parent / "workbench" / "page.html"
CDN = "https://cdn.jsdelivr.net/"
LIBRARIES = Path.home() / ".cache" / "tomfactory" / "page-libraries"     # a copy of each, at its path on the CDN


def page_libraries() -> list[str]:
    """The CDN address of every library the page loads by a <script> tag."""
    return re.findall(r'<script src="(' + re.escape(CDN) + r'[^"]+)"', PAGE.read_text())


def kept_copy(address: str) -> Path:
    """Where the copy of the library at `address` is kept."""
    return LIBRARIES / address.removeprefix(CDN)


def main() -> None:
    subprocess.run([Path(sys.executable).parent / "playwright", "install", "--only-shell", "chromium"], check=True)
    for address in page_libraries():
        copy = kept_copy(address)
        if not copy.is_file():
            copy.parent.mkdir(parents=True, exist_ok=True)
            with urllib.request.urlopen(address, timeout=60) as reply:
                copy.write_bytes(reply.read())


if __name__ == "__main__":
    main()
