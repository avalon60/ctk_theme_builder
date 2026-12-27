"""Theme import and export dialogues for CTk Theme Builder."""
# Author: Clive Bostock
# Date: 2026-12-18
# Description: Provide dialogues for importing and exporting themes.

import ctk_tb.model.ctk_theme_builder as mod
from ctk_tb.model.ctk_theme_builder import log_call
import customtkinter as ctk
import tkinter as tk
from CTkToolTip import *
import ctk_tb.utils.cbtk_kit as cbtk
import ctk_tb.model.preferences as pref
import ctk_tb.utils.loggerutl as log
from tkinter import filedialog
from pathlib import Path
from ctk_tb.view.view_utils import position_child_widget
import shutil
from CTkMessagebox import CTkMessagebox

APP_THEMES_DIR = mod.APP_THEMES_DIR
APP_IMAGES = mod.APP_IMAGES
DB_FILE_PATH = mod.DB_FILE_PATH


def _is_directory(path: Path) -> bool:
    """Return whether a directory is available."""
    try:
        return path.is_dir()
    except OSError:
        return False


def _resolve_home_directory() -> Path:
    """Return an available native home directory or the filesystem root."""
    try:
        home_dir = Path.home()
    except RuntimeError:
        return Path("/")

    if home_dir.is_absolute() and _is_directory(home_dir):
        return home_dir
    return Path("/")


