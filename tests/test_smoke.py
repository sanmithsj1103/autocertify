from autocertify import __version__
from autocertify.cli import main


def test_version_is_set():
    assert __version__


def test_cli_runs(capsys):
    assert main([]) == 0
    assert "AutoCertify" in capsys.readouterr().out
