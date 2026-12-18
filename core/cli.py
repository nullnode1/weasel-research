# =============================================================================
# core/cli.py - Command-line options
# -----------------------------------------------------------------------------
# The interactive menu is the default entry point; these flags are for quick
# scripted/shortcut starts and for small local models:
#   --mini      start the compact 6-tool mode directly
#   --lang CODE override the UI language for this run (e.g. --lang tr)
#   --version   print the version and exit
# =============================================================================

import argparse

from core.i18n import t, has_language


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="main.py",
        description="Weasel Research — terminal research agent",
    )
    parser.add_argument("--mini", action="store_true",
                        help="start the compact mini mode (6 tools, short prompt) "
                             "for small/local models")
    parser.add_argument("--lang", metavar="CODE", default=None,
                        help="UI language code for this run (e.g. tr, de)")
    parser.add_argument("--version", action="store_true",
                        help="print the version and exit")
    return parser


def parse_args(argv=None):
    """Parse CLI args; invalid language codes fail loudly with a clear message."""
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.lang and not has_language(args.lang):
        parser.error(f"unknown language code: {args.lang}")
    return args


def version_string() -> str:
    return f"Weasel Research {t('app.version', 'en')}"
