# GPUs · proxmox-gpu

2 × NVIDIA RTX PRO 6000 Blackwell Server Edition (96 GB) usadas desde **LXC** con el driver en el host. Montado el 2026-12-03.

## Estado

| nvidia-smi | PCI | Modo | Uso |
| --- | --- | --- | --- |
| GPU 0 | `d3:00.0` | Entera, 96 GB | Libre |
| GPU 1 | `d4:00.0` | MIG 4 × `1g.24gb` (GI 3, 4, 5, 6) | Libres |

> ⚠️ **El driver puede numerar `/dev/nvidiaN` y los nodos MIG `/dev/nvidia-caps/nvidia-capN` de forma distinta en cada arranque** (visto el 2026-12-03: la `d4` fue `/dev/nvidia0` en un arranque y `/dev/nvidia1` en el siguiente). El índice de nvidia-smi sí es estable (orden PCI). Por eso **no se ponen `devN` a mano**: se usa `lxc-gpu-attach`, que guarda la asignación por índice y la recalcula en cada arranque.

| Elemento | Valor |
| --- | --- |
| Driver | 620.70.10, módulos *open*, DKMS (`nvidia-kernel-open-dkms`), CUDA 13.5 |
| Fijado de versión | `nvidia-driver-pinning-620.70.10`, en el host y en cada LXC (deben coincidir) |
| Repo | `https://developer.download.nvidia.com/compute/cuda/repos/debian13/x86_64/` (`cuda-keyring`) |
| Potencia / enlace | 600 W (máximo), PCIe Gen5 x16, ECC on, persistencia on |
| Topología | Las dos en NUMA 1 (CPUs 36-71, 108-143), entre ellas `PIX` (mismo switch PCIe) |
| `nouveau` | Bloqueado en `/etc/modprobe.d/blacklist-nouveau.conf` |

### Prueba de carga (2026-12-03)

`dcgmproftester13 -i 0 -t 1004 -d 60 --target-max-value` sobre la GPU 0 entera:

| Métrica | Valor |
| --- | --- |
| Tensor cores | ~380 TFLOPS sostenidos |
| Potencia | 600 W (limitada por el *power cap*, motivo `0x4`) |
| Reloj SM | ~2.2 GHz (máx. 2.43 GHz) |
| Temperatura | 65 °C máx. |

Dentro de un LXC con una instancia `1g.24gb`: CUDA reserva 20 GiB y escribe a ~384 GB/s.

## MIG

La distribución se aplica en cada arranque con `gpu-mig.service` (antes de `pve-guests`, así los LXC ya la encuentran):

| Archivo | Qué es |
| --- | --- |
| `/etc/default/gpu-mig` | Distribución: una línea `índice:perfiles` por GPU. Vacío = GPU entera |
| `/usr/local/sbin/gpu-mig-apply` | Aplica la distribución, crea los nodos `/dev/nvidia-caps/*` y ejecuta `lxc-gpu-attach sync` |
| `/etc/systemd/system/gpu-mig.service` | Lo ejecuta al arrancar |

Perfiles de la RTX PRO 6000 Blackwell:

| Perfil | Instancias | Memoria | SMs |
| --- | --- | --- | --- |
| `1g.24gb` | 4 | 23.6 GiB | 46 |
| `2g.48gb` | 2 | 47.4 GiB | 94 |
| `4g.96gb` | 1 | 95.1 GiB | 188 |

Hay variantes `+gfx` (con gráficos), `+me` y `-me` (con o sin codificadores de vídeo).

**Cambiar la distribución** (sin LXC usando esa GPU):

```bash
vi /etc/default/gpu-mig        # p. ej. "1:2g.48gb,2g.48gb" o "0:1g.24gb,1g.24gb,1g.24gb,1g.24gb"
systemctl restart gpu-mig
nvidia-smi mig -lgi            # ver los GI ID nuevos
```

Recrear las instancias con la misma distribución mantiene los GI ID y los UUID.

## Dar una GPU a un LXC

Script `lxc-gpu-attach` en el host (fuente: [`scripts/lxc-gpu-attach`](../scripts/lxc-gpu-attach)):

```bash
lxc-gpu-attach <vmid> gpu 0         # GPU 0 entera
lxc-gpu-attach <vmid> mig 1 3       # instancia MIG GI 3 de la GPU 1
lxc-gpu-attach <vmid> none          # quitar
pct reboot <vmid>
```

Cada asignación queda en `/etc/default/gpu-assign` (`<vmid> gpu <índice>` o `<vmid> mig <índice> <GI>`). En cada arranque `gpu-mig.service` ejecuta `lxc-gpu-attach sync` antes de `pve-guests`, así cada LXC recibe los `/dev` de ese arranque. Si cambias la distribución MIG a mano, ejecuta también `lxc-gpu-attach sync` y reinicia los LXC afectados.

Dentro del LXC (Debian 13, sin privilegios, `nesting=1`):

```bash
curl -fsSLO https://developer.download.nvidia.com/compute/cuda/repos/debian13/x86_64/cuda-keyring_1.1-1_all.deb
dpkg -i cuda-keyring_1.1-1_all.deb && apt update
apt install nvidia-driver-pinning-620.70.10
apt install --no-install-recommends nvidia-driver-cuda   # solo userspace, sin módulo de kernel
systemctl disable --now nvidia-persistenced nvidia-powerd # no aplican dentro de un LXC
nvidia-smi -L
```

Un LXC con una instancia MIG solo ve esa instancia.

## Monitorización

| Componente | Dónde | Detalle |
| --- | --- | --- |
| DCGM 4.8 (`nvidia-dcgm`) | host | `datacenter-gpu-manager-4-cuda13` |
| dcgm-exporter 4.10.0 | host, `192.168.220.102:9400` | Compilado desde el código (NVIDIA no publica binario). `/usr/local/bin/dcgm-exporter`, métricas en `/etc/dcgm-exporter/counters.csv` (incluye *profiling*: SM, tensor, DRAM, FP16/32/64, PCIe), recogida cada 15 s |
| Prometheus | LXC `monitoring` | job `dcgm` |
| Grafana | LXC `monitoring` | **GPUs · proxmox-gpu** ([`grafana/dashboards/gpus.json`](../grafana/dashboards/gpus.json), generado con [`grafana/build_gpu_dashboard.py`](../grafana/build_gpu_dashboard.py)) y el dashboard oficial de dcgm-exporter |

En dcgm-exporter 4.10 las métricas llevan unidad en el nombre (`DCGM_FI_DEV_GPU_TEMP_CELSIUS`, `DCGM_FI_PROF_SM_UTIL_RATIO`…). Para las instancias MIG solo sirven las de *profiling* (`DCGM_FI_PROF_*`) y las de memoria: `GPU_UTIL` no se informa por instancia.

## Pendiente

- [ ] Actualizar el driver cuando cambie el kernel de Proxmox: DKMS recompila solo, pero hay que comprobar `dkms status` antes de reiniciar.
- [ ] Decidir la distribución MIG definitiva según el uso real.
