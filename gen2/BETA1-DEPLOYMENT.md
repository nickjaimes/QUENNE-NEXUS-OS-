# GEN II Beta 1 — trusted compute mesh and release selection

**Historical foundation version:** 0.2.0-beta.1 | Experimental Linux user-space research software

For the opt-in remote inference extension in Beta 2, see [Beta 2 heterogeneous research guide](BETA2-HETEROGENEOUS.md). The CPU-only enrollment below remains valid and remote inference remains disabled unless explicitly configured.

## Trust boundary

Start with two local nodes on localhost or isolated test VMs. The coordinator is opt-in. Each node operator explicitly permits the certificate of a trusted coordinator; anyone controlling that enrolled coordinator's key can submit an otherwise valid bounded CPU trial. The coordinator dashboard requires the existing local session token and human digest approval. The node cannot independently prove that a human approved the request. Never expose either service to the public Internet; do not forward ports or weaken TLS verification. For multi-host tests ensure network firewall and certificate IP SAN match the chosen RFC1918 IPv4.

No multicast or network scanning: discovery contacts only up to four configured private IPv4 addresses. Mutual TLS verifies a dedicated trusted CA, the server certificate IP SAN, and explicit SHA-256 leaf certificate pins on both ends. The node accepts one task at a time, a fixed 100–1000 ms CPU loop, subject to current CPU pressure and the Alpha 3 subprocess limits. Per-request task identifier and expiry are validated. Duplicate identifiers are rejected in an in-memory, bounded replay cache until expiry; a node restart clears that cache. Synchronized clocks are required. TLS socket timeouts are not absolute network deadlines; transport interruption means the task outcome may be unknown. Coordinator cancellation cannot guarantee remote cancellation once dispatched. There is no automatic retry. No prompt forwarding, distributed inference, arbitrary code, peer-to-peer consensus, accelerator sharing or public deployment support.

## 1. Local TLS lab setup

On a Linux machine, use a temporary/private directory (not the repo). OpenSSL is required for certificate provisioning. Create a private CA and separate client/server identities. These commands make **test certificates only** with one-day validity. Use longer-lived, professionally managed credentials only after security review. Never publish private keys.

```sh
mkdir -m 700 "$HOME/nexus-mesh-lab"
cd "$HOME/nexus-mesh-lab"
umask 077
openssl req -x509 -newkey rsa:2048 -nodes -days 1 \
  -subj '/CN=NEXUS Lab CA' \
  -addext 'basicConstraints=critical,CA:TRUE,pathlen:0' \
  -addext 'keyUsage=critical,keyCertSign,cRLSign' \
  -addext 'subjectKeyIdentifier=hash' -keyout ca.key -out ca.crt

for ID in coordinator node-a node-b; do
  openssl req -new -newkey rsa:2048 -nodes \
    -subj "/CN=$ID" -keyout "$ID.key" -out "$ID.csr"
  printf 'basicConstraints=critical,CA:FALSE\nkeyUsage=critical,digitalSignature,keyEncipherment\nsubjectKeyIdentifier=hash\nauthorityKeyIdentifier=keyid,issuer\n' > "$ID.ext"
  if [ "$ID" = coordinator ]; then
    printf 'extendedKeyUsage=clientAuth\n' >> "$ID.ext"
  else
    printf 'subjectAltName=IP:127.0.0.1\nextendedKeyUsage=serverAuth\n' >> "$ID.ext"
  fi
  openssl x509 -req -in "$ID.csr" -CA ca.crt -CAkey ca.key \
    -CAcreateserial -days 1 -extfile "$ID.ext" -out "$ID.crt"
done
for ID in coordinator node-a node-b; do
  printf '%s: ' "$ID"
  openssl x509 -in "$ID.crt" -outform DER | sha256sum
done
```

These extensions support strict X.509 validation. Reissue older incomplete lab certificates and replace the leaf pins; never disable certificate checks to work around validation.

Retain the lowercase 64-character hex fingerprints, not the filename suffix. For multiple hosts, issue each node's certificate for its exact private IP, securely distribute only its own leaf key/cert and the CA public cert; keep the CA private key separate. Do not reuse the same node leaf key or certificate across nodes.

## 2. Start two independent nodes

In separate terminals, from the repository's `gen2` directory:

