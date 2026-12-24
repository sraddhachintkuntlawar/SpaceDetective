import os
import hashlib
import stat


class ScanCancelled(Exception):
    pass


def check_cancelled(cancel_event):

    if cancel_event is not None:
        if cancel_event.is_set():
            raise ScanCancelled("Scan cancelled by user.")


def format_size(size):

    for unit in ["B", "KiB", "MiB", "GiB", "TiB"]:

        if size < 1024 or unit == "TiB":
            return f"{size:.2f} {unit}"

        size /= 1024


def calculate_hash(file_path, cancel_event=None):

    check_cancelled(cancel_event)

    sha256 = hashlib.sha256()

    with open(file_path, "rb") as file:

        while True:

            check_cancelled(cancel_event)

            chunk = file.read(65536)

            if not chunk:
                break

            sha256.update(chunk)

    return sha256.hexdigest()


def find_duplicates(
    file_records,
    cancel_event=None,
    progress=None,
    errors=None
):

    size_groups = {}
    duplicates = []
    hashed_count = 0

    for path, size in file_records:

        check_cancelled(cancel_event)

        size_groups.setdefault(size, []).append(path)

    for paths in size_groups.values():

        check_cancelled(cancel_event)

        if len(paths) < 2:
            continue

        hash_groups = {}

        for path in paths:

            check_cancelled(cancel_event)

            try:
                file_hash = calculate_hash(
                    path, cancel_event
                )

                hash_groups.setdefault(
                    file_hash, []
                ).append(path)

                hashed_count += 1

                if progress is not None:
                    if hashed_count % 100 == 0:
                        progress(
                            "Checking duplicates",
                            hashed_count
                        )

            except OSError as error:

                if errors is not None:
                    errors.append(error)

        for group in hash_groups.values():

            if len(group) > 1:
                duplicates.append(group)

    return duplicates


def scan_folder(
    folder,
    cancel_event=None,
    progress=None
):

    check_cancelled(cancel_event)

    file_records = []
    total_size = 0
    errors = []

    if progress is not None:
        progress("Scanning files", 0)

    for root, dirs, files in os.walk(
        folder, onerror=errors.append
    ):

        check_cancelled(cancel_event)

        for file in files:

            check_cancelled(cancel_event)

            file_path = os.path.join(root, file)

            try:

                file_info = os.stat(
                    file_path,
                    follow_symlinks=False
                )

                if not stat.S_ISREG(file_info.st_mode):
                    continue

                file_size = file_info.st_size

                file_records.append(
                    (file_path, file_size)
                )

                total_size += file_size

                if progress is not None:

                    if len(file_records) % 100 == 0:

                        progress(
                            "Scanning files",
                            len(file_records)
                        )

            except OSError as error:

                errors.append(error)

    check_cancelled(cancel_event)

    if progress is not None:
        progress("Checking duplicates", 0)

    duplicate_groups = find_duplicates(
        file_records,
        cancel_event,
        progress,
        errors
    )

    check_cancelled(cancel_event)

    duplicate_count = sum(
        len(group) - 1
        for group in duplicate_groups
    )

    if progress is not None:
        progress("Completed", len(file_records))

    return {
        "files": file_records,
        "file_count": len(file_records),
        "total_size": total_size,
        "duplicate_groups": duplicate_groups,
        "duplicate_count": duplicate_count,
        "scan_errors": len(errors)
    }