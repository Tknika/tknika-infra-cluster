# Archivos del host proxmox-gpu

Copia de los archivos que se han añadido o cambiado en el host, con la misma ruta que tienen allí.
`lxc-gpu-attach` está en [`../scripts/`](../scripts/lxc-gpu-attach) (en el host: `/usr/local/sbin/lxc-gpu-attach`).

| Archivo | Para qué | Docs |
| --- | --- | --- |
| `etc/modprobe.d/blacklist-nouveau.conf` | Bloquear `nouveau` para el driver de NVIDIA | [gpus.md](../docs/gpus.md) |
| `etc/default/gpu-mig` | Distribución MIG por GPU | [gpus.md](../docs/gpus.md) |
| `usr/local/sbin/gpu-mig-apply` | Aplica MIG, crea los nodos de dispositivo y sincroniza los LXC | [gpus.md](../docs/gpus.md) |
| `etc/systemd/system/gpu-mig.service` | Ejecuta lo anterior al arrancar, antes de `pve-guests` | [gpus.md](../docs/gpus.md) |
| `etc/systemd/system/dcgm-exporter.service` | Exporter de métricas de GPU en `:9400` | [gpus.md](../docs/gpus.md) |
| `etc/dcgm-exporter/counters.csv` | Métricas que exporta dcgm-exporter | [gpus.md](../docs/gpus.md) |
| `etc/default/prometheus-node-exporter` | node_exporter solo en la IP de la LAN | [monitoring.md](../docs/monitoring.md) |

`/etc/default/gpu-assign` (asignaciones de GPU a LXC) no se versiona: cambia con cada `lxc-gpu-attach`.
