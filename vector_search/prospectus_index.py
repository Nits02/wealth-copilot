#!/usr/bin/env python3
"""
Backward-compatible entrypoint — delegates to Step 2 provisioner.

Prefer::
    uv run python -m vector_search.run_provision
"""

from vector_search.run_provision import main

if __name__ == "__main__":
    raise SystemExit(main())
