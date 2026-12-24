import sys
import os

from PySide6.QtWidgets import (
    QApplication,
    QWidget,
    QLabel,
    QVBoxLayout,
    QHBoxLayout,
    QFrame,
    QPushButton,
    QFileDialog,
    QGraphicsDropShadowEffect,
    QStackedWidget,
    QButtonGroup,
    QSpinBox,
    QScrollArea
)

from PySide6.QtGui import QColor
from PySide6.QtCore import Qt, QSettings

from matplotlib.figure import Figure
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg

from scanner import format_size
from worker import start_scan
from recommendations import build_recommendations
from file_table import FileTable


CATEGORY_EXTENSIONS = {
    "Documents": [".pdf", ".docx", ".txt", ".pptx", ".xlsx"],
    "Images": [".jpg", ".jpeg", ".png", ".webp", ".heic"],
    "Videos": [".mp4", ".mov", ".avi", ".mkv"],
    "Audio": [".mp3", ".wav", ".m4a"],
    "Archives": [".zip", ".rar", ".tar", ".gz"],
    "Code": [".py", ".js", ".html", ".css", ".java", ".cpp"]
}


CATEGORY_COLORS = {
    "Documents": "#75ACE2",
    "Images": "#A5C8EF",
    "Videos": "#5F94CD",
    "Audio": "#B9E4F6",
    "Archives": "#8ABAD9",
    "Code": "#C2D9F5",
    "Other": "#DCEEFF"
}


def get_category(path):

    extension = os.path.splitext(path)[1].lower()

    for category, extensions in CATEGORY_EXTENSIONS.items():

        if extension in extensions:
            return category

    return "Other"


