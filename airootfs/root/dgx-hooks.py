"""Stage the live ISO's Limine helpers before Archinstall runs commands in the target."""

import shutil
from pathlib import Path

__archinstall__version__ = 4.5


class Plugin:
    def on_install(self, installation):
        source = Path(__file__).with_name("limine-hooks")
        target = installation.target / "root/limine-hooks"
        target.mkdir(parents=True, exist_ok=True)
        for name in ("install-limine.sh", "limine-mkconfig", "90-limine.hook"):
            shutil.copy2(source / name, target / name)
