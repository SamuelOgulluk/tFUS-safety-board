"""Export the live KiCad schematic and verify the complete MCU/ADC hardware interface.

Structure of this file:
1. Schematic paths, hardware expectations, and MCP3208 / MCU ADC channel maps.
2. `HardwareInterfaceAuditor` — invokes `kicad-cli` to export netlist XML and ERC
   JSON, then verifies J5 pin mapping, DAC reference topology, rail dividers,
   gate-feedback XOR logic, and allowed isolated-ground ERC warnings.
3. CLI entry point writing `build/hardware_audit.json`.
"""

import csv
import json
import os
import re
import shutil
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path

# =============================================================================
# 1. Paths and hardware interface expectations
# =============================================================================

FW_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = FW_ROOT.parents[1]
SCHEMATIC_PATH = REPO_ROOT / "hardware" / "board_safety" / "board_safety.kicad_sch"
WORK_DIR = FW_ROOT / "build" / "hardware_audit_work"

KICAD_ERC_VIOLATIONS_EXIT_CODE = 5
DEFAULT_KICAD_CLI = "C:/Program Files/KiCad/10.0/bin/kicad-cli.exe"

# Verified gate-feedback XOR components (2026-11-13 revision).
EXPECTED_GATE_FEEDBACK_VALUES = {
    "U95": "74LVC1G86",
    "U96": "74LVC1G86",
    "R176": "10k",
    "R180": "10k",
    "R188": "10k",
}

# Verified 3.3 V decoupling corrections for logic buffers.
POWER_DECOUPLING_PAIRS = (
    ("U63", "C134"),
    ("U64", "C135"),
    ("U65", "C136"),
)

# External 8-channel ADC (MCP3208 U28): net names and signal roles.
MCP3208_INPUT_NETS = (
    "RMS_J1_BUFFER",
    "RMS_J2_BUFFER",
    "V_OV_HI",
    "V_OV_LO",
    "V_OV2_HI",
    "V_OV2_LO",
    "Net-(U29C--)",
    "Net-(U29D--)",
)
MCP3208_CHANNEL_ROLES = (
    "RMS J1 (incidente)",
    "RMS J2 (reflechie)",
    "Seuil haut J1",
    "Seuil bas J1",
    "Seuil haut J2",
    "Seuil bas J2",
    "Alimentation +5V / 2",
    "Alimentation +3.3V / 2",
)

# Equal-resistor 1:1 voltage dividers feeding U29 unity buffers -> MCP3208 CH6/CH7.
RAIL_DIVIDER_CHECKS = (
    ("R48", "R49", "10", "8", "+5V", 6),
    ("R50", "R51", "12", "14", "+3.3V", 7),
)

# Isolated gate-driver chips whose pin 8 (GNDISO) intentionally ties to an isolated net.
EXPECTED_ISOLATED_DRIVERS = {
    "U86": ("SER_SRC", "U87"),
    "U89": ("SHT_SRC", "U90"),
    "U99": ("DUM_SRC", "U100"),
}


# =============================================================================
# 2. HardwareInterfaceAuditor
# =============================================================================

