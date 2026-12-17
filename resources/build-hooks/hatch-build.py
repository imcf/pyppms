"""Hatch build hook substituting the VCS-derived version into source files.

Replacements are done on temporary copies that are force-included into the
build artifacts, the files in the source tree are never modified.
"""

import re
import tempfile
from pathlib import Path

from hatchling.builders.hooks.plugin.interface import BuildHookInterface


class VersionSubstitutionHook(BuildHookInterface):
    """Substitute the project version using the configured regex patterns."""

    PLUGIN_NAME = "custom"

    def initialize(self, version, build_data):
        """Create substituted copies of the configured files."""
        # sdists keep the sources as-is, the wheel built from them gets substituted
        # editable installs must keep using the (unmodified) source tree
        if self.target_name != "wheel" or version != "standard":
            return
        tmp = Path(tempfile.mkdtemp(prefix="pyppms-build-"))
        self._tmp = tmp
        for idx, item in enumerate(self.config["substitutions"]):
            src = Path(self.root) / item["path"]
            pattern = re.compile(item["pattern"])
            text = src.read_text(encoding="utf-8")
            text, count = pattern.subn(
                lambda m: m.group(1) + self.metadata.version + m.group(2), text
            )
            if count == 0:
                raise RuntimeError(f"Pattern {item['pattern']} not found in {src}!")
            dst = tmp / str(idx) / src.name
            dst.parent.mkdir()
            dst.write_text(text, encoding="utf-8")
            build_data["force_include"][str(dst)] = item["path"].removeprefix("src/")

    def finalize(self, version, build_data, artifact_path):
        """Remove the temporary files."""
        import shutil

        tmp = getattr(self, "_tmp", None)
        if tmp:
            shutil.rmtree(tmp, ignore_errors=True)
