# Build Windows EXE + ZIP

This project includes a packager script to generate a Windows executable and a zip archive.

## 1) Install dependencies

```bash
python -m pip install -r requirements-exe.txt
```

## 2) Build

```bash
python build_windows_exe.py
```

## Output

After successful build, you will get:

- `dist/yt-dlp-downloader.exe`
- `dist/yt-dlp-downloader-windows.zip`

The zip contains a folder named `yt-dlp-downloader` with the `.exe` inside.

## Notes

- Building a Windows `.exe` must be done on Windows (or in a Windows-compatible CI environment).
- If `ffmpeg` is available on the target machine, merged outputs will be more reliable.
