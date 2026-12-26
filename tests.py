"""Acceptance tests from the specification."""
import tempfile, threading
from modules import raid_calculations as rc, raid_simulation as rs, data_analysis as da
assert rc.rotational_latency_ms(15000) == 2
assert abs(rc.service_time_ms(5, 15000, 4096, 40) - 7.1024) < 1e-4
assert round(rc.disk_load(1200, .67, .33, "RAID 5")) == 2388
print("1 Calculations: PASS")
tmp = tempfile.mkdtemp(); blocks = [bytes([i % 251]) * 1024 for i in range(100)]
assert [len(m) for m in rs.strip_data_to_disks(blocks, 2, 1)] == [50, 50]; print("2 RAID 0 striping: PASS")
before = threading.active_count()
for level in rc.PENALTY:
    disks = rs.create_virtual_disks(4, tmp)
    m = rs.strip_data_to_disks(blocks, 4, 1, level)
    rs.run_simulation(disks, m, 0.1); rs.run_simulation(disks, m, 0.1)
    if level != "RAID 0":
        for failed in range(4): assert rs.simulate_rebuild(failed, disks, level, 0)[1], level
        print(f"Rebuild {level}: PASS")
assert threading.active_count() == before; print("3 No orphan threads: PASS\n4 Rebuild byte-for-byte: PASS")
df = da.append_run(da.pd.DataFrame(columns=da.COLUMNS), {c: 1 for c in da.COLUMNS})
da.save_report_csv(df, tmp + "/r.csv"); assert list(da.pd.read_csv(tmp + "/r.csv").columns) == da.COLUMNS
print("5 Export columns: PASS")
