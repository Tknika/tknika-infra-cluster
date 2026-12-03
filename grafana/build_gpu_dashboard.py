#!/usr/bin/env python3
"""Generate grafana/dashboards/gpus.json: GPU and MIG dashboard for proxmox-gpu (dcgm-exporter 4.10 metric names)."""
import json
import pathlib

DS = {"type": "prometheus", "uid": "prometheus"}
# Whole GPUs have no GPU_I_* labels; MIG instances carry GPU_I_PROFILE and GPU_I_ID.
LEGEND = "GPU {{gpu}} {{GPU_I_PROFILE}} {{GPU_I_ID}}"
SEL = 'instance="proxmox-gpu"'

panels = []
y = 0


def row(title):
    global y
    panels.append({"type": "row", "title": title, "collapsed": False,
                   "gridPos": {"h": 1, "w": 24, "x": 0, "y": y}, "panels": []})
    y += 1


def ts(title, expr, unit, x, w=12, h=8, legend=LEGEND, maxv=None, desc=""):
    p = {
        "type": "timeseries", "title": title, "description": desc, "datasource": DS,
        "gridPos": {"h": h, "w": w, "x": x, "y": y},
        "targets": [{"datasource": DS, "expr": expr, "legendFormat": legend, "refId": "A"}],
        "fieldConfig": {"defaults": {"unit": unit, "min": 0,
                                     "custom": {"lineWidth": 1, "fillOpacity": 10, "showPoints": "never"}},
                        "overrides": []},
        "options": {"legend": {"displayMode": "table", "placement": "right", "calcs": ["lastNotNull", "max"]},
                    "tooltip": {"mode": "multi", "sort": "desc"}},
    }
    if maxv is not None:
        p["fieldConfig"]["defaults"]["max"] = maxv
    panels.append(p)


def stat(title, expr, unit, x, w=4, h=4, legend="GPU {{gpu}}", thresholds=None, maxv=None):
    steps = thresholds or [{"color": "green", "value": None}]
    p = {
        "type": "stat", "title": title, "datasource": DS,
        "gridPos": {"h": h, "w": w, "x": x, "y": y},
        "targets": [{"datasource": DS, "expr": expr, "legendFormat": legend, "refId": "A", "instant": True}],
        "fieldConfig": {"defaults": {"unit": unit, "thresholds": {"mode": "absolute", "steps": steps}},
                        "overrides": []},
        "options": {"colorMode": "background", "graphMode": "none", "textMode": "value_and_name",
                    "reduceOptions": {"calcs": ["lastNotNull"]}},
    }
    if maxv is not None:
        p["fieldConfig"]["defaults"]["max"] = maxv
    panels.append(p)


# --- Overview -------------------------------------------------------------
row("Resumen")
stat("Temperatura", f"DCGM_FI_DEV_GPU_TEMP_CELSIUS{{{SEL}}}", "celsius", 0, w=6,
     thresholds=[{"color": "green", "value": None}, {"color": "yellow", "value": 75}, {"color": "red", "value": 85}])
stat("Potencia", f"DCGM_FI_DEV_BOARD_POWER_WATTS{{{SEL}}}", "watt", 6, w=6,
     thresholds=[{"color": "green", "value": None}, {"color": "yellow", "value": 500}, {"color": "red", "value": 580}])
stat("Memoria usada (GPU entera)",
     f'sum by (gpu) (DCGM_FI_DEV_FB_USED_BYTES{{{SEL}}}) / sum by (gpu) (DCGM_FI_DEV_FB_CAPACITY_BYTES{{{SEL}}})',
     "percentunit", 12, w=6, maxv=1,
     thresholds=[{"color": "green", "value": None}, {"color": "yellow", "value": 0.8}, {"color": "red", "value": 0.95}])
stat("Reloj SM", f"DCGM_FI_DEV_SM_CLOCK_HERTZ{{{SEL}}}", "hertz", 18, w=6)
y += 4