```sh
LAB="$HOME/nexus-mesh-lab"
COORD_PIN="REPLACE_WITH_COORDINATOR_CERT_SHA256"
python3 mesh_node.py --id node-a --port 8777 \
  --ca "$LAB/ca.crt" --cert "$LAB/node-a.crt" --key "$LAB/node-a.key" \
  --coordinator-fingerprint "$COORD_PIN"
```

Repeat in the second terminal with node-b, port 8778 and its own cert/key. Loopback is the default bind. For explicitly enrolled isolated hosts only, set `--bind` to the node's actual private IPv4 and use its corresponding certificate SAN.

Create `$HOME/nexus-mesh-lab/mesh.json` with the actual fingerprints:

```json
{
  "ca": "ca.crt",
  "cert": "coordinator.crt",
  "key": "coordinator.key",
  "nodes": [
    {"id":"node-a","host":"127.0.0.1","port":8777,"fingerprint":"REPLACE_WITH_NODE_A_SHA256"},
    {"id":"node-b","host":"127.0.0.1","port":8778,"fingerprint":"REPLACE_WITH_NODE_B_SHA256"}
  ]
}
```

Run the coordinator:

```sh
python3 server.py --mesh-config "$HOME/nexus-mesh-lab/mesh.json"
```

Open http://127.0.0.1:8766, enter the local terminal session token, select Discover enrolled nodes twice (CPU delta needs two samples), then Plan remote CPU trial. Inspect destination, duration, fingerprint and digest; authorize only if intended. Each durable coordinator checkpoint retains only redacted state metadata, not the remote task parameters or credentials.

## 3. Signed release staging and rollback

The separate `release.py` tool selects a verified staged release; it does **not** install system packages, replace the running runtime, start code, or roll back a running service. An operator must explicitly inspect and deploy verified files after further review. No production release signing key is distributed. Use a pinned public key obtained through a separate trusted channel, never a bundled untrusted key.

A bundle is a trusted local directory with `manifest.json`, detached `manifest.sig` and listed files under `gen2/`. Manifest entries have path, byte size and lowercase SHA-256. Up to 64 entries / 8 MiB total. Only listed files are staged; arbitrary extras are ignored. Symlink components and traversal are rejected. The manifest's signature is checked by OpenSSL and each listed file checked against its hash and length. Example manifest schema (placeholder values must be replaced):

```json
{"release":"beta-1-example","files":[{"path":"gen2/example.py","size":0,"sha256":"REPLACE_WITH_REAL_SHA256"}]}
```

A release owner can generate an Ed25519 signing identity for a **test only**, keep private key offline, generate the accurate manifest and sign its exact bytes:

```sh
openssl genpkey -algorithm ED25519 -out test-release-private.pem
openssl pkey -in test-release-private.pem -pubout -out test-release-public.pem
openssl pkeyutl -sign -inkey test-release-private.pem -rawin \
  -in /path/to/bundle/manifest.json -out /path/to/bundle/manifest.sig
```

From gen2, using your separately trusted public key:

```sh
python3 release.py --store "$HOME/.local/state/quenne-releases" --public-key /path/to/trusted-public.pem stage /path/to/bundle
python3 release.py --store "$HOME/.local/state/quenne-releases" --public-key /path/to/trusted-public.pem activate beta-1-example
python3 release.py --store "$HOME/.local/state/quenne-releases" --public-key /path/to/trusted-public.pem status
python3 release.py --store "$HOME/.local/state/quenne-releases" --public-key /path/to/trusted-public.pem rollback
```

Rollback requires a previously selected release and revalidates its signed manifest and listed files. Selection metadata is atomically replaced; power-loss durability and anti-downgrade policy are not certified. Local store and key path must remain trusted, private and inaccessible to untrusted processes. This is not a package manager or trusted boot.

## 4. Verification

```sh
python3 -m unittest discover -s tests -v
python3 tests/mesh_process_smoke.py
node --check web/app.js
```

53 GEN II tests included actual TLS connections with fixture pressure and resource-limited CPU execution, rejected rogue CA-signed client, incorrect pin, identity mismatch, public IP, duplicate/expired requests, wrong approval, and changed pressure, plus test-key signed-release verification, tampering rejection and rollback. The process smoke test created ephemeral certificates, launched two independent localhost nodes and coordinator, and completed one approved workload. All test keys were temporary and not published. Physical multi-host networking, independent security review, live Ollama and actual browser E2E remain unvalidated.
