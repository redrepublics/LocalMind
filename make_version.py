from pathlib import Path

root = Path(__file__).resolve().parent
version_file = root / "VERSION.txt"
raw = version_file.read_text(encoding="utf-8").strip() if version_file.exists() else "0.0.0"
parts = raw.split(".")
if len(parts) != 3 or not all(part.isdigit() for part in parts):
    raise SystemExit(f"Некорректная версия в VERSION.txt: {raw!r}")
major, minor, patch = map(int, parts)
patch += 1
version = f"{major}.{minor}.{patch}"
version_file.write_text(version + "\n", encoding="utf-8")
(root / "version.txt").write_text(version + "\n", encoding="utf-8")
version_tuple = f"({major}, {minor}, {patch}, 0)"
version_info = f"""VSVersionInfo(
  ffi=FixedFileInfo(
    filevers={version_tuple}, prodvers={version_tuple},
    mask=0x3f, flags=0x0, OS=0x4, fileType=0x1,
    subtype=0x0, date=(0, 0)
  ),
  kids=[
    StringFileInfo([StringTable("040904B0", [
      StringStruct("CompanyName", "LocalMind"),
      StringStruct("FileDescription", "LocalMind - Local AI Assistant"),
      StringStruct("FileVersion", "{version}"),
      StringStruct("InternalName", "LocalMind"),
      StringStruct("OriginalFilename", "LocalMind.exe"),
      StringStruct("ProductName", "LocalMind"),
      StringStruct("ProductVersion", "{version}")
    ])]),
    VarFileInfo([VarStruct("Translation", [1033, 1200])])
  ]
)
"""
(root / "version_info.txt").write_text(version_info, encoding="utf-8")
print(f"Версия сборки: {version}")
