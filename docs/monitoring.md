# Monitorización · LXC `monitoring`

Prometheus + Grafana en un LXC para ver las métricas de `proxmox-gpu`. Montado el 2026-12-03.

```
proxmox-gpu (host, 192.168.220.102)
├── node_exporter :9100            métricas del host (CPU, RAM, ZFS, NVMe, red)
└── LXC 100 "monitoring" (192.168.220.110)
    ├── Prometheus    127.0.0.1:9090   scrape cada 15 s, retención 30 días
    ├── pve-exporter  127.0.0.1:9221   métricas de Proxmox por API
    └── Grafana       :3000            dashboards
```

## LXC

| Elemento | Valor |
| --- | --- |
| VMID / nombre | `100` / `monitoring` |
| SO | Debian 13 (`debian-13-standard_13.6-1`) |
| Recursos | 2 vCPU, 4 GiB RAM, 512 MiB swap, 32 GB en `local-zfs` |
| Tipo | Sin privilegios, `nesting=1` (lo pide el systemd 257 de Debian 13), arranca con el nodo |
| Red | `vmbr0`, `192.168.220.110/24`, gw `192.168.220.1`. Sin IPv6 (la LAN no tiene) |
| DNS | `1.1.1.1`, `9.9.9.9`. El del host es el de NetBird (`100.84.124.98`) y no responde desde la LAN |
| apt | `Acquire::ForceIPv4` en `/etc/apt/apt.conf.d/99force-ipv4` |

## Componentes

| Componente | Dónde | Instalación | Config |
| --- | --- | --- | --- |
| node_exporter 1.9 | host | `apt install prometheus-node-exporter` | `/etc/default/prometheus-node-exporter`: escucha solo en `192.168.220.102:9100` (no en NetBird) |
| Prometheus 2.53 | LXC | paquete Debian | `/etc/prometheus/prometheus.yml`, `/etc/default/prometheus` (30d, solo localhost) |
| pve-exporter | LXC | venv en `/opt/pve-exporter` (no está en Debian 13) | `/etc/prometheus-pve-exporter/pve.yml` (token, `640 root:pve-exporter`), unit `prometheus-pve-exporter.service` |
| Grafana 13.3 | LXC | repo `apt.grafana.com` | datasource y dashboards provisionados en `/etc/grafana/provisioning/` |

### Usuario de Proxmox para el exporter

`monitoring@pve` con rol `PVEAuditor` en `/` (solo lectura) y token `monitoring@pve!exporter` (sin *privilege separation*, hereda el rol). El valor del token solo está en `pve.yml` dentro del LXC.

El exporter conecta a `https://192.168.220.102:8006` **verificando SSL**: esa IP sí está en el certificado, y la CA del clúster está instalada en el LXC (`/usr/local/share/ca-certificates/pve-root-ca.crt`).

### Prometheus: jobs

| Job | Target | Qué da |
| --- | --- | --- |
| `node` | `192.168.220.102:9100` | Host: CPU, RAM, ZFS, discos, red |
| `pve` | `127.0.0.1:9221` → `192.168.220.102` | Nodo, VMs, LXC y storage vistos por Proxmox |
| `dcgm` | `192.168.220.102:9400` | GPUs e instancias MIG (dcgm-exporter en el host, ver [gpus.md](gpus.md)) |
| `prometheus` | `localhost:9090` | El propio Prometheus |

### Grafana

- Usuario `admin`. La contraseña se generó al instalar; cámbiala en el primer acceso.
- Datasource `Prometheus` (uid `prometheus`).
- Carpeta `proxmox-gpu`: **Node Exporter Full** (grafana.com 1860), **Proxmox via Prometheus** (grafana.com 10347), **GPUs · proxmox-gpu** (propio, en `grafana/dashboards/gpus.json`) y **NVIDIA DCGM Exporter Dashboard** (oficial de dcgm-exporter 4.10).

## Pendiente

- [ ] Acceso a Grafana desde fuera de la LAN (NetBird, ver README).
- [ ] SMART de los NVMe (`smartctl_exporter`) y alertas (Alertmanager).
