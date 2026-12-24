from threading import Event

from PySide6.QtCore import QThread, Signal, Slot, QObject, Qt

from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QVBoxLayout,
    QLabel,
    QPushButton,
    QProgressBar
)

from scanner import scan_folder, format_size, ScanCancelled


class ScanWorker(QThread):

    completed = Signal(object)
    cancelled = Signal()
    failed = Signal(str)
    progress = Signal(str, int)

    def __init__(self, folder, parent=None):

        super().__init__(parent)

        self.folder = folder
        self.cancel_event = Event()

    def run(self):

        try:

            results = scan_folder(
                self.folder,
                cancel_event=self.cancel_event,
                progress=self.progress.emit
            )

            if self.cancel_event.is_set():
                self.cancelled.emit()

            else:
                self.completed.emit(results)

        except ScanCancelled:

            self.cancelled.emit()

        except Exception as error:

            self.failed.emit(str(error))

    def cancel(self):

        self.cancel_event.set()


class ScanDialog(QDialog):

    def __init__(self, parent):

        super().__init__(parent)

        self.allow_close = False

        self.setWindowTitle("Scanning Storage")
        self.setFixedSize(420, 220)

        self.setWindowModality(
            Qt.WindowModality.WindowModal
        )

        self.setStyleSheet("""
            QDialog {
                background-color: #DCEEFF;
            }

            QLabel {
                color: #345F8C;
                background: transparent;
            }

            QPushButton {
                background-color: #EAF5FF;
                border: 1px solid white;
                border-radius: 15px;
                color: #345F8C;
                padding: 12px;
            }

            QPushButton:hover {
                background-color: #BDD9F5;
            }

            QProgressBar {
                background-color: #F0F8FF;
                border: 1px solid white;
                border-radius: 9px;
            }

            QProgressBar::chunk {
                background-color: #75ACE2;
                border-radius: 9px;
            }
        """)

        heading = QLabel("Scanning Storage")

        heading.setStyleSheet("""
            font-size: 22px;
            font-weight: bold;
        """)

        self.status = QLabel("Preparing scan...")
        self.status.setWordWrap(True)

        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 0)
        self.progress_bar.setTextVisible(False)
        self.progress_bar.setFixedHeight(18)

        self.cancel_button = QPushButton("Cancel Scan")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(25, 25, 25, 25)
        layout.setSpacing(18)

        layout.addWidget(heading)
        layout.addWidget(self.status)
        layout.addWidget(self.progress_bar)
        layout.addWidget(self.cancel_button)

    def reject(self):

        if self.allow_close:
            super().reject()

        else:
            self.cancel_button.click()

    def closeEvent(self, event):

        if self.allow_close:
            event.accept()

        else:
            self.cancel_button.click()
            event.ignore()


class ScanController(QObject):

    def __init__(self, dashboard, folder):

        super().__init__(dashboard)

        self.dashboard = dashboard
        self.folder = folder

        self.previous_label = (
            dashboard.folder_label.text()
        )

        self.dialog = ScanDialog(dashboard)
        self.worker = ScanWorker(folder, self)

        self.worker.progress.connect(
            self.update_progress
        )

        self.worker.completed.connect(
            self.show_results
        )

        self.worker.cancelled.connect(
            self.scan_cancelled
        )

        self.worker.failed.connect(
            self.scan_failed
        )

        self.worker.finished.connect(
            self.finish
        )

        self.dialog.cancel_button.clicked.connect(
            self.cancel
        )

        QApplication.instance().aboutToQuit.connect(
            self.shutdown
        )

    def start(self):

        self.dashboard.scan_button.setEnabled(False)

        self.dialog.show()
        self.worker.start()

    @Slot(str, int)
    def update_progress(self, stage, count):

        if not self.worker.cancel_event.is_set():

            self.dialog.status.setText(
                f"{stage}: {count:,}"
            )

    @Slot()
    def cancel(self):

        self.worker.cancel()

        self.dialog.status.setText(
            "Cancelling safely..."
        )

        self.dialog.cancel_button.setEnabled(False)

    @Slot(object)
    def show_results(self, results):

        if self.worker.cancel_event.is_set():
            self.scan_cancelled()
            return

        dashboard = self.dashboard

        dashboard.file_records = results["files"]

        dashboard.duplicate_groups = (
            results["duplicate_groups"]
        )

        dashboard.files_value.setText(
            str(results["file_count"])
        )

        dashboard.storage_value.setText(
            format_size(results["total_size"])
        )

        dashboard.duplicates_value.setText(
            str(results["duplicate_count"])
        )

        dashboard.folder_label.setText(self.folder)

        if results["scan_errors"] > 0:

            dashboard.folder_label.setText(
                f"{self.folder} | "
                f"{results['scan_errors']} scan errors"
            )

        dashboard.refresh_chart()
        dashboard.refresh_tables()

    @Slot()
    def scan_cancelled(self):

        self.dashboard.folder_label.setText(
            f"{self.previous_label} | Scan cancelled"
        )

    @Slot(str)
    def scan_failed(self, error):

        self.dashboard.folder_label.setText(
            f"{self.previous_label} | Scan failed: {error}"
        )

    @Slot()
    def finish(self):

        self.dialog.allow_close = True
        self.dialog.accept()

        self.dashboard.scan_button.setEnabled(True)
        self.dashboard.scan_controller = None

        self.dialog.deleteLater()
        self.worker.deleteLater()
        self.deleteLater()

    @Slot()
    def shutdown(self):

        if self.worker.isRunning():

            self.worker.cancel()
            self.worker.wait()


def start_scan(dashboard, folder):

    if getattr(dashboard, "scan_controller", None):
        return

    controller = ScanController(dashboard, folder)

    dashboard.scan_controller = controller

    controller.start()