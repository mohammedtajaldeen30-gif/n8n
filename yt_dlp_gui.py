#!/usr/bin/env python3
"""Simple GUI downloader powered by yt-dlp.

Features:
- Download single videos or full playlists
- Select output directory
- Choose best quality or 1080p cap
- Live percentage + progress bar updates
"""

from __future__ import annotations

import queue
import re
import threading
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

import yt_dlp


def sanitize_filename(name: str) -> str:
    """Return a filesystem-safe folder/file name."""
    cleaned = re.sub(r"[\\/:*?\"<>|]", "_", name).strip()
    return cleaned or "playlist"


class YtDlpGui:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("yt-dlp Downloader")
        self.root.geometry("640x340")
        self.root.minsize(560, 300)

        self.events: queue.Queue[tuple[str, object]] = queue.Queue()
        self.download_thread: threading.Thread | None = None

        self.url_var = tk.StringVar()
        self.output_dir_var = tk.StringVar(value=str(Path.home() / "Downloads"))
        self.quality_var = tk.StringVar(value="best")
        self.percent_var = tk.StringVar(value="0%")
        self.status_var = tk.StringVar(value="جاهز")

        self._build_ui()
        self.root.after(100, self._process_events)

    def _build_ui(self) -> None:
        frame = ttk.Frame(self.root, padding=16)
        frame.pack(fill="both", expand=True)

        ttk.Label(frame, text="رابط الفيديو أو البلاي ليست:").pack(anchor="w")
        ttk.Entry(frame, textvariable=self.url_var).pack(fill="x", pady=(4, 12))

        out_row = ttk.Frame(frame)
        out_row.pack(fill="x", pady=(0, 12))

        ttk.Label(out_row, text="مكان الحفظ:").pack(side="left")
        ttk.Entry(out_row, textvariable=self.output_dir_var).pack(
            side="left", fill="x", expand=True, padx=8
        )
        ttk.Button(out_row, text="اختيار", command=self._choose_folder).pack(side="left")

        quality_box = ttk.LabelFrame(frame, text="الجودة", padding=10)
        quality_box.pack(fill="x", pady=(0, 12))

        ttk.Radiobutton(
            quality_box,
            text="Best Quality",
            value="best",
            variable=self.quality_var,
        ).pack(anchor="w")
        ttk.Radiobutton(
            quality_box,
            text="1080p",
            value="1080p",
            variable=self.quality_var,
        ).pack(anchor="w")

        ttk.Button(frame, text="بدء التحميل", command=self.start_download).pack(fill="x")

        ttk.Label(frame, textvariable=self.percent_var, font=("Arial", 11, "bold")).pack(
            pady=(16, 4)
        )
        self.progress = ttk.Progressbar(frame, orient="horizontal", mode="determinate")
        self.progress.pack(fill="x")
        ttk.Label(frame, textvariable=self.status_var).pack(anchor="w", pady=(8, 0))

    def _choose_folder(self) -> None:
        selected = filedialog.askdirectory(initialdir=self.output_dir_var.get())
        if selected:
            self.output_dir_var.set(selected)

    def start_download(self) -> None:
        if self.download_thread and self.download_thread.is_alive():
            messagebox.showinfo("Info", "يوجد تحميل جاري بالفعل")
            return

        url = self.url_var.get().strip()
        output_dir = self.output_dir_var.get().strip()

        if not url:
            messagebox.showerror("خطأ", "الرجاء إدخال رابط")
            return

        if not output_dir:
            messagebox.showerror("خطأ", "الرجاء اختيار مكان الحفظ")
            return

        self.progress["value"] = 0
        self.percent_var.set("0%")
        self.status_var.set("جاري التحضير...")

        self.download_thread = threading.Thread(
            target=self._download_worker,
            args=(url, output_dir, self.quality_var.get()),
            daemon=True,
        )
        self.download_thread.start()

    def _format_selector(self, quality: str) -> str:
        if quality == "1080p":
            return (
                "bestvideo[height<=1080]+bestaudio/"
                "best[height<=1080]/"
                "best"
            )
        return "bestvideo+bestaudio/best"

    def _download_worker(self, url: str, output_dir: str, quality: str) -> None:
        target_root = Path(output_dir).expanduser()
        target_root.mkdir(parents=True, exist_ok=True)

        try:
            info_opts = {"quiet": True, "skip_download": True, "extract_flat": "in_playlist"}
            with yt_dlp.YoutubeDL(info_opts) as ydl:
                info = ydl.extract_info(url, download=False)

            is_playlist = bool(info.get("entries"))
            title = sanitize_filename(info.get("title") or "playlist") if is_playlist else ""

            if is_playlist:
                target_dir = target_root / title
                target_dir.mkdir(parents=True, exist_ok=True)
                self.events.put(("status", f"تم إنشاء مجلد البلاي ليست: {target_dir}"))
            else:
                target_dir = target_root

            def hook(data: dict) -> None:
                status = data.get("status")
                if status == "downloading":
                    total = data.get("total_bytes") or data.get("total_bytes_estimate")
                    downloaded = data.get("downloaded_bytes", 0)
                    if total:
                        percent = max(0.0, min(100.0, (downloaded / total) * 100))
                        self.events.put(("progress", percent))
                    speed = data.get("_speed_str", "")
                    eta = data.get("_eta_str", "")
                    self.events.put(("status", f"جاري التحميل... {speed} ETA {eta}"))
                elif status == "finished":
                    self.events.put(("status", "اكتمل تنزيل ملف، جاري الدمج/المعالجة..."))

            ydl_opts = {
                "format": self._format_selector(quality),
                "outtmpl": str(target_dir / "%(title)s.%(ext)s"),
                "noplaylist": False,
                "merge_output_format": "mp4",
                "progress_hooks": [hook],
                "quiet": True,
                "no_warnings": True,
            }

            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                ydl.download([url])

            self.events.put(("progress", 100.0))
            self.events.put(("done", f"تم التحميل بنجاح داخل: {target_dir}"))
        except Exception as exc:  # noqa: BLE001
            self.events.put(("error", str(exc)))

    def _process_events(self) -> None:
        while True:
            try:
                event, value = self.events.get_nowait()
            except queue.Empty:
                break

            if event == "progress":
                percent = float(value)
                self.progress["value"] = percent
                self.percent_var.set(f"{percent:.1f}%")
            elif event == "status":
                self.status_var.set(str(value))
            elif event == "done":
                self.status_var.set(str(value))
                messagebox.showinfo("تم", str(value))
            elif event == "error":
                self.status_var.set("فشل التحميل")
                messagebox.showerror("خطأ", str(value))

        self.root.after(100, self._process_events)


def main() -> None:
    root = tk.Tk()
    app = YtDlpGui(root)
    root.mainloop()


if __name__ == "__main__":
    main()
