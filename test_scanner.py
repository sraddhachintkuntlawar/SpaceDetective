import unittest

from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event

from scanner import (
    scan_folder,
    format_size,
    ScanCancelled
)


class TestScanner(unittest.TestCase):

    def test_format_size(self):

        self.assertEqual(
            format_size(1024),
            "1.00 KiB"
        )

    def test_empty_folder(self):

        with TemporaryDirectory() as folder:

            result = scan_folder(folder)

            self.assertEqual(result["file_count"], 0)
            self.assertEqual(result["total_size"], 0)
            self.assertEqual(result["duplicate_count"], 0)

    def test_file_scanning(self):

        with TemporaryDirectory() as folder:

            path = Path(folder)

            (path / "sample.txt").write_bytes(b"Hello")

            result = scan_folder(folder)

            self.assertEqual(result["file_count"], 1)
            self.assertEqual(result["total_size"], 5)

    def test_duplicate_detection(self):

        with TemporaryDirectory() as folder:

            path = Path(folder)

            (path / "first.txt").write_bytes(b"Hello")
            (path / "copy.txt").write_bytes(b"Hello")
            (path / "different.txt").write_bytes(b"World")

            result = scan_folder(folder)

            self.assertEqual(result["file_count"], 3)
            self.assertEqual(result["duplicate_count"], 1)

            self.assertEqual(
                len(result["duplicate_groups"]), 1
            )

    def test_symbolic_link(self):

        with TemporaryDirectory() as folder:

            path = Path(folder)

            original = path / "original.txt"

            original.write_bytes(b"Hello")

            (path / "linked.txt").symlink_to(original)

            result = scan_folder(folder)

            self.assertEqual(result["file_count"], 1)

    def test_cancellation(self):

        with TemporaryDirectory() as folder:

            path = Path(folder)
            cancel_event = Event()

            for index in range(101):

                (path / f"file_{index}.txt").write_bytes(
                    b"Sample"
                )

            def progress(stage, count):

                if stage == "Scanning files" and count >= 100:
                    cancel_event.set()

            with self.assertRaises(ScanCancelled):

                scan_folder(
                    folder,
                    cancel_event=cancel_event,
                    progress=progress
                )


if __name__ == "__main__":

    unittest.main()