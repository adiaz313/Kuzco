"""Kuzco version metadata derived from the authoritative project file."""
from pathlib import Path
import re
import tomllib


PROJECT_METADATA = Path(__file__).resolve().with_name("pyproject.toml")
PRODUCT_NAME = "Kuzco"


def project_version(path=None):
    """Return the PEP 440 project version without initializing Kuzco runtime."""
    source = Path(path) if path is not None else PROJECT_METADATA
    value = tomllib.loads(source.read_text(encoding="utf-8"))["project"]["version"]
    if not isinstance(value, str) or not re.fullmatch(
            r"[0-9]+(?:\.[0-9]+){2}(?:\.(?:dev|post)[0-9]+)?", value):
        raise ValueError("Invalid Kuzco project version")
    return value


def cli_version():
    return f"{PRODUCT_NAME} {project_version()}"


def native_bundle_versions():
    """Exact Kuzco identity plus Apple's numeric display/build representation."""
    version = project_version()
    numeric = version.split(".dev", 1)[0].split(".post", 1)[0]
    return {"KuzcoVersion": version, "CFBundleShortVersionString": numeric,
            "CFBundleVersion": numeric}
