"""Build the unsigned owner candidate with the portable or installed Inno Setup 7 compiler."""

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]


def stage(directory):
    # Never glob the checkout into the installer. Only ship tracked application modules.
    modules = subprocess.check_output(["git", "ls-files", "-z", "app/*.py"], cwd=ROOT).decode().split("\0")
    payload = directory / "payload"
    for name in ("scripts/windows/setup.ps1", "scripts/windows/quick_setup.py", "scripts/windows/connect_client.py",
                 "scripts/windows/desktop_pipe.py", "scripts/windows/desktop.py", "scripts/windows/tray.py",
                 "requirements.txt", "LICENSE", "docs/WINDOWS.md", *filter(None, modules)):
        target = payload / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / name, target)

    with Image.open(ROOT / "app/ui/assets/vaultbridge-logo.webp") as logo:
        logo.save(directory / "VaultBridge.ico")
        shutil.copyfile(directory / "VaultBridge.ico", payload / "scripts/windows/VaultBridge.ico")
        logo.save(directory / "logo.png")
        banner = Image.new("RGBA", (984, 1884), "#e8f2f9")
        banner.alpha_composite(logo, ((banner.width - logo.width) // 2, (banner.height - logo.height) // 2))
        banner.save(directory / "welcome.png")
    return shutil.copyfile(ROOT / "scripts/windows/installer.iss", directory / "installer.iss")


def main():
    compiler = sys.argv[1] if len(sys.argv) > 1 else "ISCC.exe"
    output = ROOT / "dist/windows"
    output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as temporary:
        script = stage(Path(temporary))
        subprocess.run([compiler, "--no-ide-signtools", f"--output-dir={output}", script], check=True)


if __name__ == "__main__":
    main()