class Exporter(ctk.CTkToplevel):
    """Choose a theme and export it to a directory."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.theme_pathname = pref.preference_setting(db_file_path=DB_FILE_PATH, scope='user_preference',
                                                      preference_name='theme_json_dir')
        self.enable_tooltips = pref.preference_setting(db_file_path=DB_FILE_PATH, scope='user_preference',
                                                       preference_name='enable_tooltips')

        self.open_when_merged = 0

        self.master = self.master
        self.title('Export Theme')
        self.geometry('400x150')

        self.rowconfigure(0, weight=1)
        self.rowconfigure(1, weight=0)
        self.columnconfigure(0, weight=1)
        self.download_directory = None

        frm_main = ctk.CTkFrame(master=self, corner_radius=10)
        frm_main.grid(column=0, row=0, sticky='nsew')
        frm_main.columnconfigure(0, weight=1)
        frm_main.rowconfigure(0, weight=1)

        frm_main = ctk.CTkFrame(master=self, corner_radius=10)
        frm_main.grid(column=0, row=0, sticky='nsew')
        frm_main.columnconfigure(0, weight=1)
        frm_main.rowconfigure(0, weight=1)

        frm_widgets = ctk.CTkFrame(master=frm_main, corner_radius=10)
        frm_widgets.grid(column=0, row=0, padx=5, pady=5, sticky='nsew')

        frm_buttons = ctk.CTkFrame(master=frm_main, corner_radius=0)
        frm_buttons.grid(column=0, row=1, padx=0, pady=(0, 0), sticky='ew')

        widget_start_row = 0

        lbl_export_theme = ctk.CTkLabel(master=frm_widgets, text='Theme', justify="right")
        lbl_export_theme.grid(row=widget_start_row, column=0, padx=15, pady=(20, 5), sticky='e')

        if self.enable_tooltips:
            lbl_export_theme_tooltip = CTkToolTip(lbl_export_theme,
                                                  wraplength=250,
                                                  justify="left",
                                                  border_width=1,
                                                  padding=(10, 10),
                                                  corner_radius=6,
                                                  message="Select the theme you wish to export.")

        self.tk_export_theme = ctk.StringVar()
        self.tk_export_theme.set("-- Select Theme --")
        self.opm_export_theme = ctk.CTkOptionMenu(master=frm_widgets,
                                                  variable=self.tk_export_theme,
                                                  command=self.get_export_directory,
                                                  values=mod.user_themes_list())
        self.opm_export_theme.grid(row=widget_start_row, column=1, padx=(0, 10), pady=(20, 5), sticky='w')

        widget_start_row += 1

        # Control buttons
        btn_close = ctk.CTkButton(master=frm_buttons, text='Close', command=self.close_dialog)
        btn_close.grid(row=0, column=0, padx=(15, 35), pady=5)

        self.btn_export = ctk.CTkButton(master=frm_buttons, text="Export", command=self.export_theme, state=ctk.DISABLED)
        self.btn_export.grid(row=0, column=1, padx=(120, 15), pady=5)

        self.status_bar = cbtk.CBtkStatusBar(master=self,
                                             status_text_life=30,
                                             use_grid=True)
        self.bind("<Configure>", self.status_bar.auto_size_status_bar)
        position_child_widget(parent_widget=self.master, child_widget=self, y_offset=0.2)
        # self.get_export_directory()
        self.geometry("425x200")
        self.grab_set()
        self.lift()
        self.bind('<Escape>', self.close_dialog)

    @log_call
    def close_dialog(self):
        log.log_debug(log_text='Theme merger dialogue cancelled', class_name='ThemeMerger', method_name='close_dialog')
        self.destroy()

    @log_call
    def export_theme(self):
        export_directory = self.download_directory

        theme = self.tk_export_theme.get() + ".json"
        export_theme_path = export_directory / theme

        shutil.copyfile(self.theme_pathname / theme, export_theme_path)
        self.status_bar.set_status_text(status_text=f"Theme exported: {export_theme_path}")

    @log_call
    def get_export_directory(self, event) -> None:
        """Choose an export directory and enable the Export button.

        Args:
            event: The theme selected in the option menu.
        """
        home_dir = _resolve_home_directory()
        download_dir = self.download_directory or home_dir / "Downloads"
        if not _is_directory(download_dir):
            download_dir = home_dir

        selected_directory = filedialog.askdirectory(initialdir=download_dir)
        self.btn_export.configure(state=ctk.NORMAL)
        self.download_directory = Path(selected_directory) if selected_directory else download_dir


class Importer(ctk.CTkToplevel):
    """Choose a theme file and import it into the theme repository."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.theme_json_dir = pref.preference_setting(db_file_path=DB_FILE_PATH, scope='user_preference',
                                                      preference_name='theme_json_dir')
        self.enable_tooltips = pref.preference_setting(db_file_path=DB_FILE_PATH, scope='user_preference',
                                                       preference_name='enable_tooltips')

        self.open_when_merged = 0

        self.master = self.master
        self.title('Import Theme')
        self.geometry('350x150')

        self.rowconfigure(0, weight=1)
        self.rowconfigure(1, weight=0)
        self.columnconfigure(0, weight=1)

        self.import_directory = None
        self.default_import_dir = self.default_import_directory()
        self.theme_import_path = None


        frm_main = ctk.CTkFrame(master=self, corner_radius=10)
        frm_main.grid(column=0, row=0, sticky='nsew')
        frm_main.columnconfigure(0, weight=1)
        frm_main.rowconfigure(0, weight=1)

        frm_main = ctk.CTkFrame(master=self, corner_radius=10)
        frm_main.grid(column=0, row=0, sticky='nsew')
        frm_main.columnconfigure(0, weight=1)
        frm_main.rowconfigure(0, weight=1)

        frm_widgets = ctk.CTkFrame(master=frm_main, corner_radius=10)
        frm_widgets.grid(column=0, row=0, padx=5, pady=5, sticky='nsew')

        frm_buttons = ctk.CTkFrame(master=frm_main, corner_radius=0)
        frm_buttons.grid(column=0, row=1, padx=0, pady=(0, 0), sticky='ew')

        widget_start_row = 0

        self.folder_image = cbtk.load_image(light_image=APP_IMAGES / 'folder.png', image_size=(20, 20))
        lbl_theme_pathname = ctk.CTkLabel(master=frm_widgets, text='Select theme', justify="right")
        lbl_theme_pathname.grid(row=widget_start_row, column=0, padx=5, pady=(15, 5), sticky='e')

        if self.enable_tooltips:
            lbl_theme_pathname_tooltip = CTkToolTip(lbl_theme_pathname,
                                                    border_width=1,
                                                    justify="left",
                                                    padding=(10, 10),
                                                    corner_radius=6,
                                                    message="Select a theme file to import.")

        btn_theme_pathname = ctk.CTkButton(master=frm_widgets,
                                           text='',
                                           width=30,
                                           height=30,
                                           fg_color='#748696',
                                           image=self.folder_image,
                                           command=self.ask_theme_location)
        btn_theme_pathname.grid(row=widget_start_row, column=1, pady=(10, 0), sticky='w')
        widget_start_row += 1

        if self.enable_tooltips:
            CTkToolTip(btn_theme_pathname,
                       wraplength=250,
                       justify="left",
                       border_width=1,
                       padding=(10, 10),
                       corner_radius=6,
                       message="Select the theme you wish to import.")

        self.lbl_selected_theme_path = ctk.CTkLabel(master=frm_widgets, text="", justify="left",
                                                    font=mod.REGULAR_TEXT)
        self.lbl_selected_theme_path.grid(row=widget_start_row, column=1, columnspan=5, padx=5, pady=5, sticky='w')



        widget_start_row += 1

        # Control buttons
        btn_close = ctk.CTkButton(master=frm_buttons, text='Close', command=self.close_dialog)
        btn_close.grid(row=0, column=0, padx=(15, 35), pady=5)

        self.btn_import = ctk.CTkButton(master=frm_buttons, text='Import', command=self.import_theme, state=ctk.DISABLED)
        self.btn_import.grid(row=0, column=1, padx=(15, 15), pady=5)

        self.status_bar = cbtk.CBtkStatusBar(master=self,
                                             status_text_life=30,
                                             use_grid=True)
        self.bind("<Configure>", self.status_bar.auto_size_status_bar)
        position_child_widget(parent_widget=self.master, child_widget=self, y_offset=0.2)

        self.geometry("325x200")
        self.grab_set()
        self.lift()
        self.bind('<Escape>', self.close_dialog)

    @log_call
    def close_dialog(self):
        log.log_debug(log_text='Theme merger dialogue cancelled', class_name='ThemeMerger', method_name='close_dialog')
        self.destroy()

    def ask_theme_location(self, event=None):
        # Set file types to only show JSON files
        filetypes = [("JSON Files", "*.json")]
        theme_file = filedialog.askopenfilename(initialdir=self.default_import_dir,
                                                title="Select a Theme File",
                                                filetypes=filetypes)
        if not theme_file:
            return

        self.default_import_dir = Path(theme_file).parent
        self.lbl_selected_theme_path.configure(text=theme_file)
        self.btn_import.configure(state=ctk.NORMAL)
        self.theme_import_path = Path(theme_file)

    @log_call
    def import_theme(self):

        theme = self.theme_import_path.name.rsplit('.', 1)[0]  # Remove file extension
        theme_json = self.theme_import_path.name

        target_file = self.theme_json_dir / theme_json
        print(f"target_file: {target_file}")
        if target_file.exists():
            confirm = CTkMessagebox(master=self,
                                    title='Confirm Action',
                                    message=f'A theme with that name already exists in your repository, and will be '
                                            f'overwritten. Are you sure you wish to proceed?',
                                    options=["Yes", "No"])
            response = confirm.get()
            if response == 'No':
                return

        shutil.copyfile(self.theme_import_path, self.theme_json_dir / theme_json)
        self.status_bar.set_status_text(status_text=f"Theme imported: {theme}")
        self.master.json_files = mod.user_themes_list()
        self.master.opm_theme.configure(values=self.master.json_files)

    @log_call
    def default_import_directory(self, event=None) -> Path:
        """Resolve the starting directory for the import file dialogue.

        Args:
            event: An optional Tk callback argument.

        Returns:
            The available session directory, Downloads directory or resolved home.
        """
        home_dir = _resolve_home_directory()
        download_dir = self.import_directory or home_dir / "Downloads"
        if not _is_directory(download_dir):
            download_dir = home_dir

        self.download_directory = download_dir
        return self.download_directory
