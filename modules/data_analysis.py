"""Run history kept in a pandas DataFrame."""
import pandas as pd
COLUMNS = ["RunID", "RAID", "NumDisks", "BlockSizeKB", "TotalBlocks", "TotalTime_s", "IOPS_effective",
           "Throughput_MBps", "UsableCapacity_GB", "DiskLoad_IOPS", "WriteTime_s", "ReadTime_s"]

def append_run(df, run_info_dict):
    row = pd.DataFrame([run_info_dict], columns=COLUMNS)
    return row if df.empty else pd.concat([df, row], ignore_index=True)

def save_report_csv(df, path): df.to_csv(path, index=False)

def summary_statistics(df):
    cols = ["TotalTime_s", "IOPS_effective", "Throughput_MBps"]
    return df[cols].astype(float).agg(["mean", "std", "median", "min", "max"]).to_dict()
