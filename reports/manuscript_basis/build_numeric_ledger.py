#!/usr/bin/env python3
"""Build the single numeric source of truth from frozen Vivado/XSim evidence.

The script intentionally uses only the Python standard library.  It validates
the report-visible inputs before calculating any manuscript-facing value.
Vivado power values are available to three decimal places, so derived energy
values must not be presented as more accurate than those inputs.
"""

from __future__ import print_function

import csv
import hashlib
import json
import re
from decimal import Decimal, getcontext
from pathlib import Path


getcontext().prec = 40
D = Decimal

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent

POWER_REPORTS = {
    "cdd_only": ROOT / "reports/golden_vivado_2025.1/cdd_only/cdd_only_top_power_vectorless_postroute_physopt.rpt",
    "cnn_only": ROOT / "reports/golden_vivado_2025.1/cnn_only/cnn_only_top_power_vectorless_postroute_physopt.rpt",
    "full_voting": ROOT / "reports/golden_vivado_2025.1/complete_voting/CNN_top_power_postroute_physopt.rpt",
}

EVENT_FILES = {
    "cdd_only": ROOT / "reports/rebuild/cdd_only_events.csv",
    "cnn_only": ROOT / "reports/rebuild/cnn_only_events.csv",
    "full_voting": ROOT / "reports/rebuild/vivado_fullpath_events.csv",
}

UTIL_REPORT = ROOT / "reports/golden_vivado_2025.1/complete_voting/CNN_top_utilization_postroute_physopt.rpt"
TIMING_REPORT = ROOT / "reports/golden_vivado_2025.1/complete_voting/CNN_top_timing_summary_postroute_physopt.rpt"
VOTER_REPORT = ROOT / "reports/golden_vivado_2025.1/complete_voting/VOTER_NETLIST_PRESENCE.rpt"

ACCURACY_FILES = {
    "FP32 epoch197": ROOT / "algorithm/evaluation/predictions/fp_epoch197_predictions.csv",
    "A8/W8 per-channel": ROOT / "algorithm/evaluation/predictions/qat_pc_w8_predictions.csv",
    "A8/W4 per-channel": ROOT / "algorithm/evaluation/predictions/qat_pc_w4_predictions.csv",
    "A8/W8 per-tensor": ROOT / "algorithm/evaluation/predictions/qat_pt_w8_predictions.csv",
    "A8/W4 per-tensor": ROOT / "algorithm/evaluation/predictions/qat_pt_w4_predictions.csv",
}


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def required(pattern, text, label, flags=0):
    match = re.search(pattern, text, flags)
    if not match:
        raise RuntimeError("Could not parse {}".format(label))
    return match


def parse_power(path):
    text = path.read_text(encoding="utf-8")
    result = {
        "total_w": D(required(r"\| Total On-Chip Power \(W\)\s*\|\s*([0-9.]+)", text, "total power").group(1)),
        "dynamic_w": D(required(r"\| Dynamic \(W\)\s*\|\s*([0-9.]+)", text, "dynamic power").group(1)),
        "static_w": D(required(r"\| Device Static \(W\)\s*\|\s*([0-9.]+)", text, "static power").group(1)),
        "confidence": required(r"\| Confidence Level\s*\|\s*([^|]+?)\s*\|", text, "confidence").group(1).strip(),
        "activity_file": required(r"\| Simulation Activity File\s*\|\s*([^|]+?)\s*\|", text, "activity file").group(1).strip(),
        "ambient_c": D(required(r"\| Ambient Temp \(C\)\s*\|\s*([0-9.]+)", text, "ambient temperature").group(1)),
        "sha256": sha256(path),
        "source": str(path.relative_to(ROOT)).replace("\\", "/"),
    }
    for name, report_name in (
        ("clocks_w", "Clocks"),
        ("logic_w", "Slice Logic"),
        ("signals_w", "Signals"),
        ("bram_w", "Block RAM"),
        ("pll_w", "PLL"),
        ("dsp_w", "DSPs"),
        ("io_w", "I/O"),
    ):
        match = re.search(r"\|\s*{}\s*\|\s*([^|]+?)\s*\|".format(re.escape(report_name)), text)
        result[name] = match.group(1).strip() if match else "0.000"
    for name in ("u_bdd", "u_CNN2D", "u_clk_wiz_0"):
        match = re.search(r"\|\s*{}\s*\|\s*([0-9.]+)\s*\|".format(re.escape(name)), text)
        result[name + "_w"] = D(match.group(1)) if match else D("0")
    return result


