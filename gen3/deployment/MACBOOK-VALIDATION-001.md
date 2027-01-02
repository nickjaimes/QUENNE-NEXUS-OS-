# Phase IX — Supervised MacBook validation 001
**QNX-PHASE-IX-MAC-001 · 2 January 2027 JST · v0.3.0-beta.6.2**

**Verdict: supervised virtual live boot passed (8/8 observed checkpoints).** The Founder operated an isolated VirtualBox guest on an actual Intel MacBook. Engineering reviewed the supplied photographs of host configuration, checksum, live desktop, launcher windows, and guest terminal. This is a supervised operator demonstration, not independent remote instrumentation or bare-metal certification.

The unchanged ISO SHA-256 matched the [firmware CI candidate](https://github.com/nickjaimes/QUENNE-NEXUS-OS-/actions/runs/53283924228): `2d7c239046a0abac3f376b141afd9b7e038c28e884601aec861e2341c99ed3ce`.

Host reported MacBookPro16,4, x86_64, 32 GiB RAM, macOS 26.7.5, VirtualBox 7.2.4r170995. VM: 8 GiB RAM, four vCPUs, 128 MiB video memory, EFI, VMSVGA, 3D off, all eight NICs disabled, optical ISO only; no hard disk attached. Shared folders list appeared empty.

| Check | Outcome |
| --- | --- |
| Host ISO SHA-256 comparison | Matched reference |
| UEFI live boot and architecture | Guest EFI directory populated; x86_64 |
| XFCE desktop | Visible in running VM |
| QUENNE Desktop | Graphical window opened via quenne-desktop |
| QUENNE Application Center | Graphical window opened via quenne-applications |
| Offline catalog | 431 matches retained; native compatibility not assessed |
| Diskless operation | Guest lsblk showed read-only loop0 and sr0 only |
| Network isolation | Guest ip link showed loopback only |
| Shutdown (separate from 8 observed checks) | Founder reported powered off; final state not independently captured |

### Incident and recovery
GUI settings save failed with VERR_FILE_NOT_FOUND / NS_ERROR_FAILURE. The expected VM subdirectory was missing. Operator recreated the subdirectory and used VBoxManage modifyvm to set graphics and network settings; the saved configuration file and values were confirmed before boot. No ISO defect was established. The initial guest poweroff command returned command not found; the Founder later reported successful shutdown after being offered systemctl poweroff or the graphical shutdown option. The precise method is unconfirmed.

### Evidence and limits
[Sanitized structured record](evidence/macbook-validation-001.json) preserves the manually transcribed observations. Raw personal photographs are not published. No physical hardware drivers, hardware Secure Boot, third-party application installation or execution, production installation, or full user workflows are certified. This result expands the tested hypervisor/host coverage beyond the prior QEMU CI. Phase IX physical release qualification remains held; Phase X has not begun.
