#!/usr/bin/env python3
"""Summarize a run-bench.sh results directory into a Markdown table.

    python3 summarize.py /opt/bench/results/<run>      > summary.md
"""
import json
import pathlib
import sys

run = pathlib.Path(sys.argv[1])
rows = []
for f in sorted(run.glob("*/*.json")):
    d = json.loads(f.read_text())
    scen = f.parent.name
    wl, c = f.stem.rsplit("-c", 1)
    rows.append({
        "scenario": scen, "workload": wl, "c": int(c),
        "ok": d.get("completed", 0), "n": d.get("num_prompts", d.get("completed", 0)),
        "out_tps": d.get("output_throughput", 0.0),
        "tot_tps": d.get("total_token_throughput", 0.0),
        "ttft50": d.get("median_ttft_ms", 0.0), "ttft99": d.get("p99_ttft_ms", 0.0),
        "tpot50": d.get("median_tpot_ms", 0.0), "tpot99": d.get("p99_tpot_ms", 0.0),
    })

rows.sort(key=lambda r: (r["workload"], r["scenario"], r["c"]))
print(f"Run: `{run.name}`\n")
env = run / "env.txt"
if env.exists():
    print("```\n" + env.read_text().strip() + "\n```\n")
for wl in sorted({r["workload"] for r in rows}):
    print(f"### {wl}\n")
    print("| Escenario | Concurrencia | OK | Tokens salida/s | Tokens totales/s | TTFT p50 / p99 (ms) | TPOT p50 / p99 (ms) | Tokens/s por usuario |")
    print("| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
    for r in (r for r in rows if r["workload"] == wl):
        per_user = 1000 / r["tpot50"] if r["tpot50"] else 0
        print(f"| {r['scenario']} | {r['c']} | {r['ok']}/{r['n']} | {r['out_tps']:,.0f} | {r['tot_tps']:,.0f} "
              f"| {r['ttft50']:,.0f} / {r['ttft99']:,.0f} | {r['tpot50']:.1f} / {r['tpot99']:.1f} | {per_user:,.0f} |")
    print()
