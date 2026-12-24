from PySide6.QtCore import (
    Qt,
    QAbstractTableModel,
    QModelIndex,
    QSortFilterProxyModel
)

from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLineEdit,
    QLabel,
    QTableView,
    QHeaderView,
    QAbstractItemView
)

from scanner import format_size


class FileModel(QAbstractTableModel):

    def __init__(self, headings):

        super().__init__()

        self.headings = headings
        self.rows = []

    def rowCount(self, parent=QModelIndex()):

        if parent.isValid():
            return 0

        return len(self.rows)

    def columnCount(self, parent=QModelIndex()):

        if parent.isValid():
            return 0

        return len(self.headings)

    def data(self, index, role=Qt.ItemDataRole.DisplayRole):

        if not index.isValid():
            return None

        value = self.rows[index.row()][index.column()]

        if role == Qt.ItemDataRole.DisplayRole:

            if self.headings[index.column()] == "Size":
                return format_size(value)

            if self.headings[index.column()] == "Group":
                return f"Group {value}"

            return str(value)

        if role == Qt.ItemDataRole.UserRole:
            return value

        if role == Qt.ItemDataRole.ToolTipRole:

            if self.headings[index.column()] == "Size":
                return f"{value:,} bytes"

            return str(value)

        return None

    def headerData(
        self,
        section,
        orientation,
        role=Qt.ItemDataRole.DisplayRole
    ):

        if (
            role == Qt.ItemDataRole.DisplayRole
            and orientation == Qt.Orientation.Horizontal
        ):

            return self.headings[section]

        return None

    def set_rows(self, rows):

        self.beginResetModel()
        self.rows = list(rows)
        self.endResetModel()


class FileTable(QWidget):

    def __init__(self, headings):

        super().__init__()

        self.model = FileModel(headings)

        self.proxy = QSortFilterProxyModel(self)

        self.proxy.setSourceModel(self.model)
        self.proxy.setFilterKeyColumn(-1)

        self.proxy.setFilterCaseSensitivity(
            Qt.CaseSensitivity.CaseInsensitive
        )

        self.proxy.setSortCaseSensitivity(
            Qt.CaseSensitivity.CaseInsensitive
        )

        self.proxy.setSortRole(
            Qt.ItemDataRole.UserRole
        )

        self.search = QLineEdit()

        self.search.setPlaceholderText("Search files...")
        self.search.setClearButtonEnabled(True)

        self.search.setStyleSheet("""
            QLineEdit {
                background-color: rgba(255,255,255,150);
                border: 1px solid white;
                border-radius: 15px;
                padding: 12px;
                color: #345F8C;
                font-size: 14px;
            }

            QLineEdit:focus {
                border: 1px solid #75ACE2;
            }
        """)

        self.count_label = QLabel("0 files")

        self.count_label.setStyleSheet("""
            color: #6486AB;
            font-size: 12px;
        """)

        self.table = QTableView()

        self.table.setModel(self.proxy)

        self.table.setSortingEnabled(True)
        self.table.setShowGrid(False)
        self.table.setAlternatingRowColors(True)

        self.table.verticalHeader().setVisible(False)

        self.table.setEditTriggers(
            QAbstractItemView.EditTrigger.NoEditTriggers
        )

        self.table.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows
        )

        self.table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.ResizeToContents
        )

        self.table.horizontalHeader().setSectionResizeMode(
            0, QHeaderView.ResizeMode.Stretch
        )

        self.table.setStyleSheet("""
            QTableView {
                background-color: rgba(255,255,255,65);
                border: none;
                border-radius: 12px;
                color: #345F8C;
                font-size: 13px;
                alternate-background-color: #E3EFFB;
                selection-background-color: #B9D6F5;
                selection-color: #345F8C;
            }

            QHeaderView::section {
                background-color: #D5E7FA;
                color: #345F8C;
                border: none;
                padding: 10px;
                font-weight: bold;
            }

            QTableView::item {
                padding: 6px;
            }
        """)

        self.search.textChanged.connect(
            self.filter_files
        )

        search_layout = QHBoxLayout()

        search_layout.addWidget(self.search, 1)
        search_layout.addWidget(self.count_label)

        layout = QVBoxLayout(self)

        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)

        layout.addLayout(search_layout)
        layout.addWidget(self.table, 1)

        if "Size" in headings:

            index = headings.index("Size")

            self.table.sortByColumn(
                index,
                Qt.SortOrder.DescendingOrder
            )

    def filter_files(self, text):

        self.proxy.setFilterFixedString(text)
        self.update_count()

    def update_count(self):

        visible = self.proxy.rowCount()
        total = self.model.rowCount()

        self.count_label.setText(
            f"{visible:,} / {total:,}"
        )

    def set_rows(self, rows):

        self.model.set_rows(rows)
        self.update_count()