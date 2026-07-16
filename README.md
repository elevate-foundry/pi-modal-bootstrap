# pi-modal-bootstrap

Minimal Modal bootstrap for running `pi` in a cheap probe-only workflow.

## Files

- `modal_pi_bootstrap.py` — Modal app with:
  - `probe` (CPU-only, short-lived)
  - `keepalive` (GPU, explicit/manual only)
- `probe.sh` — nohup wrapper for `probe`

## Usage

Run a one-off probe:

```sh
modal run modal_pi_bootstrap.py::probe
```

Run in background:

```sh
./probe.sh
```

Custom log path:

```sh
./probe.sh /tmp/my-probe.log
```
