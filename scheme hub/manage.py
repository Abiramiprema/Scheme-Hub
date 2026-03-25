#!/usr/bin/env python
"""Django's command-line utility for administrative tasks."""
import os
import subprocess
import sys


def _maybe_reexec_in_venv() -> int | None:
    """If a local .venv exists, run this command with that interpreter.

    Uses subprocess instead of os.execv so paths with spaces (e.g. ``scheme hub``)
    work reliably on Windows.
    """
    root = os.path.dirname(os.path.abspath(__file__))
    venv_python = (
        os.path.join(root, '.venv', 'Scripts', 'python.exe')
        if sys.platform == 'win32'
        else os.path.join(root, '.venv', 'bin', 'python')
    )
    if not os.path.isfile(venv_python):
        return None
    here = os.path.normcase(os.path.abspath(sys.executable))
    there = os.path.normcase(os.path.abspath(venv_python))
    if here == there:
        return None
    manage_py = os.path.join(root, 'manage.py')
    cmd = [venv_python, manage_py, *sys.argv[1:]]
    return subprocess.call(cmd)


def main():
    """Run administrative tasks."""
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'schemehub.settings')
    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        raise ImportError(
            "Couldn't import Django. Are you sure it's installed and "
            "available on your PYTHONPATH environment variable? Did you "
            "forget to activate a virtual environment?"
        ) from exc
    execute_from_command_line(sys.argv)


if __name__ == '__main__':
    _code = _maybe_reexec_in_venv()
    if _code is not None:
        raise SystemExit(_code)
    main()
