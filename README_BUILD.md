# Build EXE (Windows)

## Prereqs
- Windows
- Python 3.10+ installed and on PATH

## Build
From PowerShell in this folder:

```powershell
.\build_exe.ps1
```

## Output
- `dist\WiFiStressLogAnalyzer\WiFiStressLogAnalyzer.exe`

## Notes
- This app loads `technexion_logo.svg` and `wifi_stress.svg` from the same folder as the exe. The PyInstaller spec includes them as bundled data.
- If you want a single-file exe, we can switch the spec to `--onefile`, but PyQt apps typically start faster/more reliably with one-folder builds.

## Add App Icon
- Put a Windows icon file named `app.ico` in this folder (same level as the `.spec`).
- Re-run the build; the spec will automatically use it.