class Dashboard(QWidget):

    def __init__(self):

        super().__init__()

        self.file_records = []
        self.duplicate_groups = []
        self.scan_controller = None

        self.settings = QSettings(
            "SpaceDetective",
            "SpaceDetective"
        )

        self.setObjectName("dashboard")
        self.setWindowTitle("Space Detective")
        self.resize(1200, 800)
        self.setMinimumSize(950, 650)

        self.setStyleSheet("""
            QWidget#dashboard {
                background: qlineargradient(
                    x1:0, y1:0,
                    x2:1, y2:1,
                    stop:0 #F0F8FF,
                    stop:0.5 #C5DFF8,
                    stop:1 #9FC4ED
                );
            }

            QLabel {
                background: transparent;
                color: #345F8C;
            }

            QFrame#glass {
                background-color: rgba(255,255,255,120);
                border: 1px solid rgba(255,255,255,230);
                border-radius: 24px;
            }

            QFrame#recommendation {
                background-color: rgba(255,255,255,150);
                border: 1px solid white;
                border-radius: 18px;
            }

            QWidget#cleanupContent {
                background: transparent;
            }

            QPushButton {
                background-color: rgba(255,255,255,100);
                border: 1px solid white;
                border-radius: 14px;
                color: #345F8C;
                padding: 12px;
                font-size: 14px;
            }

            QPushButton:hover {
                background-color: #C4DBF6;
            }

            QPushButton:pressed {
                background-color: #91BCE8;
            }

            QPushButton:checked {
                background-color: #BCD8F5;
                font-weight: bold;
            }

            QPushButton:disabled {
                color: #8BA5BF;
                background-color: #DCE8F5;
            }

            QSpinBox {
                background-color: #EAF5FF;
                color: #345F8C;
                border: 1px solid white;
                border-radius: 10px;
                padding: 8px;
                font-size: 16px;
            }

            QScrollArea {
                background: transparent;
                border: none;
            }
        """)

        self.pages = QStackedWidget()

        self.page_names = [
            "Storage Overview",
            "All Files",
            "Duplicate Files",
            "Large Files",
            "Cleanup Opportunities",
            "Settings"
        ]

        self.heading = QLabel("Storage Overview")

        self.heading.setStyleSheet(
            "font-size: 32px; font-weight: bold;"
        )

        self.folder_label = QLabel("No folder selected")

        self.folder_label.setTextFormat(
            Qt.TextFormat.PlainText
        )

        self.folder_label.setWordWrap(True)

        self.folder_label.setStyleSheet(
            "color: #6486AB; font-size: 13px;"
        )

        self.scan_button = QPushButton("Scan Folder")

        self.scan_button.setFixedSize(150, 46)

        self.scan_button.clicked.connect(
            self.choose_folder
        )

        self.threshold = QSpinBox()

        self.threshold.setRange(1, 100000)

        self.threshold.setValue(
            self.settings.value(
                "large_file_threshold",
                100,
                type=int
            )
        )

        self.threshold.setSuffix(" MiB")

        self.create_overview_page()
        self.create_all_files_page()
        self.create_duplicates_page()
        self.create_large_files_page()
        self.create_cleanup_page()
        self.create_settings_page()

        self.threshold.valueChanged.connect(
            self.refresh_large_files
        )

        self.threshold.valueChanged.connect(
            self.refresh_cleanup
        )

        self.threshold.valueChanged.connect(
            self.save_settings
        )

        header = QHBoxLayout()

        header.addWidget(self.heading)
        header.addStretch()
        header.addWidget(self.scan_button)

        content = QVBoxLayout()
        content.setSpacing(20)

        content.addLayout(header)
        content.addWidget(self.folder_label)
        content.addWidget(self.pages, 1)

        layout = QHBoxLayout(self)

        layout.setContentsMargins(25, 25, 25, 25)
        layout.setSpacing(25)

        layout.addWidget(self.create_sidebar())
        layout.addLayout(content, 1)

        self.refresh_chart()


    def glass_panel(self):

        panel = QFrame()
        panel.setObjectName("glass")

        return panel


    def text_label(self, text, size=14, bold=False):

        label = QLabel(text)

        label.setTextFormat(
            Qt.TextFormat.PlainText
        )

        label.setWordWrap(True)

        weight = "bold" if bold else "normal"

        label.setStyleSheet(
            f"font-size: {size}px;"
            f"font-weight: {weight};"
        )

        return label


    def metric_card(self, title, value):

        card = self.glass_panel()

        shadow = QGraphicsDropShadowEffect(card)

        shadow.setBlurRadius(30)
        shadow.setOffset(0, 8)
        shadow.setColor(QColor(80, 130, 180, 45))

        card.setGraphicsEffect(shadow)

        title_label = self.text_label(title, 14)

        title_label.setStyleSheet(
            "font-size: 14px; color: #6486AB;"
        )

        value_label = self.text_label(
            value, 30, True
        )

        layout = QVBoxLayout(card)

        layout.setContentsMargins(
            24, 20, 24, 20
        )

        layout.addWidget(title_label)
        layout.addWidget(value_label)

        return card, value_label


    def create_sidebar(self):

        sidebar = self.glass_panel()

        sidebar.setFixedWidth(210)

        layout = QVBoxLayout(sidebar)

        layout.setContentsMargins(
            18, 25, 18, 25
        )

        layout.setSpacing(12)

        layout.addWidget(
            self.text_label(
                "Space Detective", 19, True
            )
        )

        layout.addSpacing(20)

        self.nav_group = QButtonGroup(self)

        self.nav_group.setExclusive(True)

        names = [
            "Overview",
            "All Files",
            "Duplicates",
            "Large Files",
            "Cleanup",
            "Settings"
        ]

        for index, name in enumerate(names):

            button = QPushButton(name)

            button.setCheckable(True)
            button.setMinimumHeight(45)

            button.setStyleSheet(
                "text-align: left; padding-left: 14px;"
            )

            self.nav_group.addButton(
                button, index
            )

            button.clicked.connect(
                lambda checked=False, i=index:
                self.switch_page(i)
            )

            layout.addWidget(button)

            if index == 0:
                button.setChecked(True)

        layout.addStretch()

        return sidebar


    def switch_page(self, index):

        self.pages.setCurrentIndex(index)

        self.heading.setText(
            self.page_names[index]
        )


    def create_overview_page(self):

        page = QWidget()

        layout = QVBoxLayout(page)

        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(20)

        files_card, self.files_value = self.metric_card(
            "Files Scanned", "0"
        )

        storage_card, self.storage_value = self.metric_card(
            "Total Storage", "0 B"
        )

        duplicates_card, self.duplicates_value = self.metric_card(
            "Duplicate Copies", "0"
        )

        cards = QHBoxLayout()
        cards.setSpacing(20)

        cards.addWidget(files_card)
        cards.addWidget(storage_card)
        cards.addWidget(duplicates_card)

        chart_panel = self.glass_panel()

        chart_layout = QVBoxLayout(chart_panel)

        chart_layout.setContentsMargins(
            20, 20, 20, 20
        )

        chart_layout.addWidget(
            self.text_label(
                "Storage Composition", 19, True
            )
        )

        self.figure = Figure(figsize=(4, 4))

        self.figure.patch.set_alpha(0)

        self.ax = self.figure.add_subplot(111)

        self.figure.subplots_adjust(
            left=0.05,
            right=0.95,
            top=0.95,
            bottom=0.05
        )

        self.canvas = FigureCanvasQTAgg(
            self.figure
        )

        self.canvas.setStyleSheet(
            "background: transparent;"
        )

        self.canvas.setMinimumHeight(240)

        self.chart_legend = QLabel(
            "No storage data"
        )

        self.chart_legend.setWordWrap(True)

        self.chart_legend.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        chart_layout.addWidget(self.canvas, 1)
        chart_layout.addWidget(self.chart_legend)

        largest_panel = self.glass_panel()

        largest_layout = QVBoxLayout(
            largest_panel
        )

        largest_layout.setContentsMargins(
            20, 20, 20, 20
        )

        largest_layout.addWidget(
            self.text_label(
                "Largest Files", 19, True
            )
        )

        self.largest_table = FileTable([
            "File Name", "Size"
        ])

        largest_layout.addWidget(
            self.largest_table
        )

        details = QHBoxLayout()
        details.setSpacing(20)

        details.addWidget(chart_panel, 1)
        details.addWidget(largest_panel, 1)

        layout.addLayout(cards)
        layout.addLayout(details, 1)

        self.pages.addWidget(page)


    def create_all_files_page(self):

        page = self.glass_panel()

        layout = QVBoxLayout(page)

        layout.setContentsMargins(
            20, 20, 20, 20
        )

        self.all_files_table = FileTable([
            "File Path",
            "Size",
            "Category"
        ])

        layout.addWidget(self.all_files_table)

        self.pages.addWidget(page)


    def create_duplicates_page(self):

        page = self.glass_panel()

        layout = QVBoxLayout(page)

        layout.setContentsMargins(
            20, 20, 20, 20
        )

        layout.addWidget(
            self.text_label(
                "Review matching files before removing anything."
            )
        )

        self.duplicates_table = FileTable([
            "File Path",
            "Size",
            "Group"
        ])

        layout.addWidget(self.duplicates_table)

        self.pages.addWidget(page)


    def create_large_files_page(self):

        page = self.glass_panel()

        layout = QVBoxLayout(page)

        layout.setContentsMargins(
            20, 20, 20, 20
        )

        self.large_description = self.text_label(
            "Files matching your size threshold."
        )

        self.large_table = FileTable([
            "File Path",
            "Size",
            "Category"
        ])

        layout.addWidget(self.large_description)
        layout.addWidget(self.large_table)

        self.pages.addWidget(page)


    def create_cleanup_page(self):

        page = self.glass_panel()

        layout = QVBoxLayout(page)

        layout.setContentsMargins(
            20, 20, 20, 20
        )

        self.cleanup_summary = self.text_label(
            "Scan a folder to discover cleanup opportunities.",
            18,
            True
        )

        self.cleanup_content = QWidget()

        self.cleanup_content.setObjectName(
            "cleanupContent"
        )

        self.cleanup_layout = QVBoxLayout(
            self.cleanup_content
        )

        self.cleanup_layout.setContentsMargins(
            0, 0, 0, 0
        )

        self.cleanup_layout.setSpacing(15)

        scroll = QScrollArea()

        scroll.setWidgetResizable(True)
        scroll.setWidget(self.cleanup_content)

        scroll.viewport().setStyleSheet(
            "background: transparent;"
        )

        layout.addWidget(self.cleanup_summary)
        layout.addWidget(scroll, 1)

        self.pages.addWidget(page)


    def create_settings_page(self):

        page = self.glass_panel()

        layout = QVBoxLayout(page)

        layout.setContentsMargins(
            25, 25, 25, 25
        )

        layout.setSpacing(15)

        layout.addWidget(
            self.text_label(
                "Large file threshold", 20, True
            )
        )

        layout.addWidget(
            self.text_label(
                "Files at or above this size appear "
                "in Large Files and Cleanup."
            )
        )

        self.threshold.setFixedWidth(180)

        layout.addWidget(self.threshold)

        layout.addWidget(
            self.text_label(
                "Settings are saved automatically.",
                12
            )
        )

        layout.addStretch()

        self.pages.addWidget(page)


    def save_settings(self, value):

        self.settings.setValue(
            "large_file_threshold",
            value
        )


    def refresh_chart(self):

        categories = {}

        for path, size in self.file_records:

            category = get_category(path)

            categories[category] = (
                categories.get(category, 0) + size
            )

        total = sum(categories.values())

        self.ax.clear()
        self.ax.set_axis_off()

        if total == 0:

            self.ax.pie(
                [1],
                colors=["#DCEEFF"],
                wedgeprops={"width": 0.28}
            )

            self.chart_legend.setText(
                "No storage data"
            )

        else:

            names = list(categories.keys())

            self.ax.pie(
                list(categories.values()),
                colors=[
                    CATEGORY_COLORS[name]
                    for name in names
                ],
                startangle=90,
                wedgeprops={
                    "width": 0.28,
                    "edgecolor": "white",
                    "linewidth": 2
                }
            )

            self.chart_legend.setText(
                " &nbsp; ".join(
                    f'<span style="color:{CATEGORY_COLORS[name]}">●</span> '
                    f'{name}: {format_size(categories[name])}'
                    for name in names
                )
            )

        self.ax.text(
            0, 0,
            format_size(total),
            ha="center",
            va="center",
            fontsize=18,
            color="#345F8C",
            fontweight="bold"
        )

        self.canvas.draw_idle()


    def refresh_cleanup(self, value=None):

        while self.cleanup_layout.count():

            item = self.cleanup_layout.takeAt(0)

            widget = item.widget()

            if widget is not None:
                widget.deleteLater()

        recommendations = build_recommendations(
            self.file_records,
            self.duplicate_groups,
            self.threshold.value()
        )

        count = len(recommendations)

        if count == 0:

            self.cleanup_summary.setText(
                "No obvious cleanup candidates found."
            )

        elif count > 100:

            self.cleanup_summary.setText(
                f"{count} review opportunities — "
                "showing the first 100"
            )

        else:

            self.cleanup_summary.setText(
                f"{count} review opportunities"
            )

        for recommendation in recommendations[:100]:

            card = QFrame()

            card.setObjectName("recommendation")

            layout = QVBoxLayout(card)

            layout.setContentsMargins(
                20, 16, 20, 16
            )

            layout.setSpacing(8)

            layout.addWidget(
                self.text_label(
                    recommendation["type"],
                    12,
                    True
                )
            )

            layout.addWidget(
                self.text_label(
                    recommendation["title"],
                    20,
                    True
                )
            )

            layout.addWidget(
                self.text_label(
                    recommendation["reason"],
                    14
                )
            )

            for path in recommendation["paths"][:5]:

                path_label = self.text_label(
                    path, 12
                )

                path_label.setStyleSheet(
                    "color: #6486AB; font-size: 12px;"
                )

                layout.addWidget(path_label)

            remaining = (
                len(recommendation["paths"]) - 5
            )

            if remaining > 0:

                layout.addWidget(
                    self.text_label(
                        f"+ {remaining} more files. "
                        "See Duplicates for all paths.",
                        12
                    )
                )

            self.cleanup_layout.addWidget(card)

        self.cleanup_layout.addStretch()


    def refresh_large_files(self, value=None):

        threshold = (
            self.threshold.value() * 1024 * 1024
        )

        large_files = sorted(
            [
                (path, size)
                for path, size in self.file_records
                if size >= threshold
            ],
            key=lambda item: item[1],
            reverse=True
        )

        rows = [
            (
                path,
                size,
                get_category(path)
            )
            for path, size in large_files
        ]

        self.large_table.set_rows(rows)

        self.large_description.setText(
            f"{len(rows)} files at or above "
            f"{self.threshold.value()} MiB"
        )


    def refresh_tables(self):

        all_rows = [
            (
                path,
                size,
                get_category(path)
            )
            for path, size in self.file_records
        ]

        self.all_files_table.set_rows(all_rows)

        largest = sorted(
            self.file_records,
            key=lambda item: item[1],
            reverse=True
        )[:10]

        largest_rows = [
            (
                os.path.basename(path),
                size
            )
            for path, size in largest
        ]

        self.largest_table.set_rows(
            largest_rows
        )

        file_sizes = dict(self.file_records)

        duplicate_rows = []

        for index, group in enumerate(
            self.duplicate_groups,
            start=1
        ):

            for path in group:

                duplicate_rows.append((
                    path,
                    file_sizes[path],
                    index
                ))

        self.duplicates_table.set_rows(
            duplicate_rows
        )

        self.refresh_large_files()
        self.refresh_cleanup()


    def choose_folder(self):

        if self.scan_controller is not None:
            return

        folder = QFileDialog.getExistingDirectory(
            self,
            "Choose a folder to scan"
        )

        if not folder:
            return

        start_scan(self, folder)


app = QApplication(sys.argv)

window = Dashboard()

window.show()

sys.exit(app.exec())