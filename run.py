"""Tkinter entry point: RAID Performance & Disk I/O Analyzer."""
import json, queue, tempfile, threading, time
from pathlib import Path
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import pandas as pd
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from modules import raid_calculations as rc, raid_simulation as rs, data_analysis as da, visualization as vz

FIELDS = [("Number of disks", "disks", 4), ("Disk size (GB)", "size", 200), ("Disk RPM", "rpm", 15000),
          ("Seek time (ms)", "seek", 5), ("Transfer rate (MB/s)", "rate", 40), ("Workload IOPS", "iops", 1200),
          ("Read %", "read", 67), ("IO size (KB)", "io", 4), ("Strip size (KB)", "strip", 64),
          ("Blocks to simulate", "blocks", 100), ("Disk to fail", "fail", 0)]
HELP = """Latency = 30000 / RPM (ms)
Transfer = IO bytes / (rate x 10^6) x 1000 (ms)
Service time = seek + latency + transfer
Disk IOPS = 1000 / service time
Disk load = IOPS x read% + IOPS x write% x penalty
Penalty: RAID0=1, RAID1=2, RAID5=4, RAID6=6, RAID10=2
Measured times include Python and file overhead, so compare levels, not absolute speed."""

class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("RAID Performance & Disk I/O Analyzer"); self.geometry("1100x700")
        self.q, self.work = queue.Queue(), Path(tempfile.mkdtemp(prefix="raid_"))
        ttk.Label(self, text="Load data, set parameters, then calculate or simulate.", font=("", 12, "bold")).pack(pady=5)
        bar = ttk.Frame(self); bar.pack(side="bottom", fill="x")
        self.status = ttk.Label(bar, text="Ready"); self.status.pack(side="right", padx=8)
        self.buttons = []
        for text, cmd in [("Load File", self.load_file), ("Load Folder", self.load_folder), ("Run Calculation", self.calculate),
                          ("Run Simulation", lambda: self.simulate(False)), ("Compare All RAID", lambda: self.simulate(True)),
                          ("Fail + Rebuild", self.rebuild), ("Export Report", self.export), ("Read CSV", self.read_csv),
                          ("Save Log", self.save_log), ("Reset", self.reset), ("Help", lambda: messagebox.showinfo("Help", HELP))]:
            b = ttk.Button(bar, text=text, command=self.guard(cmd)); b.pack(side="left", padx=1, pady=4); self.buttons.append(b)
        left = ttk.Frame(self, padding=8); left.pack(side="left", fill="y")
        self.vars = {}
        for r, (label, key, val) in enumerate(FIELDS):
            ttk.Label(left, text=label).grid(row=r, column=0, sticky="w")
            self.vars[key] = tk.StringVar(value=val)
            ttk.Entry(left, textvariable=self.vars[key], width=9).grid(row=r, column=1, pady=2)
        self.level = tk.StringVar(value="RAID 5")
        ttk.Label(left, text="RAID level").grid(row=20, column=0, sticky="w")
        ttk.Combobox(left, textvariable=self.level, values=list(rc.PENALTY), width=8, state="readonly").grid(row=20, column=1)
        self.meta = ttk.Label(left, text="No data loaded", wraplength=210); self.meta.grid(row=21, columnspan=2, pady=10)
        self.progress = ttk.Progressbar(left, mode="indeterminate"); self.progress.grid(row=22, columnspan=2, sticky="ew")
        self.tabs = ttk.Notebook(self); self.tabs.pack(fill="both", expand=True)
        self.calc_box, self.log_box = tk.Text(self.tabs), tk.Text(self.tabs)
        graph, data = ttk.Frame(self.tabs), ttk.Frame(self.tabs)
        for w, n in [(self.calc_box, "Calculations"), (self.log_box, "Simulation"), (graph, "Graph"), (data, "Data")]:
            self.tabs.add(w, text=n)
        self.fig = Figure(figsize=(8, 6)); self.canvas = FigureCanvasTkAgg(self.fig, graph)
        self.canvas.get_tk_widget().pack(fill="both", expand=True)
        self.table = ttk.Treeview(data, show="headings"); self.table.pack(fill="both", expand=True)
        sx = ttk.Scrollbar(data, orient="horizontal", command=self.table.xview); sx.pack(fill="x")
        self.table.configure(xscrollcommand=sx.set)
        self.reset(); self.after(100, self.poll)

    def guard(self, fn):
        def run():
            try: fn()
            except Exception as e: messagebox.showerror("Error", str(e))
        return run

    def params(self, level=None):
        p = {}
        for label, key, _ in FIELDS:
            try: p[key] = float(self.vars[key].get())
            except ValueError: raise ValueError(f"{label}: enter a number")
            if p[key] < 0 or (p[key] == 0 and key not in ("seek", "read", "iops", "fail")):
                raise ValueError(f"{label}: invalid value")
        for k in ("disks", "rpm", "strip", "blocks", "fail"): p[k] = int(p[k])
        p["level"] = level or self.level.get()
        n, low = p["disks"], rc.MIN_DISKS[p["level"]]
        if not low <= n <= 16 or (p["level"] == "RAID 10" and n % 2):
            raise ValueError(f"{p['level']} needs {low}-16 disks (even for RAID 10)")
        if p["read"] > 100: raise ValueError("Read % must be 0-100")
        return p

    def load_file(self):
        path = filedialog.askopenfilename(filetypes=[("CSV/TXT", "*.csv *.txt"), ("All", "*.*")])
        if path: self.set_data(Path(path))

    def load_folder(self):
        path = filedialog.askdirectory()
        if path: self.set_data(Path(path))

    def set_data(self, path):
        files = sorted(f for f in path.rglob("*") if f.is_file()) if path.is_dir() else [path]
        size = sum(f.stat().st_size for f in files)
        if not size: raise ValueError("No data found")
        info = f"{path.name}\n{size / 1e6:.2f} MB"
        if path.suffix.lower() == ".csv":
            rows = 0
            for chunk in pd.read_csv(path, chunksize=10000):
                rows += len(chunk); cols = len(chunk.columns)
            info += f"\nRows: {rows}, Columns: {cols}"
        elif path.suffix.lower() == ".txt":
            with open(path, "rb") as f: info += f"\nLines: {sum(1 for _ in f)}"
        else: info += f"\nFiles: {len(files)}"
        self.files = files; self.meta.config(text=info)

    def calculate(self):
        p = self.params()
        lat = rc.rotational_latency_ms(p["rpm"])
        st = rc.service_time_ms(p["seek"], p["rpm"], p["io"] * 1024, p["rate"])
        iops = rc.iops_from_service_time(st)
        r = p["read"] / 100
        load = rc.disk_load(p["iops"], r, 1 - r, p["level"])
        usable = rc.usable_capacity_gb(p["disks"], p["size"], p["level"])
        self.summary = (f"{p['level']}, {p['disks']} disks\n\nRotational latency = {lat:.2f} ms\nService time = {st:.2f} ms\n"
            f"IOPS per disk = {iops:.1f}\nWrite penalty = {rc.write_penalty(p['level'])}\n"
            f"Disk load = {p['iops']:g}x{r:.2f} + {p['iops']:g}x{1 - r:.2f}x{rc.write_penalty(p['level'])} = {load:.0f} IOPS\n"
            f"Disks for performance = {rc.disks_for_performance(load, iops)}\n"
            f"Disks for capacity (raw) = {rc.disks_for_capacity(usable, p['size'])}\n"
            f"Raw = {p['disks'] * p['size']:g} GB, Usable = {usable:g} GB\n")
        self.calc_box.delete("1.0", "end"); self.calc_box.insert("end", self.summary + "\n" + HELP); self.tabs.select(0)

    def task(self, fn):
        """Run fn in a background thread with controls disabled."""
        for b in self.buttons: b.state(["disabled"])
        self.progress.start(); self.status.config(text="Running..."); self.tabs.select(1)
        def work():
            start = time.perf_counter()
            try: fn(); self.q.put(("done", f"Finished in {time.perf_counter() - start:.1f}s"))
            except Exception as e: self.q.put(("error", str(e)))
        threading.Thread(target=work, daemon=True).start()

    def simulate(self, compare):
        if not self.files: raise ValueError("Load a file or folder first")
        levels = list(rc.PENALTY) if compare else [self.level.get()]
        plans = [self.params(l) for l in levels]
        def work():
            for p in plans:
                size, blocks = p["strip"] * 1024, []
                for f in self.files:
                    with open(f, "rb") as h:
                        while len(blocks) < p["blocks"] and (b := h.read(size)): blocks.append(b)
                st = rc.service_time_ms(p["seek"], p["rpm"], size, p["rate"])
                disks = rs.create_virtual_disks(p["disks"], self.work / "disks")
                smap = rs.strip_data_to_disks(blocks, p["disks"], p["strip"], p["level"])
                w, r, ios = rs.run_simulation(disks, smap, st, lambda m: self.q.put(("log", m)))
                self.last = (disks, p, st)
                if len(self.files) > 1:
                    copy_dir = rs.create_virtual_disks(p["disks"], self.work / "files")
                    self.q.put(("log", f"File-level copy: {rs.copy_files(self.files, copy_dir, st):.2f}s"))
                read = p["read"] / 100
                self.q.put(("run", dict(RAID=p["level"], NumDisks=p["disks"], BlockSizeKB=p["strip"], TotalBlocks=len(blocks),
                    TotalTime_s=w + r, IOPS_effective=ios / (w + r), Throughput_MBps=2 * sum(map(len, blocks)) / 1e6 / (w + r),
                    UsableCapacity_GB=rc.usable_capacity_gb(p["disks"], p["size"], p["level"]),
                    DiskLoad_IOPS=rc.disk_load(p["iops"], read, 1 - read, p["level"]), WriteTime_s=w, ReadTime_s=r)))
        self.task(work)

    def rebuild(self):
        if not self.last: raise ValueError("Run a simulation first")
        disks, p, st = self.last
        fail = self.params(p["level"])["fail"]
        if fail >= len(disks): raise ValueError(f"Disk to fail must be 0-{len(disks) - 1}")
        def work():
            t, ok = rs.simulate_rebuild(fail, disks, p["level"], st)
            self.q.put(("log", f"Rebuild disk{fail} ({p['level']}): {'SUCCESS' if ok else 'FAILED'} in {t:.3f}s"))
        self.task(work)

    def poll(self):
        while not self.q.empty():
            kind, msg = self.q.get()
            if kind == "log": self.log(msg)
            elif kind == "run":
                self.df = da.append_run(self.df, {"RunID": len(self.df) + 1, **msg})
                self.log(f"{msg['RAID']}: TotalTime={msg['TotalTime_s']:.2f}s IOPS={msg['IOPS_effective']:.0f}")
                self.show(self.df); self.plot()
            else:
                self.progress.stop()
                for b in self.buttons: b.state(["!disabled"])
                self.status.config(text=msg if kind == "done" else "Failed")
                if kind == "error": messagebox.showerror("Error", msg)
        self.after(100, self.poll)

    def log(self, msg):
        self.log_box.insert("end", msg + "\n"); self.log_box.see("end")

    def show(self, df):
        self.table.config(columns=list(df.columns)); self.table.delete(*self.table.get_children())
        for c in df.columns: self.table.heading(c, text=c); self.table.column(c, width=105, stretch=False)
        for row in df.head(500).itertuples(index=False):
            self.table.insert("", "end", values=[f"{v:.2f}" if isinstance(v, float) else v for v in row])

    def plot(self):
        self.fig.clear(); a = self.fig.subplots(2, 2).flat
        p = self.last[1]
        vz.plot_raid_comparison(self.df, ax=a[0]); vz.plot_raid_comparison(self.df, "IOPS_effective", ax=a[1])
        vz.plot_time_vs_size(self.df.to_dict("records"), ax=a[2])
        vz.plot_capacity_breakdown(p["disks"], p["size"], p["level"], ax=a[3])
        self.fig.tight_layout(); self.canvas.draw()

    def export(self, folder=None):
        if self.df.empty: raise ValueError("No simulation results yet")
        out = Path(folder or Path(__file__).parent / "reports" / time.strftime("%Y%m%d_%H%M%S"))
        out.mkdir(parents=True, exist_ok=True)
        p = self.last[1]
        da.save_report_csv(self.df, out / "RAID_Report.csv")
        perf = self.df[["RAID", "ReadTime_s", "WriteTime_s", "IOPS_effective"]]
        perf.set_axis(["RAID Type", "Read Time", "Write Time", "Total IOPS"], axis=1).to_csv(out / "raid_performance.csv", index=False)
        (out / "Summary.txt").write_text(f"{HELP}\n\n{self.summary}\n{self.df.tail(5).to_string(index=False)}\n\n{da.summary_statistics(self.df)}")
        (out / "config.json").write_text(json.dumps(p, indent=2))
        vz.plot_raid_comparison(self.df, save_path=out / "plot_1.png")
        vz.plot_time_vs_size(self.df.to_dict("records"), save_path=out / "plot_2.png")
        vz.plot_capacity_breakdown(p["disks"], p["size"], p["level"], save_path=out / "plot_3.png")
        self.status.config(text=f"Exported to {out}")

    def read_csv(self):
        path = filedialog.askopenfilename(filetypes=[("CSV", "*.csv")])
        if path: self.show(pd.read_csv(path, nrows=500)); self.tabs.select(3)

    def save_log(self):
        path = filedialog.asksaveasfilename(defaultextension=".txt")
        if path: Path(path).write_text(self.log_box.get("1.0", "end"))

    def reset(self):
        self.df, self.files, self.last, self.summary = pd.DataFrame(columns=da.COLUMNS), [], None, ""
        for _, key, val in FIELDS: self.vars[key].set(val)
        self.calc_box.delete("1.0", "end"); self.log_box.delete("1.0", "end"); self.meta.config(text="No data loaded")
        self.fig.clear(); self.canvas.draw(); self.show(self.df)

if __name__ == "__main__":
    App().mainloop()
