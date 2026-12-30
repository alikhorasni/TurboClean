"""Input and output path safety checks for untrusted data."""

from __future__ import annotations

from pathlib import Path

from .exceptions import TurboCleanError

DEFAULT_MAX_FILE_BYTES = 50 * 1024**3  # 50 GiB soft cap (configurable)
DEFAULT_MAX_COLUMNS = 10_000
DEFAULT_MAX_ESTIMATED_ROWS = 500_000_000


class InputRejectedError(TurboCleanError):
    """Raised when an input fails security or size policy."""


def resolve_output_path(
    destination: str | Path,
    *,
    restrict_to_cwd: bool = False,
    cwd: Path | None = None,
) -> Path:
    """Resolve an output path; rejects explicit ``..`` segments (path traversal)."""
    raw = Path(destination)
    if any(part == ".." for part in raw.parts):
        raise InputRejectedError(f"Path traversal is not allowed in destination: {destination}")

    dest = raw.resolve()

    if restrict_to_cwd:
        base = (cwd or Path.cwd()).resolve()
        try:
            dest.relative_to(base)
        except ValueError as exc:
            raise InputRejectedError(
                f"Output path must stay under the working directory ({base}). Got: {dest}"
            ) from exc

    return dest


def ensure_readable_file(path: str | Path, *, max_bytes: int = DEFAULT_MAX_FILE_BYTES) -> Path:
    """Ensure path exists, is a file, and is within size limits."""
    p = Path(path).resolve()
    if not p.is_file():
        raise InputRejectedError(f"Input is not a regular file: {p}")

    size = p.stat().st_size
    if size > max_bytes:
        raise InputRejectedError(
            f"Input file exceeds maximum allowed size ({max_bytes} bytes): {size} bytes"
        )
    return p


def ensure_column_count(columns: list[str], *, max_columns: int = DEFAULT_MAX_COLUMNS) -> None:
    if len(columns) > max_columns:
        raise InputRejectedError(
            f"Too many columns ({len(columns)}); maximum allowed is {max_columns}"
        )


def ensure_estimated_rows(estimate: int, *, max_rows: int = DEFAULT_MAX_ESTIMATED_ROWS) -> None:
    if estimate > max_rows:
        raise InputRejectedError(
            f"Estimated row count ({estimate}) exceeds limit ({max_rows})"
        )


def gzip_ratio_warn(path: Path, *, max_ratio: float = 200.0) -> None:
    """Reject extreme compression ratios (gzip bomb heuristic)."""
    if path.suffix.lower() not in {".gz", ".gzip"}:
        return
    compressed = path.stat().st_size
    if compressed == 0:
        return
    import gzip

    with gzip.open(path, "rb") as f:
        sample = f.read(1024 * 1024)
    expanded = len(sample)
    if compressed > 0 and expanded / compressed > max_ratio and expanded >= 1024 * 1024:
        raise InputRejectedError(
            "Compressed input expands suspiciously (possible gzip bomb); rejected"
        )
