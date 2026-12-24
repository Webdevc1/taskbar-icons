"""Creates Start menu shortcuts (with icons) for the five The_5_Seas apps.

Windows lets only you pin things to the taskbar, so this makes the shortcuts
and opens their folder: right-click each one > Pin to taskbar.
"""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent          # ...\The_5_Seas\taskbar-icons
ROOT = HERE.parent                              # ...\The_5_Seas
MENU = Path(os.environ["APPDATA"]) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "The 5 Seas"
CMD = os.environ.get("ComSpec", r"C:\Windows\System32\cmd.exe")
MINIMIZED = 7


def pythonw() -> str:
    exe = Path(sys.executable)
    w = exe.with_name("pythonw.exe")
    return str(w if w.exists() else exe)


APPS = [
    # name, target, arguments, working folder, icon, window style, taskbar ID (the app sets the same one)
    ("Alcom", CMD, '/c "run.bat"', ROOT / "alcom-mate", HERE / "alcom.ico", MINIMIZED, "The5Seas.Alcom"),
    ("Melvi", CMD, '/c "run.bat"', ROOT / "streaming-mate", HERE / "melvi.ico", MINIMIZED, "The5Seas.Melvi"),
    ("Claude Usage", pythonw(), f'"{ROOT / "claude-usage-widget" / "usage_widget.pyw"}"',
     ROOT / "claude-usage-widget", HERE / "usage.ico", 1, "The5Seas.ClaudeUsage"),
    ("Quick Launcher", CMD, '/c "run.bat"', ROOT / "launcher", HERE / "launcher.ico", MINIMIZED,
     "The5Seas.QuickLauncher"),
    ("Video Transcriber", CMD, '/c "app.bat"', ROOT / "video-transcriber", ROOT / "video-transcriber" / "app" / "app.ico",
     MINIMIZED, "The5Seas.VideoTranscriber"),
]

# Writes System.AppUserModel.ID onto a shortcut, so the running app stacks under its pinned icon.
AUMID_CS = r"""
using System;
using System.Runtime.InteropServices;
[StructLayout(LayoutKind.Sequential, Pack = 4)]
public struct PropKey { public Guid fmtid; public uint pid; }
[StructLayout(LayoutKind.Explicit, Size = 24)]
public struct PropVar { [FieldOffset(0)] public ushort vt; [FieldOffset(8)] public IntPtr p; }
[ComImport, Guid("886D8EEB-8CF2-4446-8D02-CDBA1DBDCF99"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
public interface IPropStore {
  [PreserveSig] int GetCount(out uint n);
  [PreserveSig] int GetAt(uint i, out PropKey k);
  [PreserveSig] int GetValue(ref PropKey k, out PropVar v);
  [PreserveSig] int SetValue(ref PropKey k, ref PropVar v);
  [PreserveSig] int Commit();
}
public static class FiveSeasAumid {
  [DllImport("shell32.dll", CharSet = CharSet.Unicode)]
  static extern int SHGetPropertyStoreFromParsingName(string path, IntPtr bc, int flags, ref Guid iid, out IPropStore store);
  public static void Set(string lnk, string id) {
    Guid iid = typeof(IPropStore).GUID;
    IPropStore st;
    int hr = SHGetPropertyStoreFromParsingName(lnk, IntPtr.Zero, 2, ref iid, out st);
    if (hr != 0) Marshal.ThrowExceptionForHR(hr);
    PropKey k = new PropKey(); k.fmtid = new Guid("9F4C2855-9F79-4B39-A8D0-E1D42DE1D5F3"); k.pid = 5;
    PropVar v = new PropVar(); v.vt = 31; v.p = Marshal.StringToCoTaskMemUni(id);
    try {
      hr = st.SetValue(ref k, ref v); if (hr != 0) Marshal.ThrowExceptionForHR(hr);
      hr = st.Commit(); if (hr != 0) Marshal.ThrowExceptionForHR(hr);
    } finally { Marshal.FreeCoTaskMem(v.p); Marshal.ReleaseComObject(st); }
  }
}
"""


def q(v) -> str:
    """A PowerShell single-quoted string."""
    return "'" + str(v).replace("'", "''") + "'"


def main():
    MENU.mkdir(parents=True, exist_ok=True)
    lines = ["$s = New-Object -ComObject WScript.Shell"]
    made = []
    ids = []
    for name, target, args, cwd, icon, style, app_id in APPS:
        if not cwd.exists():
            print(f"  skipped {name}: {cwd} not found")
            continue
        lnk = MENU / f"{name}.lnk"
        lines += [
            f"$l = $s.CreateShortcut({q(lnk)})",
            f"$l.TargetPath = {q(target)}",
            f"$l.Arguments = {q(args)}",
            f"$l.WorkingDirectory = {q(cwd)}",
            f"$l.IconLocation = {q(str(icon) + ',0')}",
            f"$l.WindowStyle = {style}",
            f"$l.Description = {q(name)}",
            "$l.Save()",
        ]
        ids.append((lnk, app_id))
        made.append(name)
    lines.append("try {")
    lines.append("Add-Type -TypeDefinition @'" + AUMID_CS + "'@")
    lines += [f"[FiveSeasAumid]::Set({q(lnk)}, {q(app_id)})" for lnk, app_id in ids]
    lines.append("} catch { Write-Host ('  note: could not tag the shortcuts for taskbar grouping: ' + $_.Exception.Message) }")
    if "--dry-run" in sys.argv:
        print("\n".join(lines))
        return
    with tempfile.NamedTemporaryFile("w", suffix=".ps1", delete=False, encoding="utf-8-sig") as f:
        f.write("\n".join(lines))
        ps1 = f.name
    try:
        subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", ps1], check=True)
    finally:
        os.unlink(ps1)
    for name in made:
        print(f"  made Start menu shortcut: {name}")
    print("\nThe folder is opening now. For each icon: right-click > Pin to taskbar")
    print("(on Windows 11: right-click > Show more options > Pin to taskbar).")
    os.startfile(str(MENU))


if __name__ == "__main__":
    main()