# --- Utilisation (profiling metrics work per MIG instance) -----------------
row("Uso de cómputo (por GPU e instancia MIG)")
ts("Graphics engine activo", f"DCGM_FI_PROF_GR_ENGINE_UTIL_RATIO{{{SEL}}}", "percentunit", 0, maxv=1,
   desc="Fracción de tiempo con algún kernel en ejecución. Funciona por instancia MIG (GPU_UTIL no).")
ts("SMs activos", f"DCGM_FI_PROF_SM_UTIL_RATIO{{{SEL}}}", "percentunit", 12, maxv=1,
   desc="Fracción de ciclos con al menos un warp en los SMs. Cerca de 1 = GPU aprovechada.")
y += 8
ts("Tensor cores activos", f"DCGM_FI_PROF_TENSOR_UTIL_RATIO{{{SEL}}}", "percentunit", 0, maxv=1)
ts("Ocupación de SMs", f"DCGM_FI_PROF_SM_OCCUPANCY_RATIO{{{SEL}}}", "percentunit", 12, maxv=1,
   desc="Warps residentes respecto al máximo posible.")
y += 8
ts("Memoria (DRAM) activa", f"DCGM_FI_PROF_DRAM_UTIL_RATIO{{{SEL}}}", "percentunit", 0, maxv=1)
ts("Pipes FP16 / FP32 / FP64",
   f'label_replace(DCGM_FI_PROF_FP16_UTIL_RATIO{{{SEL}}}, "pipe", "FP16", "", "") or '
   f'label_replace(DCGM_FI_PROF_FP32_UTIL_RATIO{{{SEL}}}, "pipe", "FP32", "", "") or '
   f'label_replace(DCGM_FI_PROF_FP64_UTIL_RATIO{{{SEL}}}, "pipe", "FP64", "", "")',
   "percentunit", 12, maxv=1, legend="{{pipe}} GPU {{gpu}} {{GPU_I_PROFILE}} {{GPU_I_ID}}")
y += 8

# --- Memory ---------------------------------------------------------------
row("Memoria de GPU")
ts("Memoria usada", f"DCGM_FI_DEV_FB_USED_BYTES{{{SEL}}}", "bytes", 0)
ts("Memoria usada (%)",
   f"DCGM_FI_DEV_FB_USED_BYTES{{{SEL}}} / DCGM_FI_DEV_FB_CAPACITY_BYTES{{{SEL}}}", "percentunit", 12, maxv=1)
y += 8

# --- Power, thermals, PCIe ------------------------------------------------
row("Potencia, temperatura y PCIe")
ts("Potencia (límite 600 W)", f"DCGM_FI_DEV_BOARD_POWER_WATTS{{{SEL}}}", "watt", 0, w=8, legend="GPU {{gpu}}", maxv=600)
ts("Temperatura", f"DCGM_FI_DEV_GPU_TEMP_CELSIUS{{{SEL}}}", "celsius", 8, w=8, legend="GPU {{gpu}}")
ts("Relojes", f"DCGM_FI_DEV_SM_CLOCK_HERTZ{{{SEL}}}", "hertz", 16, w=8, legend="SM GPU {{gpu}}")
y += 8
ts("PCIe TX", f"DCGM_FI_PROF_PCIE_TX_BYTES_PER_SECOND{{{SEL}}}", "Bps", 0, legend="GPU {{gpu}}")
ts("PCIe RX", f"DCGM_FI_PROF_PCIE_RX_BYTES_PER_SECOND{{{SEL}}}", "Bps", 12, legend="GPU {{gpu}}")
y += 8

dashboard = {
    "uid": "proxmox-gpu-gpus",
    "title": "GPUs · proxmox-gpu",
    "tags": ["gpu", "dcgm", "mig"],
    "timezone": "browser",
    "refresh": "15s",
    "time": {"from": "now-1h", "to": "now"},
    "schemaVersion": 39,
    "panels": panels,
    "templating": {"list": []},
}

out = pathlib.Path(__file__).parent / "dashboards" / "gpus.json"
out.parent.mkdir(exist_ok=True)
out.write_text(json.dumps(dashboard, indent=2, ensure_ascii=False) + "\n")
print(f"wrote {out} ({len(panels)} panels)")
