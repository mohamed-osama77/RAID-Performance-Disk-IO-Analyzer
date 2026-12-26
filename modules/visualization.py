"""Matplotlib plots. Each accepts ax and/or save_path."""
from matplotlib.figure import Figure
from . import raid_calculations as rc

def _axes(ax): return ax if ax is not None else Figure(figsize=(5, 4)).subplots()
def _done(ax, save_path):
    if save_path: ax.figure.savefig(save_path, dpi=130, bbox_inches="tight")
    return ax.figure

def plot_raid_comparison(df, metric="TotalTime_s", ax=None, save_path=None):
    ax = _axes(ax)
    s = df.groupby("RAID")[metric].mean()
    ax.bar(s.index, s.values.astype(float), color="#2a7fb8"); ax.set_title(f"RAID vs {metric}")
    ax.tick_params(axis="x", labelsize=8)
    return _done(ax, save_path)

def plot_capacity_breakdown(num_disks, disk_size_gb, raid_level, ax=None, save_path=None):
    ax = _axes(ax)
    usable = rc.usable_capacity_gb(num_disks, disk_size_gb, raid_level)
    rest = num_disks * disk_size_gb - usable
    name = "Mirror" if raid_level in ("RAID 1", "RAID 10") else "Parity"
    parts = [(n, v) for n, v in (("Usable", usable), (name, rest)) if v > 0]
    ax.pie([v for _, v in parts], labels=[n for n, _ in parts], autopct="%1.0f%%")
    ax.set_title(f"Capacity: {raid_level}")
    return _done(ax, save_path)

def plot_time_vs_size(results_list, ax=None, save_path=None):
    ax = _axes(ax)
    for level in sorted({r["RAID"] for r in results_list}):
        pts = sorted((r["TotalBlocks"] * r["BlockSizeKB"] / 1024, r["TotalTime_s"])
                     for r in results_list if r["RAID"] == level)
        ax.plot(*zip(*pts), marker="o", label=level)
    ax.set_xlabel("Data size (MB)"); ax.set_ylabel("Time (s)"); ax.set_title("Data size vs time"); ax.legend(fontsize=7)
    return _done(ax, save_path)
