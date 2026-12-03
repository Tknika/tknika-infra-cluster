# TKNIKA · infra / cluster

Documentación y configuración del Proxmox **proxmox-gpu** de TKNIKA y de su conexión con Claude Code mediante MCP.

## Proxmox

Inventario detallado (hardware, GPUs, discos, red, cargas): [inventory.md](inventory.md).

| Elemento | Valor |
| --- | --- |
| Nodo | `proxmox-gpu` (nombre interno `proxmox-gpu.lan`) |
| Acceso web / API | `https://proxmox-gpu.tknika.nb:8006` |
| Red | El nombre resuelve a IPv6 (`fd61:2587:eaf9:cea6:3000:2871:6a58:e5d8`). La IPv4 interna `192.168.220.102` no es accesible desde el portátil. |
| Versión | Proxmox VE 9.3.1, nodo único (sin clúster) |
| Hardware | 144 CPU, 503 GiB RAM |
| Almacenamiento | `local` (dir) y `local-zfs` (zfspool), 858 GiB cada uno sobre el mismo pool |
| Estado inicial (2026-12-03) | Sin VMs ni contenedores |
| Certificado | Firmado por la CA propia del clúster (*PVE Cluster Manager CA*), válido del 2026-12-01 al 2028-11-30. Sus SAN **no** incluyen `proxmox-gpu.tknika.nb` (ver [Pendiente](#pendiente)). |

## MCP de Proxmox

Servidor [`proxmox-mcp-plus`](https://pypi.org/project/proxmox-mcp-plus/), lanzado con `uvx` por Claude Code (transporte `stdio`).

| Elemento | Valor |
| --- | --- |
| Ámbito en Claude Code | **Proyecto** (`.mcp.json` en la raíz de este repo). Tiene prioridad sobre el MCP `proxmox` de ámbito usuario (el Proxmox anterior, `192.168.136.238`), así que dentro de este repo `proxmox` es **proxmox-gpu**. |
| Autenticación | Token de API `root@pam!claude-mcp`, *Privilege Separation* desactivado (mismos permisos que `root@pam`) |
| TLS | `verify_ssl: false` de forma **provisional**. `proxmox-mcp-plus` se niega a arrancar así salvo con `security.dev_mode: true`, que solo levanta esa comprobación. |
| Comandos en VMs | Desactivados (`command_policy.mode: deny_all`) |

```
Claude Code ──(stdio)──> uvx proxmox-mcp-plus ──(HTTPS :8006 + token)──> proxmox-gpu.tknika.nb
```

### Archivos

```
.mcp.json                        # registro del MCP para este proyecto (se versiona, sin secretos)
mcp/proxmox/
├── config.example.json          # plantilla sin secretos (se versiona)
├── config.json                  # config real con el token (NO se versiona, chmod 600)
├── proxmox_mcp.log              # log del servidor (generado, no se versiona)
└── proxmox-jobs.sqlite3*        # estado de jobs asíncronos (generado, no se versiona)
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

## Pendiente

- [ ] **SSL**: emitir un certificado para `pveproxy` firmado por la CA del clúster que incluya `proxmox-gpu.tknika.nb` en los SAN, copiar `pve-root-ca.pem` a `mcp/proxmox/`, y pasar a `verify_ssl: true` con `REQUESTS_CA_BUNDLE`. Volver a poner entonces `dev_mode: false`.