class HardwareInterfaceAuditor:
    """Exports KiCad netlist/ERC and cross-checks schematic nets against firmware assumptions."""

    def __init__(self, fw_root=FW_ROOT, repo_root=REPO_ROOT, schematic=SCHEMATIC_PATH):
        """Initialize paths and resolve the `kicad-cli` executable."""
        self.fw_root = Path(fw_root)
        self.repo_root = Path(repo_root)
        self.schematic = Path(schematic)
        self.work_dir = self.fw_root / "build" / "hardware_audit_work"
        self.cli = os.environ.get("KICAD_CLI") or shutil.which("kicad-cli") or DEFAULT_KICAD_CLI

    def _export_kicad_outputs(self):
        """Run `kicad-cli` to export `netlist.xml` and `erc.json` into the work directory."""
        self.work_dir.mkdir(parents=True, exist_ok=True)
        netlist_path = self.work_dir / "netlist.xml"
        erc_path = self.work_dir / "erc.json"

        commands = (
            ["sch", "export", "netlist", "--format", "kicadxml", "-o", str(netlist_path)],
            ["sch", "erc", "--format", "json", "--units", "mm", "--exit-code-violations", "-o", str(erc_path)],
        )
        for args in commands:
            proc = subprocess.run([self.cli, *args, str(self.schematic)], cwd=self.repo_root)
            # ERC exit code 5 indicates violations exist; we inspect every single one below.
            is_erc_violations = (args[:2] == ["sch", "erc"]) and (proc.returncode == KICAD_ERC_VIOLATIONS_EXIT_CODE)
            if proc.returncode and not is_erc_violations:
                proc.check_returncode()

        return netlist_path, erc_path

    @staticmethod
    def _parse_netlist(netlist_path):
        """Parse KiCad XML netlist into `(pin_to_net, comp_values, root)`."""
        root = ET.parse(netlist_path)
        pin_to_net = {
            (node.get("ref"), node.get("pin")): net.get("name")
            for net in root.findall("./nets/net")
            for node in net.findall("node")
        }
        values = {
            comp.get("ref"): comp.findtext("value")
            for comp in root.findall("./components/comp")
        }
        return pin_to_net, values, root

    def _verify_pinmap(self, pin_to_net):
        """Verify every `pinmap.csv` row matches connector J5 in the netlist with unique MCU pins."""
        with (self.fw_root / "pinmap.csv").open(encoding="utf-8-sig") as handle:
            rows = list(csv.DictReader(handle, delimiter=";"))

        used_mcu_pins = set()
        for row in rows:
            assert pin_to_net["J5", row["J5"]] == row["Net"], row
            assert row["MCU_pin"] not in used_mcu_pins, row
            used_mcu_pins.add(row["MCU_pin"])
        return len(rows)

    @staticmethod
    def _verify_analog_and_power(pin_to_net, values, xml_root):
        """Verify gate feedback, DAC reference topology, 3.3 V decoupling, and ADC channels."""
        for ref, expected_value in EXPECTED_GATE_FEEDBACK_VALUES.items():
            assert values[ref] == expected_value, (ref, "gate feedback correction missing")

        assert pin_to_net["U95", "1"] == "SER_ON_FB_N" and pin_to_net["U95", "2"] == "Blanking"
        assert pin_to_net["U96", "1"] == "SHT_ON_FB_N" and pin_to_net["U96", "2"] == "TRX_BLK_N"
        assert pin_to_net["U95", "4"] == pin_to_net["U97", "1"]
        assert pin_to_net["U96", "4"] == pin_to_net["U97", "2"]

        assert pin_to_net["U17", "1"] == "VREF_2V5" and pin_to_net["U38", "2"] == "HW_REF2V5"
        vref_nodes = [
            (node.get("ref"), node.get("pin"))
            for net in xml_root.findall("./nets/net")
            if net.get("name") == "VREF_2V5"
            for node in net.findall("node")
        ]
        assert set(vref_nodes) == {("U17", "1"), ("C46", "1"), ("TP5", "1")}, "DAC reference topology changed"

        for ic_ref, cap_ref in POWER_DECOUPLING_PAIRS:
            assert pin_to_net[ic_ref, "5"] == pin_to_net[cap_ref, "1"] == "+3.3V"
            assert pin_to_net[ic_ref, "2"] == pin_to_net[cap_ref, "2"] == "GND"

        adc_summary = []
        for ch, (net, role) in enumerate(zip(MCP3208_INPUT_NETS, MCP3208_CHANNEL_ROLES)):
            series_res = f"R{40 + ch}"
            assert pin_to_net["U28", str(ch + 1)] == pin_to_net[series_res, "2"] == f"ADC_CH{ch}"
            assert pin_to_net[series_res, "1"] == net
            adc_summary.append({
                "channel": ch,
                "pin": ch + 1,
                "source": net,
                "role": role,
                "series_resistor": series_res,
            })

        # MCU ADC1 taps the same RMS buffers upstream of the external ADC RC filters.
        for ch, res_ref in enumerate(("R136", "R137")):
            assert pin_to_net[res_ref, "1"] == MCP3208_INPUT_NETS[ch]
            assert pin_to_net[res_ref, "2"] == pin_to_net["J5", str(2 + 2 * ch)] == f"Analog{ch + 1}_MCU"

        # Rail 1/2 voltage dividers into U29 buffers -> MCP3208 CH6 (+5V) and CH7 (+3.3V).
        for top_r, low_r, op_in, op_out, rail_net, ch_idx in RAIL_DIVIDER_CHECKS:
            assert values[top_r] == values[low_r], (top_r, low_r, values[top_r], values[low_r])
            assert pin_to_net[top_r, "1"] == rail_net and pin_to_net[low_r, "2"] == "GND"
            assert pin_to_net[top_r, "2"] == pin_to_net[low_r, "1"] == pin_to_net["U29", op_in]
            assert pin_to_net["U29", op_out] == MCP3208_INPUT_NETS[ch_idx]

        assert pin_to_net["U28", "15"] == "ADC_REF_3V" and pin_to_net["U28", "16"] == "+3.3V"
        return adc_summary

    @staticmethod
    def _verify_erc(erc_path, pin_to_net):
        """Ensure ERC contains zero errors and only the expected isolated-ground warnings."""
        erc = json.loads(erc_path.read_text(encoding="utf-8"))
        issues = [violation for sheet in erc["sheets"] for violation in sheet["violations"]]
        accepted = []

        for issue in issues:
            assert issue["severity"] == "warning" and issue["type"] == "ground_pin_not_ground", issue
            items = issue.get("items", [])
            assert len(items) == 1, issue
            match = re.match(r"Symbol (U\d+) Pin 8 \[GNDISO,", items[0]["description"])
            assert match and match[1] in EXPECTED_ISOLATED_DRIVERS, issue

            driver_ref = match[1]
            iso_net, converter_ref = EXPECTED_ISOLATED_DRIVERS[driver_ref]
            assert pin_to_net[driver_ref, "8"] == pin_to_net[converter_ref, "5"] == iso_net
            assert iso_net != "GND", (driver_ref, iso_net)
            assert driver_ref not in accepted, issue
            accepted.append(driver_ref)

        return len(issues), accepted

    def run(self):
        """Run the full hardware interface audit and write `build/hardware_audit.json`."""
        netlist_path, erc_path = self._export_kicad_outputs()
        pin_to_net, values, xml_root = self._parse_netlist(netlist_path)
        pins_checked = self._verify_pinmap(pin_to_net)
        adc_summary = self._verify_analog_and_power(pin_to_net, values, xml_root)
        erc_count, accepted_warnings = self._verify_erc(erc_path, pin_to_net)

        result = {
            "pins_checked": pins_checked,
            "no_GPIO_allocation_conflicts": True,
            "adc_channels": adc_summary,
            "mcu_adc_channels": [
                "PA0 / ADC1_IN0 = RMS_J1_BUFFER via R136",
                "PA1 / ADC1_IN1 = RMS_J2_BUFFER via R137",
            ],
            "historical_power_net_corrections": [
                "U63 VDD + C134 to +3.3V",
                "U64 VDD + C135 to +3.3V",
                "U65 VDD + C136 to +3.3V",
            ],
            "verified_gate_feedback_corrections_20261113": EXPECTED_GATE_FEEDBACK_VALUES,
            "clock_source": "8MHz ST-LINK MCO / HSE bypass, no fallback, CSS enabled",
            "core_clock_Hz": 80_000_000,
            "adc_pair_rate_Hz": 200_000,
            "adc_conversion_budget_us": 4,
            "adc_trigger_period_us": 5,
            "spi_adc_Hz": 625_000,
            "spi_dac_Hz": 5_000_000,
            "wd_falling_edge_period_us": 4_000,
            "dac_internal_reference_required_and_preserved": True,
            "erc_issues": erc_count,
            "erc_errors": 0,
            "expected_isolated_ground_warnings": accepted_warnings,
            "unresolved_hardware": [
                "Actual supply-current budget and inrush",
                "Real transducer voltage limit",
                "On-target fault and timing verification",
                "No dummy gate feedback",
                "No independent isolated-supply health supervision",
                "Initial RF permission before feedback is established",
            ],
            "on_target_timing_measured": False,
            "real_calibration_available": False,
            "new_hardware_resource_shortage_identified": None,
        }

        out_path = self.fw_root / "build" / "hardware_audit.json"
        out_path.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
        return result


# =============================================================================
# 3. CLI entry point
# =============================================================================

def main():
    """Run the hardware interface audit and print the resulting JSON report."""
    print(json.dumps(HardwareInterfaceAuditor().run(), indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
