# RAID Performance & Disk I/O Analyzer

A Python-based desktop application for analyzing RAID performance, calculating disk I/O metrics, simulating storage operations, and comparing different RAID configurations.

## Overview

This project provides a graphical tool to explore RAID configurations and evaluate their performance through calculations and simulations.

It helps analyze storage performance metrics, simulate disk operations, handle disk failures, and generate detailed reports.

## Features

- **RAID Performance Calculations:** Calculate IOPS, rotational latency, service time, disk load, and usable storage capacity.
- **RAID Simulation:** Simulate read and write operations across virtual disks.
- **RAID Comparison:** Compare performance across multiple RAID configurations.
- **Disk Failure & Rebuild:** Simulate disk failures and rebuild operations for supported RAID levels.
- **Data Visualization:** Generate graphs for RAID performance, execution time, and storage capacity.
- **Report Generation:** Export simulation results, CSV reports, configuration files, and summary reports.
- **Graphical Interface:** Interactive desktop GUI built with Tkinter.

## Supported RAID Levels

- RAID 0
- RAID 1
- RAID 5
- RAID 6
- RAID 10

## Technologies Used

- Python 3.8+
- Tkinter
- NumPy
- Pandas
- Matplotlib
- Multithreading

## Project Structure

```text
RAID-Performance-Disk-IO-Analyzer/
│
├── data/
│   ├── sample_dataset.csv
│   └── sample_log.txt
│
├── docs/
│   └── project_documentation.pdf
│
├── modules/
│   ├── data_analysis.py
│   ├── raid_calculations.py
│   ├── raid_simulation.py
│   └── visualization.py
│
├── reports/
│   └── sample_run/
│
├── requirements.txt
├── run.py
├── tests.py
└── README.md
```

## Installation & Setup

1. Clone the repository:

```bash
git clone https://github.com/mohamed-osama77/RAID-Performance-Disk-IO-Analyzer.git
```

2. Navigate to the project directory:

```bash
cd RAID-Performance-Disk-IO-Analyzer
```

3. Install the required dependencies:

```bash
pip install -r requirements.txt
```

4. Run the application:

```bash
python run.py
```

## How to Use

1. Load a CSV or TXT file using **Load File**, or select a folder using **Load Folder**.
2. Configure disk parameters and select a RAID level.
3. Click **Run Calculation** to calculate storage performance metrics.
4. Use **Run Simulation** to simulate the selected RAID configuration.
5. Select **Compare All RAID** to compare supported RAID levels.
6. Use **Fail + Rebuild** to simulate disk failure and recovery for supported RAID levels (not RAID 0).
7. Export results using **Export Report**.

## Testing

Run the test suite using:

```bash
python tests.py
```

The tests cover RAID calculations, data distribution, rebuild operations, and thread handling.

## Output & Reports

Generated reports are saved in the `reports/` directory and include:

- RAID performance results (CSV).
- Simulation summaries (TXT).
- Configuration files (JSON).
- Performance and capacity visualization plots (PNG).

## Author

**Mohamed Osama**

GitHub: [mohamed-osama77](https://github.com/mohamed-osama77)
