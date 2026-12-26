"""Read one bounded snapshot; only immutable bytes with exact pin are returned."""
import hashlib
import os
import stat

from django.core.exceptions import ValidationError

# Same compressed limit as the standard collector. No unbounded read or spool file.
MAX_COMPRESSED_BYTES = 50 * 1024 * 1024


def _fingerprint(info):
    return (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns)


def read_pinned_archive(path, expected_sha256):
    try:
        # Non-regular inputs are not accepted. The pin, not a path or OS
        # locking claim, is the authoritative check of the captured content.
        if not stat.S_ISREG(path.stat().st_mode):
            raise ValidationError("assembly_archive_not_regular")
        with path.open("rb") as source:
            before = os.fstat(source.fileno())
            if not stat.S_ISREG(before.st_mode):
                raise ValidationError("assembly_archive_not_regular")
            if before.st_size > MAX_COMPRESSED_BYTES:
                raise ValidationError("assembly_archive_compressed_limit")
            snapshot = source.read(MAX_COMPRESSED_BYTES + 1)
            after = os.fstat(source.fileno())
            if len(snapshot) > MAX_COMPRESSED_BYTES:
                raise ValidationError("assembly_archive_compressed_limit")
            if _fingerprint(before) != _fingerprint(after) or len(snapshot) != after.st_size:
                raise ValidationError("assembly_archive_changed_during_read")
    except OSError as exc:
        raise ValidationError("assembly_archive_read_failed") from exc
    if hashlib.sha256(snapshot).hexdigest() != expected_sha256:
        raise ValidationError("assembly_archive_not_pinned")
    return snapshot