def parse_events(path):
    rows = list(csv.DictReader(path.open("r", newline="", encoding="utf-8")))
    events = {}
    for row in rows:
        events.setdefault(row["event"], []).append(int(row["time_ps"]))
    return events


def parse_accuracy(path):
    rows = list(csv.DictReader(path.open("r", newline="", encoding="utf-8")))
    predictions = [int(row["vote_global"]) for row in rows]
    labels = [int(row["label"]) for row in rows]
    tp = sum(p == 1 and y == 1 for p, y in zip(predictions, labels))
    tn = sum(p == 0 and y == 0 for p, y in zip(predictions, labels))
    fp = sum(p == 1 and y == 0 for p, y in zip(predictions, labels))
    fn = sum(p == 0 and y == 1 for p, y in zip(predictions, labels))
    total = len(rows)
    return {
        "n": total,
        "tp": tp,
        "tn": tn,
        "fp": fp,
        "fn": fn,
        "accuracy_pct": D(100) * D(tp + tn) / D(total),
        "precision_pct": D(100) * D(tp) / D(tp + fp),
        "recall_pct": D(100) * D(tp) / D(tp + fn),
        "specificity_pct": D(100) * D(tn) / D(tn + fp),
        "f1_pct": D(200) * D(tp) / D(2 * tp + fp + fn),
        "sha256": sha256(path),
        "source": str(path.relative_to(ROOT)).replace("\\", "/"),
    }


def energy_uj(power_w, latency_ps):
    return power_w * D(latency_ps) / D(1000000)


def fmt(value, places):
    return format(value, ".{}f".format(places))


def md_table(headers, rows):
    lines = ["| " + " | ".join(headers) + " |", "|" + "|".join("---" for _ in headers) + "|"]
    lines.extend("| " + " | ".join(str(cell) for cell in row) + " |" for row in rows)
    return "\n".join(lines)


