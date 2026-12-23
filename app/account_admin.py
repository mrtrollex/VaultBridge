"""Operator-only initialization, setup proof issuance and password recovery."""

import argparse
import getpass
import sys
import warnings

from app.core.config import Settings
from app.services.account_state import AccountError, AccountStore, password_bytes, valid_username
from app.services.knowledge_spaces import SpaceError
from app.services.workspace_settings import bootstrap_settings


def _username(value):
    try:
        return valid_username(value)
    except AccountError:
        raise argparse.ArgumentTypeError("invalid username") from None


def _read_password():
    if not sys.stdin.isatty():
        raise AccountError("interactive_terminal_required", 422)
    with warnings.catch_warnings():
        warnings.simplefilter("error", getpass.GetPassWarning)
        password = getpass.getpass("New administrator password: ")
        if password != getpass.getpass("Repeat password: "):
            raise AccountError("passwords_do_not_match", 422)
    return password_bytes(password, new=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    initialize = commands.add_parser("initialize", help="initialize a new, empty store and issue a setup proof")
    initialize.add_argument("mode", choices=("fresh", "upgrade"))
    initialize.add_argument("--previous", choices=("v1.6.0", "development"), default="v1.6.0",
                            help="previous effective software baseline for an upgrade")
    commands.add_parser("setup-proof", help="replace a proof before the administrator has been created")
    recover = commands.add_parser("recover", help="set a new password and revoke sessions, including after restore")
    recover.add_argument("--username", type=_username)
    try:
        args = parser.parse_args(argv)
        settings = (Settings.from_env() if args.action == "initialize"
                    else bootstrap_settings(recovery=args.action == "recover"))
        store = AccountStore(settings)
        if args.action == "recover":
            store.recover(_read_password(), args.username)
            print("Administrator password reset. All administrator sessions have been revoked.")
        else:
            if not sys.stdout.isatty():
                raise AccountError("interactive_terminal_required", 422)
            print(store.issue_proof(getattr(args, "mode", None), baseline=getattr(args, "previous", None)))
        return 0
    except AccountError as error:
        print(f"Account operation failed ({error.code}).", file=sys.stderr)
        if error.code == "configuration_continuity_unavailable":
            print("Keep VaultBridge stopped. Restore a database that matches the trusted continuity record, "
                  "then retry recovery.", file=sys.stderr)
    except (SpaceError, ValueError, OSError, EOFError, KeyboardInterrupt, getpass.GetPassWarning):
        print("Account operation could not be completed.", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
