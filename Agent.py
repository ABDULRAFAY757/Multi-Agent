"""
Compatibility wrapper for the multi-agent system.

The full implementation now lives in `backend/app/agents.py` so it can be
imported by both the CLI and the FastAPI backend. This file simply re-exports
the public classes/functions and keeps the original CLI entrypoint working.
"""

from backend.app.agents import *  # noqa: F401,F403


def main():
    """Entrypoint for the legacy CLI."""
    from backend.app.agents import main as _main

    _main()


if __name__ == "__main__":
    main()

