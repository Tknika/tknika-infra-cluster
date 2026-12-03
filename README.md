# TKNIKA · infra / cluster

Documentación y configuración del Proxmox **proxmox-gpu** de TKNIKA: un nodo con 2 × NVIDIA RTX PRO 6000 Blackwell, gestionado también desde Claude Code mediante MCP.

| Documento | Contenido |
| --- | --- |
| [inventory.md](inventory.md) | Hardware: CPU, RAM, GPUs, discos, red |
| [docs/gpus.md](docs/gpus.md) | Driver NVIDIA, MIG, dar GPUs a LXC, métricas de GPU |
| [docs/storage.md](docs/storage.md) | Pools ZFS (`rpool`, `data`), velocidades, montar modelos en LXC |
| [docs/monitoring.md](docs/monitoring.md) | LXC `monitoring`: Prometheus + Grafana |
| [host/](host/README.md) | Copia de los archivos de configuración añadidos al host |

## Proxmox

| Elemento | Valor |
| --- | --- |
| Nodo | `proxmox-gpu` (nombre interno `proxmox-gpu.lan`), nodo único sin clúster |
| Versión | Proxmox VE 9.3.1, kernel `7.0.14-31-pve`, UEFI |
| Hardware | 2 × EPYC 9365 (144 hilos), 503 GiB RAM, 2 × RTX PRO 6000 Blackwell 96 GB |
| Almacenamiento | `rpool` (espejo 2 × 960 GB): `local` y `local-zfs`. `data` (stripe de los 2 KIOXIA, **5.09 TiB, sin redundancia**, ~12 GB/s de lectura): storage `data` y `/data/models`. Ver [docs/storage.md](docs/storage.md) |
| Certificado | De la CA propia del clúster, válido hasta 2028-11-30. Sus SAN **no** incluyen `proxmox-gpu.tknika.nb` (ver [Pendiente](#pendiente)) |

## Acceso

| Vía | Detalle |
| --- | --- |
| Red | LAN `192.168.220.0/24` en `vmbr0` (host `.102`, gw `.1`). Sin IPv6 en la LAN |
| NetBird | El host es peer de NetBird (`wt0`, `100.84.124.98`, management `sartu.tknika.eus`). `proxmox-gpu.tknika.nb` resuelve a su IPv6 de NetBird. La LAN **no** es accesible por NetBird (aún no hay ruta) |
| Web / API | `https://proxmox-gpu.tknika.nb:8006` |
| SSH | `root@proxmox-gpu.tknika.nb`, con clave |
| DNS | El host usa el DNS de NetBird (`100.84.124.98`), que no responde desde la LAN: los LXC usan `1.1.1.1` / `9.9.9.9` |

### Usuarios y tokens de Proxmox

| Token | Rol | Para qué | Dónde está el secreto |
| --- | --- | --- | --- |
| `root@pam!claude-mcp` | root (sin *privsep*) | MCP de Claude Code | `mcp/proxmox/config.json` (local, no versionado) |
| `monitoring@pve!exporter` | `PVEAuditor` en `/` (solo lectura) | pve-exporter de Prometheus | `/etc/prometheus-pve-exporter/pve.yml` en el LXC 100 |

## Servicios

| VMID | Nombre | Tipo | IP | Qué es | Docs |
| --- | --- | --- | --- | --- | --- |
| 100 | `monitoring` | LXC | `192.168.220.110` | Prometheus + Grafana | [docs/monitoring.md](docs/monitoring.md) |

En el host también corren `prometheus-node-exporter` (`:9100`), `nvidia-dcgm`, `dcgm-exporter` (`:9400`) y `gpu-mig.service`. Ver [docs/gpus.md](docs/gpus.md).

## MCP de Proxmox

Servidor [`proxmox-mcp-plus`](https://pypi.org/project/proxmox-mcp-plus/), lanzado con `uvx` por Claude Code (transporte `stdio`).

| Elemento | Valor |
| --- | --- |
| Ámbito en Claude Code | **Proyecto** (`.mcp.json` en la raíz de este repo). Tiene prioridad sobre el MCP `proxmox` de ámbito usuario (el Proxmox anterior, `192.168.136.238`), así que dentro de este repo `proxmox` es **proxmox-gpu** |
| Autenticación | Token `root@pam!claude-mcp` |
| TLS | `verify_ssl: false` de forma **provisional**. `proxmox-mcp-plus` se niega a arrancar así salvo con `security.dev_mode: true`, que solo levanta esa comprobación |
| Comandos en VMs | Desactivados (`command_policy.mode: deny_all`) |

```
Claude Code ──(stdio)──> uvx proxmox-mcp-plus ──(HTTPS :8006 + token)──> proxmox-gpu.tknika.nb
```

### Puesta en marcha

1. Crear el token en el Proxmox (como root):
   ```bash
   pveum user token add root@pam claude-mcp --privsep 0
   ```
   Apuntar el `value`: solo se muestra una vez.
2. Copiar la plantilla y poner el valor del token:
   ```bash
   cp mcp/proxmox/config.example.json mcp/proxmox/config.json
   chmod 600 mcp/proxmox/config.json
   # editar auth.token_value
   ```
3. Abrir Claude Code en este directorio y aprobar el servidor `proxmox` de `.mcp.json` (o `/mcp` para reconectar).

## Estructura del repo

```
.mcp.json                     MCP de Proxmox para este proyecto
mcp/proxmox/                  config del MCP (config.json con el token: no versionado)
inventory.md                  inventario de hardware
docs/                         gpus.md, storage.md, monitoring.md
host/                         copia de los archivos de configuración del host
scripts/lxc-gpu-attach        dar una GPU o instancia MIG a un LXC (instalado en /usr/local/sbin)
grafana/                      dashboard de GPUs (y el script que lo genera) y dashboard oficial de DCGM
```

## Registro

| Fecha | Cambio |
| --- | --- |
| 2026-12-03 | MCP de Proxmox conectado a proxmox-gpu e inventario de hardware |
| 2026-12-03 | LXC 100 `monitoring` (Prometheus, pve-exporter, Grafana) y node_exporter en el host |
| 2026-12-03 | Driver NVIDIA 620.70.10, GPU 1 en MIG 4 × 1g.24gb, `lxc-gpu-attach`, DCGM y dashboard de GPUs. Prueba de carga: ~380 TFLOPS a 600 W |
| 2026-12-03 | Pool `data` (2 × KIOXIA en stripe, 5.09 TiB) y storage `data` en Proxmox |

## Pendiente

- [ ] **NetBird → LAN**: dar acceso a `192.168.220.0/24` (Grafana en `192.168.220.110:3000` y futuros LXC/VMs). Mientras tanto, túnel SSH: `ssh -L 3000:192.168.220.110:3000 root@proxmox-gpu.tknika.nb` y abrir `http://localhost:3000`.
- [ ] **SSL**: certificado para `pveproxy` firmado por la CA del clúster que incluya `proxmox-gpu.tknika.nb` en los SAN; copiar `pve-root-ca.pem` a `mcp/proxmox/`, pasar a `verify_ssl: true` con `REQUESTS_CA_BUNDLE` y volver a poner `dev_mode: false`.
- [ ] **Distribución MIG definitiva** según el uso real (ahora: GPU 0 entera, GPU 1 en 4 × 24 GB).
- [ ] **Grafana**: cambiar la contraseña de `admin`.
- [ ] Monitorización: SMART de los NVMe (`smartctl_exporter`) y alertas (Alertmanager).
