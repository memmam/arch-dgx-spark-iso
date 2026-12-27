from shutil import copytree

__archinstall__version__ = 4.5


class Plugin:
    def on_install(self, installation):
        copytree("/root/limine-hooks", installation.target / "root/limine-hooks", dirs_exist_ok=True)
