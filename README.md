# Space Detective

### Intelligent Storage Analyzer for macOS

Space Detective is a Python-based desktop application designed
to help users understand what is consuming their computer's
storage.

It combines file system analysis, SHA-256 duplicate detection,
rule-based recommendations and interactive visualisations
within a custom pastel-blue, glass-inspired interface.

## Features

- Recursive folder scanning
- Human-readable file size calculations
- SHA-256 duplicate file detection
- Size-based filtering before hashing
- Large file identification
- Configurable large-file threshold
- File categorisation by extension
- Storage composition donut charts
- Searchable and sortable file tables
- Explainable cleanup recommendations
- Background scanning using multithreading
- Cooperative scan cancellation
- Persistent user preferences
- Automated backend tests

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Application logic |
| PySide6 | Desktop graphical interface |
| Matplotlib | Storage visualisation |
| hashlib | SHA-256 hashing |
| os and pathlib | File system operations |
| threading | Cancellation signalling |
| QThread | Background processing |
| unittest | Automated testing |
| Git | Version control |

## Application Architecture

```mermaid
flowchart TD
    A[PySide6 Dashboard] --> B[Background Worker]
    B --> C[Storage Scanner]
    C --> D[File Size Analysis]
    C --> E[Duplicate Detection]
    E --> F[SHA-256 Hashing]
    B --> G[Scan Results]
    G --> H[Storage Charts]
    G --> I[Searchable File Tables]
    G --> J[Cleanup Recommendations]
```

The application separates its graphical interface from its
scanning logic to improve maintainability and reusability.

## Project Structure

```text
SpaceDetective/
├── dashboard.py
├── scanner.py
├── worker.py
├── recommendations.py
├── file_table.py
├── test_scanner.py
├── requirements.txt
├── .gitignore
└── README.md
```

## Installation

### Requirements

- macOS
- Python 3.14
- Git

The application was developed and tested on an Apple Silicon
MacBook Air.

### Create a virtual environment

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### Install dependencies

```bash
python -m pip install -r requirements.txt
```

### Launch the application

```bash
python dashboard.py
```

## Usage

1. Open Space Detective.
2. Select a folder using the Scan Folder button.
3. Review the storage overview and composition chart.
4. Search and sort files using the All Files page.
5. Inspect duplicate candidates.
6. Review large files and cleanup recommendations.
7. Customise the file-size threshold in Settings.

## Duplicate Detection Algorithm

Space Detective uses a two-stage duplicate detection approach:

1. Group files according to their sizes.
2. Calculate SHA-256 hashes only for files sharing the same size.

Files with matching sizes and SHA-256 hashes are grouped as
potential duplicates.

Reading files in chunks reduces memory usage when processing
large files.

## Testing

Run the automated backend tests using:

```bash
python -m unittest discover -v
```

The test suite covers:

- File size conversion
- Empty folder handling
- File scanning
- Duplicate detection
- Symbolic link handling
- Cooperative scan cancellation

## Safety and Limitations

Space Detective is a read-only analysis application.

It does not automatically delete or modify files. Cleanup
recommendations are intended for manual review.

Reported storage values represent logical file sizes rather
than guaranteed recoverable disk space. Filesystem permissions,
hard links, APFS shared storage and files changing during a scan
can affect results.

Scanning runs in a background worker, but very large result sets
may still require time to process and display.

The interface uses translucent panels, gradients and soft
shadows to achieve a glass-inspired appearance.

## Learning Outcomes

This project demonstrates practical experience in:

- Python programming
- Object-oriented programming
- File system traversal
- Hashing algorithms
- Exception handling
- Multithreading
- Model-View architecture
- Data visualisation
- Automated testing
- Desktop UI development
- Version control

## Future Improvements

- Historical storage analysis
- Scan reports and CSV export
- More accurate disk allocation analysis
- Improved handling of hard links and shared file storage
- Packaging as a standalone macOS application

## Author

Developed by Sraddha as part of her computer science project
portfolio.