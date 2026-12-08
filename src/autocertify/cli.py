"""Command-line entry point for AutoCertify."""

import argparse

from autocertify import __version__


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="autocertify",
        description="Chatbot-driven bulk certificate generator.",
    )
    parser.add_argument("--version", action="version", version=f"autocertify {__version__}")
    parser.parse_args(argv)
    print("AutoCertify is under construction. Try: autocertify --version")
    return 0