def main():
    power = {name: parse_power(path) for name, path in POWER_REPORTS.items()}
    events = {name: parse_events(path) for name, path in EVENT_FILES.items()}

    latency_ps = {
        "cdd_only": events["cdd_only"]["CDD_TRIGGER"][0] - events["cdd_only"]["LATENCY_START"][0],
        "cnn_only": events["cnn_only"]["CNN_OUTPUT"][0] - events["cnn_only"]["NN_INPUT_START"][0],
        "full_voting": events["full_voting"]["VOTE_OUTPUT"][0] - events["full_voting"]["LATENCY_START"][0],
        "voter_update": events["full_voting"]["VOTE_OUTPUT"][0] - events["full_voting"]["CNN_OUTPUT"][0],
    }
    expected_latency = {
        "cdd_only": 465030000,
        "cnn_only": 2305620000,
        "full_voting": 2770680000,
        "voter_update": 10000,
    }
    if latency_ps != expected_latency:
        raise RuntimeError("Unexpected event-derived latencies: {}".format(latency_ps))

    util_text = UTIL_REPORT.read_text(encoding="utf-8")
    util = required(
        r"\| CNN_top\s*\|\s*\(top\)\s*\|\s*(\d+)\s*\|\s*(\d+)\s*\|\s*(\d+)\s*\|\s*(\d+)\s*\|\s*(\d+)\s*\|\s*(\d+)\s*\|\s*(\d+)\s*\|\s*(\d+)\s*\|",
        util_text,
        "top utilization",
    ).groups()
    resources = {
        "luts": int(util[0]),
        "ffs": int(util[4]),
        "ramb36": int(util[5]),
        "ramb18": int(util[6]),
        "dsps": int(util[7]),
    }
    resources["bram_tiles"] = D(resources["ramb36"]) + D(resources["ramb18"]) / D(2)
    if resources != {"luts": 6460, "ffs": 6101, "ramb36": 2, "ramb18": 11, "dsps": 7, "bram_tiles": D("7.5")}:
        raise RuntimeError("Unexpected utilization: {}".format(resources))

    timing_text = TIMING_REPORT.read_text(encoding="utf-8")
    timing = required(
        r"\n\s*([0-9.]+)\s+([0-9.]+)\s+0\s+17553\s+([0-9.]+)\s+([0-9.]+)\s+0\s+17553\s+([0-9.]+)\s+([0-9.]+)\s+0\s+6138",
        timing_text,
        "timing summary",
    ).groups()
    wns_ns, tns_ns, whs_ns, ths_ns, wpws_ns, tpws_ns = map(D, timing)
    if "AUDIT_RESULT: PASS" not in VOTER_REPORT.read_text(encoding="utf-8"):
        raise RuntimeError("Voter netlist audit is not PASS")

    p = D(3439) / D(8055)
    n_rdm = D(16)
    energies = {}
    for name in ("cdd_only", "cnn_only", "full_voting"):
        energies[name] = {
            "total_window_uj": energy_uj(power[name]["total_w"], latency_ps[name]),
            "dynamic_window_uj": energy_uj(power[name]["dynamic_w"], latency_ps[name]),
            "static_window_uj": energy_uj(power[name]["static_w"], latency_ps[name]),
        }
        for key in tuple(energies[name]):
            energies[name][key.replace("window", "rdm")] = energies[name][key] / n_rdm

    average_window_uj = (D(1) - p) * energies["cdd_only"]["total_window_uj"] + p * energies["full_voting"]["total_window_uj"]
    average_rdm_uj = average_window_uj / n_rdm
    average_latency_ps = (D(1) - p) * D(latency_ps["cdd_only"]) + p * D(latency_ps["full_voting"])
    average_latency_us_rdm = average_latency_ps / D(1000000) / n_rdm
    p10_energy_rdm_uj = (D("0.9") * energies["cdd_only"]["total_window_uj"] + D("0.1") * energies["full_voting"]["total_window_uj"]) / n_rdm
    crossover = (D("9.8") * n_rdm - energies["cdd_only"]["total_window_uj"]) / (energies["full_voting"]["total_window_uj"] - energies["cdd_only"]["total_window_uj"])

    operations = D("7.80") * D(1000000) * D(2)
    full_seconds = D(latency_ps["full_voting"]) * D("1e-12")
    gops = operations / full_seconds / D(1000000000)
    gops_w = gops / power["full_voting"]["total_w"]
    gops_klut = gops / (D(resources["luts"]) / D(1000))
    fmax_slack_bound_mhz = D(1000) / (D(10) - wns_ns)

    accuracy = {name: parse_accuracy(path) for name, path in ACCURACY_FILES.items()}

    prior = {
        "tcas_i": {"luts": D("3.6"), "ffs": D("1.8"), "power_w": D("0.234"), "gops_w": D("16.18"), "gops_klut": D("1.05"), "fp_accuracy_pct": D("97.92")},
        "iotj": {"luts": D("3.1"), "ffs": D("2.3"), "power_w": D("0.234"), "gops_w": D("5.36"), "gops_klut": D("0.40"), "fp_accuracy_pct": D("98.58"), "energy_uj": D("9.8")},
    }
    fp_accuracy = accuracy["FP32 epoch197"]["accuracy_pct"]
    deployed_accuracy = accuracy["A8/W4 per-channel"]["accuracy_pct"]
    comparisons = {
        "lut_ratio_vs_tcas_i": (D(resources["luts"]) / D(1000)) / prior["tcas_i"]["luts"],
        "ff_ratio_vs_tcas_i": (D(resources["ffs"]) / D(1000)) / prior["tcas_i"]["ffs"],
        "lut_ratio_vs_iotj": (D(resources["luts"]) / D(1000)) / prior["iotj"]["luts"],
        "ff_ratio_vs_iotj": (D(resources["ffs"]) / D(1000)) / prior["iotj"]["ffs"],
        "power_higher_pct": D(100) * (power["full_voting"]["total_w"] - D("0.234")) / D("0.234"),
        "gops_w_ratio_vs_tcas_i": gops_w / prior["tcas_i"]["gops_w"],
        "gops_w_ratio_vs_iotj": gops_w / prior["iotj"]["gops_w"],
        "gops_klut_below_tcas_i_pct": D(100) * (prior["tcas_i"]["gops_klut"] - gops_klut) / prior["tcas_i"]["gops_klut"],
        "gops_klut_ratio_vs_iotj": gops_klut / prior["iotj"]["gops_klut"],
        "fp_accuracy_gain_vs_tcas_i_pp": fp_accuracy - prior["tcas_i"]["fp_accuracy_pct"],
        "fp_accuracy_gain_vs_iotj_pp": fp_accuracy - prior["iotj"]["fp_accuracy_pct"],
        "deployed_accuracy_gain_vs_tcas_i_pp": deployed_accuracy - prior["tcas_i"]["fp_accuracy_pct"],
        "deployed_accuracy_gain_vs_iotj_pp": deployed_accuracy - prior["iotj"]["fp_accuracy_pct"],
        "average_energy_ratio_vs_iotj": average_rdm_uj / prior["iotj"]["energy_uj"],
        "average_energy_reduction_vs_always_full_pct": D(100) * (energies["full_voting"]["total_rdm_uj"] - average_rdm_uj) / energies["full_voting"]["total_rdm_uj"],
        "rdm_per_j_improvement_vs_always_full": energies["full_voting"]["total_rdm_uj"] / average_rdm_uj,
    }

    metrics = {
        "provenance": {
            "vivado": "2025.1 build 6140274; IP build 6138677",
            "part": "xc7z020clg484-1",
            "board": "ZC702",
            "clock_mhz": "100",
            "activity": "vectorless/default propagation; no VCD/SAIF; low confidence",
        },
        "power": power,
        "latency_ps": latency_ps,
        "resources": resources,
        "timing": {
            "wns_ns": wns_ns,
            "tns_ns": tns_ns,
            "whs_ns": whs_ns,
            "ths_ns": ths_ns,
            "wpws_ns": wpws_ns,
            "tpws_ns": tpws_ns,
            "slack_derived_fmax_mhz": fmax_slack_bound_mhz,
        },
        "energies": energies,
        "activation_probability": p,
        "average_window_uj": average_window_uj,
        "average_rdm_uj": average_rdm_uj,
        "average_latency_us_rdm": average_latency_us_rdm,
        "p10_energy_rdm_uj": p10_energy_rdm_uj,
        "crossover_probability": crossover,
        "gops": gops,
        "gops_w": gops_w,
        "gops_klut": gops_klut,
        "accuracy": accuracy,
        "prior_work_inputs": prior,
        "comparisons": comparisons,
    }

    def json_default(value):
        if isinstance(value, Decimal):
            return str(value)
        raise TypeError(type(value).__name__)

    (OUT / "numeric_ground_truth.json").write_text(
        json.dumps(metrics, indent=2, sort_keys=True, default=json_default) + "\n",
        encoding="utf-8",
    )

    ledger_rows = [
        ("CDD-only total energy/window", "0.213 W x 465.030 us", fmt(energies["cdd_only"]["total_window_uj"], 6), "uJ/window", "99.05"),
        ("CDD-only total energy/RDM", "E_CDD/16", fmt(energies["cdd_only"]["total_rdm_uj"], 9), "uJ/RDM", "6.19"),
        ("CNN-only total energy/window", "0.269 W x 2305.620 us", fmt(energies["cnn_only"]["total_window_uj"], 6), "uJ/window", "620.21"),
        ("CNN-only total energy/RDM", "E_CNN/16", fmt(energies["cnn_only"]["total_rdm_uj"], 9), "uJ/RDM", "38.76"),
        ("Full accepted total energy/window", "0.265 W x 2770.680 us", fmt(energies["full_voting"]["total_window_uj"], 6), "uJ/window", "734.23"),
        ("Full accepted total energy/RDM", "E_full/16", fmt(energies["full_voting"]["total_rdm_uj"], 9), "uJ/RDM", "45.89"),
        ("Workload-average total energy/RDM", "[(1-p)E_CDD+pE_full]/16; p=3439/8055", fmt(average_rdm_uj, 12), "uJ/RDM", "23.14"),
        ("Workload-average latency/RDM", "[(1-p)t_CDD+pt_full]/16", fmt(average_latency_us_rdm, 12), "us/RDM", "90.59"),
        ("10% activation energy/RDM", "[0.9E_CDD+0.1E_full]/16", fmt(p10_energy_rdm_uj, 12), "uJ/RDM", "10.16"),
        ("9.8-uJ crossover", "(16x9.8-E_CDD)/(E_full-E_CDD)", fmt(D(100) * crossover, 12), "%", "9.09%"),
        ("Full throughput", "15.60 M operations / 2.770680 ms", fmt(gops, 12), "GOPS", "5.63"),
        ("Full energy efficiency", "GOPS / 0.265 W", fmt(gops_w, 12), "GOPS/W", "21.25"),
        ("Logic efficiency", "GOPS / 6.460 kLUT", fmt(gops_klut, 12), "GOPS/kLUT", "0.87"),
        ("Power excess vs 0.234 W", "(0.265-0.234)/0.234", fmt(comparisons["power_higher_pct"], 12), "%", "13.2%"),
        ("GOPS/W ratio vs TCAS-I / IoTJ", "21.2467425/16.18; /5.36", fmt(comparisons["gops_w_ratio_vs_tcas_i"], 12) + " / " + fmt(comparisons["gops_w_ratio_vs_iotj"], 12), "x", "1.31x / 3.96x"),
        ("GOPS/kLUT vs TCAS-I / IoTJ", "(1.05-0.8715769)/1.05; 0.8715769/0.40", fmt(comparisons["gops_klut_below_tcas_i_pct"], 12) + " / " + fmt(comparisons["gops_klut_ratio_vs_iotj"], 12), "% below / x", "17.0% below / 2.18x"),
        ("Workload energy vs 9.8 uJ", "23.1396561/9.8", fmt(comparisons["average_energy_ratio_vs_iotj"], 12), "x", "2.36x"),
        ("Cascade vs always-full energy", "(45.8893875-23.1396561)/45.8893875", fmt(comparisons["average_energy_reduction_vs_always_full_pct"], 12), "%", "49.6% reduction"),
    ]
    ledger = """# Calculation Ledger

Generated by `reports/manuscript_basis/build_numeric_ledger.py` from the frozen
Vivado/XSim evidence.  Calculations retain unrounded decimal arithmetic, while
display precision is limited by the three-decimal Vivado power reports.

{}

Important boundary: the CDD-only and CNN-only rows are independent runnable
designs, each with its own PLL and device-static power.  They are not additive.
The full accepted row is measured from `LATENCY_START` through the registered
voter output and already includes CDD, CNN, one PLL, and one device-static term.
""".format(md_table(["Quantity", "Formula / unrounded input", "Unrounded result", "Unit", "Manuscript display"], ledger_rows))
    (OUT / "CALCULATION_LEDGER.md").write_text(ledger, encoding="utf-8")

    accuracy_rows = []
    for name in ("FP32 epoch197", "A8/W8 per-channel", "A8/W4 per-channel", "A8/W8 per-tensor", "A8/W4 per-tensor"):
        row = accuracy[name]
        accuracy_rows.append((
            name, "{}/{}".format(row["tp"] + row["tn"], row["n"]),
            fmt(row["accuracy_pct"], 6), fmt(row["precision_pct"], 6),
            fmt(row["recall_pct"], 6), fmt(row["specificity_pct"], 6),
            fmt(row["f1_pct"], 6), "{}/{}/{}/{}".format(row["tp"], row["tn"], row["fp"], row["fn"]),
        ))
    ground_truth = """# Numeric Ground Truth

## FPGA implementation

{}

The BRAM total is `2 RAMB36 + 11/2 RAMB18 = 7.5` tiles.  The slack-derived
100.34-MHz value is not a separately closed Fmax run; the signed-off target is
100 MHz.

## Stage/path power and latency

{}

All power reports use Vivado 2025.1 default vectorless propagation, no
simulation activity file, 25 C ambient, and report **Low** confidence.

## Energy and efficiency values used in the manuscript

{}

## Frozen checkpoint accuracy audit

The table below applies the exact software/RTL contract: global valid-output
stream, 5-sample window, threshold 3, raw output during the first four valid
samples, and no update during invalid gaps.  `TP/TN/FP/FN` are listed in that
order.  The public test-list order is the evaluation stream; it is not claimed
to be a reconstructed wall-clock sequence.

{}
""".format(
        md_table(["LUT", "FF", "BRAM tiles", "DSP", "Target", "WNS", "WHS", "WPWS"], [[resources["luts"], resources["ffs"], fmt(resources["bram_tiles"], 1), resources["dsps"], "100 MHz", fmt(wns_ns, 3) + " ns", fmt(whs_ns, 3) + " ns", fmt(wpws_ns, 3) + " ns"]]),
        md_table(["Boundary", "Total W", "Dynamic W", "Static W", "Latency/window", "Total uJ/RDM", "Confidence"], [
            ["CDD-only standalone", fmt(power["cdd_only"]["total_w"], 3), fmt(power["cdd_only"]["dynamic_w"], 3), fmt(power["cdd_only"]["static_w"], 3), "465.030 us", fmt(energies["cdd_only"]["total_rdm_uj"], 2), power["cdd_only"]["confidence"]],
            ["CNN-only standalone", fmt(power["cnn_only"]["total_w"], 3), fmt(power["cnn_only"]["dynamic_w"], 3), fmt(power["cnn_only"]["static_w"], 3), "2.305620 ms", fmt(energies["cnn_only"]["total_rdm_uj"], 2), power["cnn_only"]["confidence"]],
            ["Full accepted + voter", fmt(power["full_voting"]["total_w"], 3), fmt(power["full_voting"]["dynamic_w"], 3), fmt(power["full_voting"]["static_w"], 3), "2.770680 ms", fmt(energies["full_voting"]["total_rdm_uj"], 2), power["full_voting"]["confidence"]],
            ["Analytical workload average", "path-weighted", "N/A", "N/A", fmt(average_latency_us_rdm, 2) + " us/RDM", fmt(average_rdm_uj, 2), "derived"],
        ]),
        md_table(["Value", "Gold display"], [
            ["CDD/CNN/full latency per RDM", "29.06 / 144.10 / 173.17 us"],
            ["CDD/CNN/full total energy per RDM", "6.19 / 38.76 / 45.89 uJ"],
            ["Workload average (p=3439/8055)", "23.14 uJ/RDM; 90.59 us/RDM"],
            ["GOPS / GOPS/W / GOPS/kLUT", "5.63 / 21.25 / 0.87"],
            ["p=10% / 9.8-uJ crossover", "10.16 uJ/RDM / 9.09%"],
            ["LUT ratios vs TCAS-I / IoTJ", fmt(comparisons["lut_ratio_vs_tcas_i"], 2) + "x / " + fmt(comparisons["lut_ratio_vs_iotj"], 2) + "x"],
            ["FF ratios vs TCAS-I / IoTJ", fmt(comparisons["ff_ratio_vs_tcas_i"], 2) + "x / " + fmt(comparisons["ff_ratio_vs_iotj"], 2) + "x"],
            ["FP accuracy gain vs TCAS-I / IoTJ", fmt(comparisons["fp_accuracy_gain_vs_tcas_i_pp"], 2) + " / " + fmt(comparisons["fp_accuracy_gain_vs_iotj_pp"], 2) + " percentage points"],
            ["A8/W4 PC gain vs TCAS-I / IoTJ", fmt(comparisons["deployed_accuracy_gain_vs_tcas_i_pp"], 2) + " / " + fmt(comparisons["deployed_accuracy_gain_vs_iotj_pp"], 2) + " percentage points"],
            ["Workload avg vs always-full", fmt(comparisons["average_energy_reduction_vs_always_full_pct"], 1) + "% less; " + fmt(comparisons["rdm_per_j_improvement_vs_always_full"], 2) + "x RDM/J"],
        ]),
        md_table(["Checkpoint/config", "Correct", "Accuracy %", "Precision %", "Recall %", "Specificity %", "F1 %", "TP/TN/FP/FN"], accuracy_rows),
    )
    (OUT / "NUMERIC_GROUND_TRUTH.md").write_text(ground_truth, encoding="utf-8")

    evidence_rows = []
    for name, label in (("cdd_only", "CDD-only"), ("cnn_only", "CNN-only"), ("full_voting", "Full accepted + voter")):
        row = power[name]
        evidence_rows.append([
            label, fmt(row["total_w"], 3), fmt(row["dynamic_w"], 3), fmt(row["static_w"], 3),
            row["clocks_w"], row["logic_w"], row["signals_w"], row["bram_w"], row["dsp_w"], row["io_w"],
            row["activity_file"], row["confidence"], row["source"], row["sha256"],
        ])
    evidence = """# Power Report Evidence

All three entries were generated from independent clean implemented designs
for `xc7z020clg484-1` at 100 MHz with Vivado 2025.1 build 6140274.  They use
the same vectorless/default activity methodology and no VCD/SAIF interval.

{}

Component entries retain the exact report strings; `<0.001` is not silently
converted to zero.  Hierarchical dynamic values relevant to interpretation are:

- CDD-only: `u_bdd = 0.004 W`, `u_clk_wiz_0 = 0.104 W`.
- CNN-only: `u_CNN2D = 0.059 W`, `u_clk_wiz_0 = 0.104 W`.
- Full: `u_bdd = 0.004 W`, `u_CNN2D = 0.051 W`, `u_clk_wiz_0 = 0.104 W`.

The totals are estimated on-chip powers, not board measurements.  The Low
confidence rating is material and is repeated in the manuscript/repository.
""".format(md_table(["Boundary", "Total", "Dynamic", "Static", "Clocks", "Logic", "Signals", "BRAM", "DSP", "I/O", "Activity file", "Confidence", "Report", "SHA-256"], evidence_rows))
    (OUT / "POWER_REPORT_EVIDENCE.md").write_text(evidence, encoding="utf-8")

    boundary = """# Power and Energy Boundary Definition

## Runnable stage boundaries

- **CDD-only** contains the PLL/reset synchronizer, streaming `bdd` CDD, frame
  controller, and pixel controller.  It contains no CNN or voter logic.
- **CNN-only** contains the PLL/reset synchronizer and `CNN2D`, with an
  independent `cnn_start` input.  It contains no CDD or voter logic.
- **Full accepted path** contains one PLL, CDD, CNN, and the registered 5-of-3
  output voter.  Its latency ends at `fall_alarm_valid`, not at the raw score.

The PLL is required in each standalone implementation to preserve the same
external-100-MHz to internal-100-MHz clock-management boundary as the complete
accelerator.  Consequently, standalone totals are valid runnable-design
estimates but **must not be added**: doing so would duplicate PLL and static
power.  The hierarchy-only 0.004-W CDD value is not a runnable CDD total.

## Energy convention

Every Fig. 7 energy bar uses total on-chip energy, `P_total x active processing
latency`, including device static during that interval.  Each decision consumes
16 RDMs.  Inter-window idle/acquisition energy is excluded.  The workload
average is an analytical path-weighted value:

`E_avg = [(1-p) E_CDD,total + p E_full,total] / 16`, with `p=3439/8055`.

`E_full` already contains CDD, CNN, and voter.  CNN-only is shown only because
an independent implemented power report exists; it is not used in `E_avg`.

## Latency convention

- CDD-only: end of the first completed RDM through CDD trigger, 465.030 us.
- CNN-only: accepted CNN input start through raw valid score, 2.305620 ms.
- Full: common `LATENCY_START` through registered voter-valid output,
  2.770680 ms.
- Voter update: one 100-MHz cycle (10 ns) after raw score valid.
- Voting warm-up: first four valid outputs are passed raw; the first complete
  5-of-3 decision occurs on the fifth valid CNN output.  Invalid/CDD-rejected
  gaps hold history and create no vote.  Wall-clock event delay therefore
  depends on accepted-event spacing and is not equated to processing latency.
"""
    (OUT / "POWER_ENERGY_BOUNDARY_DEFINITION.md").write_text(boundary, encoding="utf-8")

    decision = """# Power and Energy Gold Decision

## Decision

The manuscript gold basis is the complete voting-inclusive Vivado 2025.1
ZC702 implementation: **0.265 W total**, **0.159 W dynamic**, **0.105 W device
static**, **2.770680 ms/window**, and **45.89 uJ/RDM**.  The sequence-specific
analytical workload average is **23.14 uJ/RDM** at `p=3439/8055`.

For transparent stage reporting, CDD-only is **0.213 W / 465.030 us / 6.19
uJ/RDM**, while CNN-only is **0.269 W / 2.305620 ms / 38.76 uJ/RDM**.  These
standalone totals include their own PLL/static terms and are not additive.

## Rejected interpretations

- `0.11 W` is not the total power of the standalone CDD design and must not be
  used for total energy.  The new report gives 0.107 W dynamic and 0.106 W
  static, totaling 0.213 W.
- `u_bdd = 0.004 W` is a hierarchy dynamic estimate, not board or standalone
  CDD power.
- `E_full - E_CDD` is an accepted-path incremental energy, not CNN-only energy.
- No power number is a board measurement or workload-averaged continuous-trace
  measurement; all are Low-confidence vectorless Vivado estimates.
- The historical Vivado 2018.3 Virtex-7 project is archival evidence only.

At 10% NN activation the analytical value is **10.16 uJ/RDM**, so it does not
fall below 9.8 uJ/RDM.  The arithmetic crossover is **9.09%**, subject to the
different input/processing boundaries of the compared prior work.
"""
    (OUT / "POWER_ENERGY_GOLD_DECISION.md").write_text(decision, encoding="utf-8")

    with (OUT / "calculation_ledger.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(["quantity", "formula", "unrounded_result", "unit", "display"])
        writer.writerows(ledger_rows)

    print("PASS: numeric ledger rebuilt and evidence inputs validated")


if __name__ == "__main__":
    main()
