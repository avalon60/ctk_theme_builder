"""Regression tests for theme import and export dialogue directories."""

# Author: Clive Bostock
# Date: 18-Dec-2026
# Description: Verify dialogue directory defaults and theme transfer state.

import ntpath
from pathlib import Path, PureWindowsPath
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from ctk_tb.view import export_import as view


def _check_directories(monkeypatch, expected, session_directory=None):
    """Check the export chooser input and import callback result."""
    export_state = SimpleNamespace(
        download_directory=session_directory, btn_export=Mock()
    )
    chooser = Mock(return_value="")
    monkeypatch.setattr(view.filedialog, "askdirectory", chooser)
    view.Exporter.get_export_directory(export_state, "Theme")
    chooser.assert_called_once_with(initialdir=expected)
    assert export_state.download_directory == expected
    export_state.btn_export.configure.assert_called_once_with(state=view.ctk.NORMAL)

    import_state = SimpleNamespace(import_directory=session_directory)
    assert view.Importer.default_import_directory(import_state) == expected
    assert import_state.download_directory == expected


@pytest.mark.parametrize("userprofile", [r'C:\Profiles\Test', None])
def test_windows_defaults_use_profile_drive(monkeypatch, userprofile):
    """Use the profile drive with and without USERPROFILE."""
    working_directory = PureWindowsPath(r'D:\Work')
    monkeypatch.setenv("HOMEDRIVE", "C:")
    if userprofile is None:
        monkeypatch.delenv("USERPROFILE", raising=False)
        monkeypatch.setenv("HOMEPATH", r'\Profiles\Test')
    else:
        monkeypatch.setenv("USERPROFILE", userprofile)
        monkeypatch.setenv("HOMEPATH", r'\Missing')
    expected_home = PureWindowsPath(r'C:\Profiles\Test')

    class WindowsHomePath(PureWindowsPath):
        """Model directory availability on a separate Windows drive."""

        def is_dir(self) -> bool:
            """Report whether the simulated profile directory exists."""
            return self in {expected_home, expected_home / "Downloads"}

    def windows_home():
        resolved = WindowsHomePath(ntpath.expanduser("~"))
        assert resolved.drive != working_directory.drive
        return resolved

    monkeypatch.setattr(Path, "home", windows_home)
    _check_directories(monkeypatch, expected_home / "Downloads")


@pytest.mark.parametrize("downloads", ["directory", "missing", "file"])
def test_defaults_with_available_home(monkeypatch, tmp_path, downloads):
    """Use Downloads only when it is an available directory."""
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    candidate = tmp_path / "Downloads"
    if downloads == "directory":
        candidate.mkdir()
    elif downloads == "file":
        candidate.touch()
    _check_directories(monkeypatch, candidate if downloads == "directory" else tmp_path)


@pytest.mark.parametrize("home_kind", ["missing", "unresolved", "file", "inaccessible", "relative"])
def test_invalid_home_falls_back_to_root(monkeypatch, tmp_path, home_kind):
    """Use a native root path when the home cannot be used."""
    home = tmp_path / "home"
    if home_kind == "file":
        home.touch()
    elif home_kind == "inaccessible":
        home.mkdir()
    elif home_kind == "relative":
        monkeypatch.chdir(tmp_path)
        home.mkdir()
        home = Path("home")

    def get_home():
        if home_kind == "unresolved":
            raise RuntimeError("Home directory unavailable")
        return home

    root = Path("/")
    original_is_dir = Path.is_dir

    def check_directory(path):
        if path == home and home_kind == "inaccessible":
            raise PermissionError(path)
        if path == root / "Downloads":
            return False
        return original_is_dir(path)

    monkeypatch.setattr(Path, "home", get_home)
    monkeypatch.setattr(Path, "is_dir", check_directory)
    _check_directories(monkeypatch, root)


@pytest.mark.parametrize("session_kind", ["directory", "missing", "file", "inaccessible", None])
def test_saved_and_inaccessible_directories(monkeypatch, tmp_path, session_kind):
    """Keep valid choices and fall back to home when directory checks fail."""
    downloads = tmp_path / "Downloads"
    downloads.mkdir()
    saved = tmp_path / "saved"
    if session_kind in {"directory", "inaccessible"}:
        saved.mkdir()
    elif session_kind == "file":
        saved.touch()
    original_is_dir = Path.is_dir

    def check_directory(path):
        if path == downloads and session_kind is None:
            raise PermissionError(path)
        if path == saved and session_kind == "inaccessible":
            raise PermissionError(path)
        return original_is_dir(path)

    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    monkeypatch.setattr(Path, "is_dir", check_directory)
    expected = saved if session_kind == "directory" else tmp_path
    _check_directories(monkeypatch, expected, saved if session_kind else None)


def test_export_selection_and_copy(monkeypatch, tmp_path):
    """Remember the selected destination and preserve the source JSON bytes."""
    source = tmp_path / "source"
    source.mkdir()
    destination = tmp_path / "destination"
    destination.mkdir()
    source_bytes = b'{\n  "example": 1\n}\n'
    (source / "Example.json").write_bytes(source_bytes)
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    chooser = Mock(return_value=str(destination))
    monkeypatch.setattr(view.filedialog, "askdirectory", chooser)
    state = SimpleNamespace(
        download_directory=None,
        btn_export=Mock(),
        theme_pathname=source,
        tk_export_theme=Mock(),
        status_bar=Mock(),
    )
    state.tk_export_theme.get.return_value = "Example"

    view.Exporter.get_export_directory(state, "Example")
    chooser.assert_called_once_with(initialdir=tmp_path)
    assert state.download_directory == destination
    state.btn_export.configure.assert_called_once_with(state=view.ctk.NORMAL)
    view.Exporter.export_theme(state)
    assert (destination / "Example.json").read_bytes() == source_bytes


def test_import_selection_and_cancellation(monkeypatch, tmp_path):
    """Remember the selected file and keep its state when the chooser cancels."""
    downloads = tmp_path / "Downloads"
    downloads.mkdir()
    selected_folder = tmp_path / "selected"
    selected_folder.mkdir()
    selected_file = selected_folder / "Example.json"
    selected_file.write_text("{}", encoding="utf-8")
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    chooser = Mock(side_effect=["", str(selected_file), ""])
    monkeypatch.setattr(view.filedialog, "askopenfilename", chooser)
    state = SimpleNamespace(
        import_directory=None,
        theme_import_path=None,
        lbl_selected_theme_path=Mock(),
        btn_import=Mock(),
    )
    state.default_import_dir = view.Importer.default_import_directory(state)

    view.Importer.ask_theme_location(state)
    assert state.theme_import_path is None
    assert state.default_import_dir == downloads
    state.lbl_selected_theme_path.configure.assert_not_called()
    state.btn_import.configure.assert_not_called()

    view.Importer.ask_theme_location(state)
    view.Importer.ask_theme_location(state)
    assert state.theme_import_path == selected_file
    assert state.default_import_dir == selected_folder
    assert [call.kwargs["initialdir"] for call in chooser.call_args_list] == [
        downloads, downloads, selected_folder
    ]
    state.lbl_selected_theme_path.configure.assert_called_once_with(text=str(selected_file))
    state.btn_import.configure.assert_called_once_with(state=view.ctk.NORMAL)
