"""Threaded RAID simulation on virtual disks (one folder per disk)."""
import hashlib, shutil, threading, time
from pathlib import Path
import numpy as np

EXP = [1]
for _ in range(254):
    v = EXP[-1] << 1
    EXP.append(v ^ 0x11d if v & 256 else v)
LOG = {v: i for i, v in enumerate(EXP)}
# MUL[i][x] = x * 2^i in GF(256), used for the RAID 6 Q parity
MUL = [np.array([0] + [EXP[(LOG[x] + i) % 255] for x in range(1, 256)], np.uint8) for i in range(32)]

def xor(blocks):
    return np.bitwise_xor.reduce(np.stack(blocks), axis=0)

def q_parity(data):
    return xor([MUL[i][d] for i, d in enumerate(data)])

def create_virtual_disks(num_disks, base_path):
    shutil.rmtree(base_path, ignore_errors=True)
    disks = [Path(base_path) / f"disk{i}" for i in range(num_disks)]
    for d in disks: d.mkdir(parents=True)
    return disks

def strip_data_to_disks(data_blocks, num_disks, strip_size_kb, level="RAID 0"):
    """Return strip_map[disk] = [(stripe, kind, block), ...]."""
    size, n = strip_size_kb * 1024, num_disks
    blocks = [np.frombuffer(b.ljust(size, b"\0"), np.uint8) for b in data_blocks]
    per = {"RAID 0": n, "RAID 1": 1, "RAID 5": n - 1, "RAID 6": n - 2, "RAID 10": n // 2}[level]
    smap = [[] for _ in range(n)]
    for s in range((len(blocks) + per - 1) // per):
        data = blocks[s * per:(s + 1) * per]
        data += [np.zeros(size, np.uint8)] * (per - len(data))
        if level == "RAID 0": row = [("D", b) for b in data]
        elif level == "RAID 1": row = [("D", data[0])] * n
        elif level == "RAID 10": row = [("D", b) for b in data for _ in range(2)]
        else:
            row = [("D", b) for b in data]
            extra = [("P", xor(data))] + ([("Q", q_parity(data))] if level == "RAID 6" else [])
            pos = (n - 1 - s) % n          # rotate parity across disks
            for k, item in enumerate(extra): row.insert((pos + k) % (len(row) + 1), item)
        for d, (kind, block) in enumerate(row): smap[d].append((s, kind, block))
    return smap

def simulate_write(disk, items, service_time_ms, log):
    """Thread target: write one disk's blocks with a simulated service time."""
    for stripe, kind, block in items:
        time.sleep(service_time_ms / 1000)
        (disk / f"{stripe:06d}_{kind}.bin").write_bytes(block.tobytes())
        log(f"Stripe {stripe} ({kind}) -> {disk.name}")

def run_threads(target, arg_lists):
    errors = []
    def safe(*a):
        try: target(*a)
        except Exception as e: errors.append(e)
    threads = [threading.Thread(target=safe, args=a) for a in arg_lists]
    start = time.perf_counter()
    for t in threads: t.start()
    for t in threads: t.join()
    if errors: raise errors[0]
    return time.perf_counter() - start

def run_simulation(disks, strip_map, service_time_ms, log=lambda m: None):
    """Write then read all disks in parallel. Returns (write_s, read_s, io_count)."""
    write = run_threads(simulate_write, [(d, m, service_time_ms, log) for d, m in zip(disks, strip_map)])
    def read(disk):
        for f in disk.glob("*.bin"):
            time.sleep(service_time_ms / 1000); f.read_bytes()
    read_s = run_threads(read, [(d,) for d in disks])
    return write, read_s, 2 * sum(map(len, strip_map))

def checksums(disk):
    return {f.name: hashlib.sha256(f.read_bytes()).hexdigest() for f in disk.glob("*.bin")}

def simulate_rebuild(failed, disks, level, service_time_ms):
    """Delete one disk, rebuild it and verify byte-for-byte. Returns (seconds, ok)."""
    if level == "RAID 0": raise ValueError("RAID 0 has no redundancy: data is lost.")
    before = checksums(disks[failed])
    shutil.rmtree(disks[failed]); disks[failed].mkdir()
    start = time.perf_counter()
    for name in before:
        time.sleep(service_time_ms / 1000)
        stripe, kind = name[:-4].split("_")
        if level in ("RAID 1", "RAID 10"):
            src = failed ^ 1 if level == "RAID 10" else (failed + 1) % len(disks)
            out = (disks[src] / name).read_bytes()
        else:
            peers = {}
            for i, d in enumerate(disks):
                for f in d.glob(stripe + "_*.bin"):
                    if i != failed: peers[i] = (f.stem[-1], np.frombuffer(f.read_bytes(), np.uint8))
            if kind == "Q": out = q_parity([b for _, (k, b) in sorted(peers.items()) if k == "D"]).tobytes()
            else: out = xor([b for k, b in peers.values() if k != "Q"]).tobytes()
        (disks[failed] / name).write_bytes(out)
    return time.perf_counter() - start, checksums(disks[failed]) == before

def copy_files(files, disks, service_time_ms):
    """File-level mode: copy real files round-robin across disks. Returns seconds."""
    def work(i, disk):
        for k, f in enumerate(files):
            if k % len(disks) == i:
                time.sleep(service_time_ms / 1000); shutil.copy(f, disk / f"{k}_{f.name}")
    return run_threads(work, list(enumerate(disks)))
