"""
FuzzuTech — Python AI File Organizer
A beginner-friendly CustomTkinter GUI that sorts files into folders by type.

Install:
    pip install customtkinter

Run:
    python file_organizer.py

Safety:
- Choose a folder explicitly.
- Preview changes before organizing.
- Files are moved, not deleted.
- Use "Dry Run / Preview" first.
"""

import os
import shutil
import threading
from pathlib import Path
from datetime import datetime
import tkinter as tk
from tkinter import filedialog, messagebox

try:
    import customtkinter as ctk
except ImportError:
    raise SystemExit("Missing dependency. Install it with: pip install customtkinter")


APP_NAME = "FuzzuTech • Smart File Organizer"

FILE_CATEGORIES = {
    "Images": {".png", ".jpg", ".jpeg", ".gif", ".bmp", ".webp", ".svg", ".tiff", ".ico"},
    "Videos": {".mp4", ".mkv", ".mov", ".avi", ".webm", ".flv", ".wmv", ".m4v"},
    "Audio": {".mp3", ".wav", ".aac", ".flac", ".ogg", ".m4a", ".wma"},
    "Documents": {".pdf", ".doc", ".docx", ".txt", ".rtf", ".odt", ".md"},
    "Spreadsheets": {".xls", ".xlsx", ".csv", ".ods"},
    "Presentations": {".ppt", ".pptx", ".odp", ".key"},
    "Archives": {".zip", ".rar", ".7z", ".tar", ".gz", ".bz2"},
    "Code": {".py", ".js", ".ts", ".html", ".css", ".java", ".cpp", ".c", ".h",
             ".php", ".sql", ".dart", ".json", ".xml", ".yaml", ".yml", ".sh"},
    "Installers": {".exe", ".msi", ".apk", ".dmg", ".deb", ".rpm"},
}

def category_for(path: Path) -> str:
    ext = path.suffix.lower()
    for category, extensions in FILE_CATEGORIES.items():
        if ext in extensions:
            return category
    return "Others"

def unique_destination(folder: Path, filename: str) -> Path:
    target = folder / filename
    if not target.exists():
        return target
    stem, suffix = Path(filename).stem, Path(filename).suffix
    counter = 1
    while True:
        target = folder / f"{stem}_{counter}{suffix}"
        if not target.exists():
            return target
        counter += 1


class FileOrganizerApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")
        self.title(APP_NAME)
        self.geometry("900x650")
        self.minsize(760, 560)
        self.selected_folder = tk.StringVar(value="")
        self.status = tk.StringVar(value="Choose a folder, then preview the changes.")
        self._build_ui()

    def _build_ui(self):
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(3, weight=1)

        header = ctk.CTkFrame(self, corner_radius=18)
        header.grid(row=0, column=0, padx=20, pady=(20, 12), sticky="ew")
        ctk.CTkLabel(header, text="⚡ FUZZUTECH", font=ctk.CTkFont(size=14, weight="bold"),
                     text_color="#57B8FF").pack(anchor="w", padx=20, pady=(16, 0))
        ctk.CTkLabel(header, text="Smart File Organizer",
                     font=ctk.CTkFont(size=28, weight="bold")).pack(anchor="w", padx=20, pady=(4, 0))
        ctk.CTkLabel(header, text="Turn a messy folder into a clean workspace in seconds.",
                     font=ctk.CTkFont(size=13), text_color="#AAB6C5").pack(anchor="w", padx=20, pady=(4, 16))

        choose = ctk.CTkFrame(self, corner_radius=14)
        choose.grid(row=1, column=0, padx=20, pady=6, sticky="ew")
        choose.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(choose, text="FOLDER TO ORGANIZE", font=ctk.CTkFont(size=11, weight="bold"),
                     text_color="#AAB6C5").grid(row=0, column=0, padx=16, pady=(12, 2), sticky="w")
        self.folder_entry = ctk.CTkEntry(choose, textvariable=self.selected_folder,
                                         placeholder_text="Select a folder…", height=38)
        self.folder_entry.grid(row=1, column=0, padx=(16, 8), pady=(4, 14), sticky="ew")
        ctk.CTkButton(choose, text="Browse", width=100, height=38,
                      command=self.choose_folder).grid(row=1, column=1, padx=(0, 16), pady=(4, 14))

        actions = ctk.CTkFrame(self, fg_color="transparent")
        actions.grid(row=2, column=0, padx=20, pady=8, sticky="ew")
        ctk.CTkButton(actions, text="🔎  Dry Run / Preview", height=42,
                      fg_color="#245D91", hover_color="#1D4B75",
                      command=lambda: self.start_job(preview=True)).pack(side="left", padx=(0, 10))
        ctk.CTkButton(actions, text="⚡  Organize Files", height=42,
                      fg_color="#16845B", hover_color="#116A49",
                      command=lambda: self.start_job(preview=False)).pack(side="left")
        ctk.CTkButton(actions, text="Clear Log", height=42, width=100,
                      fg_color="#424B57", hover_color="#343B45",
                      command=self.clear_log).pack(side="right")

        panel = ctk.CTkFrame(self, corner_radius=14)
        panel.grid(row=3, column=0, padx=20, pady=(4, 10), sticky="nsew")
        panel.grid_columnconfigure(0, weight=1)
        panel.grid_rowconfigure(1, weight=1)
        ctk.CTkLabel(panel, text="ACTIVITY LOG", font=ctk.CTkFont(size=11, weight="bold"),
                     text_color="#AAB6C5").grid(row=0, column=0, padx=16, pady=(12, 4), sticky="w")
        self.log_box = ctk.CTkTextbox(panel, wrap="word", font=ctk.CTkFont(family="Consolas", size=12))
        self.log_box.grid(row=1, column=0, padx=12, pady=(4, 12), sticky="nsew")
        self.log("Welcome! Select a folder and click Dry Run / Preview first.")

        footer = ctk.CTkFrame(self, fg_color="transparent")
        footer.grid(row=4, column=0, padx=20, pady=(0, 16), sticky="ew")
        ctk.CTkLabel(footer, textvariable=self.status, text_color="#AAB6C5",
                     font=ctk.CTkFont(size=12)).pack(side="left")
        ctk.CTkLabel(footer, text="Files are moved, never deleted.",
                     text_color="#72D6A2", font=ctk.CTkFont(size=12, weight="bold")).pack(side="right")

    def choose_folder(self):
        folder = filedialog.askdirectory(title="Choose a folder to organize")
        if folder:
            self.selected_folder.set(folder)
            self.status.set("Folder selected. Preview before organizing.")
            self.log(f"\nSelected folder: {folder}")

    def log(self, message):
        self.log_box.insert("end", message + "\n")
        self.log_box.see("end")

    def clear_log(self):
        self.log_box.delete("1.0", "end")

    def start_job(self, preview: bool):
        folder_text = self.selected_folder.get().strip()
        if not folder_text or not Path(folder_text).is_dir():
            messagebox.showwarning("Choose a folder", "Please choose a valid folder first.")
            return
        folder = Path(folder_text).resolve()
        if not preview:
            confirm = messagebox.askyesno(
                "Confirm organization",
                f"Move files inside this folder into category subfolders?\n\n{folder}\n\n"
                "No files will be deleted. Existing names will be preserved where possible."
            )
            if not confirm:
                return
        threading.Thread(target=self.organize, args=(folder, preview), daemon=True).start()

    def organize(self, folder: Path, preview: bool):
        mode = "PREVIEW" if preview else "ORGANIZE"
        self.after(0, lambda: self.status.set(f"{mode} running…"))
        self.after(0, lambda: self.log(f"\n[{mode}] {datetime.now().strftime('%H:%M:%S')} — {folder}"))
        moved = 0
        skipped = 0
        errors = 0

        try:
            # Only examine files directly inside the selected folder.
            # Do not re-process files in destination category folders.
            entries = list(folder.iterdir())
            category_names = set(FILE_CATEGORIES.keys()) | {"Others"}
            for item in entries:
                if not item.is_file():
                    continue
                category = category_for(item)
                destination_folder = folder / category
                destination = unique_destination(destination_folder, item.name)
                line = f"{item.name}  →  {category}/{destination.name}"
                if preview:
                    self.after(0, lambda line=line: self.log("  " + line))
                    moved += 1
                    continue
                try:
                    destination_folder.mkdir(exist_ok=True)
                    shutil.move(str(item), str(destination))
                    self.after(0, lambda line=line: self.log("  ✓ " + line))
                    moved += 1
                except Exception as exc:
                    errors += 1
                    self.after(0, lambda name=item.name, err=str(exc): self.log(f"  ✗ {name}: {err}"))

            if moved == 0 and errors == 0:
                self.after(0, lambda: self.log("No files found directly inside this folder."))
            summary = f"{mode} complete — {moved} file(s) {'would be organized' if preview else 'organized'}, {errors} error(s)."
            self.after(0, lambda: self.log(summary))
            self.after(0, lambda: self.status.set(summary))
            if not preview:
                self.after(0, lambda: messagebox.showinfo("Finished", summary))
        except Exception as exc:
            self.after(0, lambda: self.log(f"Unexpected error: {exc}"))
            self.after(0, lambda: self.status.set("Something went wrong. Check the activity log."))


if __name__ == "__main__":
    app = FileOrganizerApp()
    app.mainloop()
