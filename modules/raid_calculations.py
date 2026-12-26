"""Theoretical disk and RAID formulas."""
import math
PENALTY = {"RAID 0": 1, "RAID 1": 2, "RAID 5": 4, "RAID 6": 6, "RAID 10": 2}
MIN_DISKS = {"RAID 0": 2, "RAID 1": 2, "RAID 5": 3, "RAID 6": 4, "RAID 10": 4}

def rotational_latency_ms(rpm): return 0.5 * 60000 / rpm
def transfer_time_ms(io_size_bytes, transfer_rate_MBps): return io_size_bytes / (transfer_rate_MBps * 1e6) * 1000
def service_time_ms(seek_ms, rpm, io_size_bytes, transfer_rate_MBps):
    return seek_ms + rotational_latency_ms(rpm) + transfer_time_ms(io_size_bytes, transfer_rate_MBps)
def iops_from_service_time(ms): return 1000 / ms
def write_penalty(raid_level): return PENALTY[raid_level]
def disk_load(total_iops, read_ratio, write_ratio, raid_level):
    return total_iops * read_ratio + total_iops * write_ratio * write_penalty(raid_level)

def usable_capacity_gb(num_disks, disk_size_gb, raid_level):
    data = {"RAID 0": num_disks, "RAID 1": 1, "RAID 5": num_disks - 1,
            "RAID 6": num_disks - 2, "RAID 10": num_disks / 2}[raid_level]
    return data * disk_size_gb

def disks_for_capacity(required_gb, disk_size_gb): return math.ceil(required_gb / disk_size_gb)
def disks_for_performance(required_iops, iops_per_disk): return math.ceil(required_iops / iops_per_disk)
