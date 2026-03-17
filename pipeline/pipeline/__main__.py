"""Entry point for running the pipeline as a module.

This allows the pipeline to be run with:
    python -m pipeline <command>
"""

from pipeline.cli import cli_main

if __name__ == "__main__":
    cli_main()
