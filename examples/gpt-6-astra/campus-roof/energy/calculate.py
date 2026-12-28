"""Reproduce first-design screening calculations; standard library only."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent

def calculate():
    area, hdd, cdd, cop_h, cop_c = 2000.0, 3500.0, 600.0, 3.0, 3.5
    result = {}
    for scenario, u in [('baseline', 0.50), ('proposal', 0.20)]:
        qh = area * u * 24 * hdd / 1000
        qc = area * u * 24 * cdd / 1000
        eh, ec = qh / cop_h, qc / cop_c
        result[scenario] = dict(U_W_m2K=u, heating_thermal_kWh=qh,
            cooling_thermal_kWh=qc, heating_electricity_kWh=eh,
            cooling_electricity_kWh=ec, electricity_kWh=eh+ec,
            outdoor_heat_extracted_kWh=qh-eh, outdoor_heat_rejected_kWh=qc+ec)
    coefficient = area * 24 / 1000 * (hdd/cop_h + cdd/cop_c)
    saving = result['baseline']['electricity_kWh'] - result['proposal']['electricity_kWh']
    result['kpi'] = dict(target_kWh_per_year=16900, saving_kWh_per_year=saving,
        margin_kWh_per_year=saving-16900, arithmetic_target_pass=saving >= 16900,
        demonstrated_site_target_pass=False, status='conditional screening result; site performance unresolved',
        minimum_U_reduction_W_m2K=16900/coefficient,
        maximum_proposal_U_W_m2K=0.5-16900/coefficient,
        minimum_baseline_U_W_m2K=0.2+16900/coefficient)
    result['insulation'] = dict(added_R_m2K_W=1/0.2-1/0.5,
        conductivity_W_mK=0.04, thickness_m=0.12, volume_m3=240,
        density_kg_m3=120, installed_mass_kg=28800, added_dead_load_kg_m2=14.4)
    return result

if __name__ == '__main__':
    print(json.dumps(calculate(), indent=2, allow_nan=False))
