from dataclasses import dataclass

@dataclass
class AlarmResult:
    flags: list
    is_alarm: bool

def evaluate(reading, th):
    flags = []
    if reading['hr'] < th.hr_min or reading['hr'] > th.hr_max:
        flags.append("HR")
    if reading['temp_c'] < th.temp_min or reading['temp_c'] > th.temp_max:
        flags.append("TEMP")
    if reading['spo2_pct'] < th.spo2_min:
        flags.append("SPO2")
    if reading['bp_sys'] < th.bp_sys_min or reading['bp_sys'] > th.bp_sys_max:
        flags.append("BP_SYS")
    if reading['bp_dia'] < th.bp_dia_min or reading['bp_dia'] > th.bp_dia_max:
        flags.append("BP_DIA")
    return AlarmResult(flags=flags, is_alarm=bool(flags))
