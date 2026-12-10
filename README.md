# OpenCode Go Usage Metrics for Home Assistant

<p align="center">
  <img src="custom_components/opencode_go/brand/icon@2x.png" alt="OpenCode Go Usage Metrics icon" width="128">
</p>

> **DISCLAIMER: This is 100% vibecoded, don't use if you're not ok with that.** It was written by an LLM agent against a live API, tested against Home Assistant's own test harness, and pushed without a human reading every line. The endpoint it talks to is undocumented-by-contract in the sense that it can change under us. Treat it as a convenience, not as infrastructure.

A small custom integration that surfaces your [OpenCode Go](https://opencode.ai/docs/console/go) usage limits as Home Assistant sensors:

- **5-hour usage** — the rolling window (20% of the monthly allowance)
- **Weekly usage** — resets Monday 00:00 UTC
- **Monthly usage** — resets on your billing-cycle anniversary
- **Rate limited** — a problem binary sensor that turns on the moment any limit is used up
- **Reset timestamps** — three diagnostic sensors with the exact moment each window resets, for automations

Everything is a percentage, because that is all the API reports. There is no token count and no dollar figure to be had.

**Naming:** the integration and its Marketplace listing are *OpenCode Go Usage Metrics*, while the device stays plain *OpenCode Go* — entity IDs are derived from the device name, so this keeps them at `sensor.opencode_go_5_hour_usage` instead of dragging the long name into every dashboard and automation.

## Sensors

| Entity | Type | Unit | Notes |
| --- | --- | --- | --- |
| `sensor.opencode_go_5_hour_usage` | measurement | % | `status` and `resets_at` as attributes |
| `sensor.opencode_go_weekly_usage` | measurement | % | `status` and `resets_at` as attributes |
| `sensor.opencode_go_monthly_usage` | measurement | % | `status` and `resets_at` as attributes |
| `binary_sensor.opencode_go_rate_limited` | problem | — | `limited_meters` lists which windows are exhausted |
| `sensor.opencode_go_5_hour_reset` | timestamp | — | diagnostic |
| `sensor.opencode_go_weekly_reset` | timestamp | — | diagnostic |
| `sensor.opencode_go_monthly_reset` | timestamp | — | diagnostic |

The three percentage sensors are `state_class: measurement`, so they survive restarts through the recorder and can be charted on the history dashboard.

## Installation

### HACS (recommended)

1. HACS → **⋮** → *Custom repositories*
2. Repository: `https://github.com/opsidao/opencode-go-ha`, type **Integration**
3. Install **OpenCode Go**, restart Home Assistant
4. *Settings → Devices & services → Add integration → OpenCode Go*

### Manually

Copy `custom_components/opencode_go/` into `/config/custom_components/opencode_go/` and restart.

## Configuration

The only required input is an API key:

- a **personal API key** from <https://opencode.ai/console/api#personal-api-keys>, or
- a **service account key** for the workspace — as long as the workspace has an active Go or Go Plus subscription.

The key is validated against the usage endpoint during setup, so a rejected key is rejected at the door instead of silently producing `unavailable` sensors. It is stored in the config entry, and the diagnostic download redacts it.

Poll interval lives in the integration's **Configure** dialog (default 5 minutes, minimum 1, maximum 1440).

## Example automations

### Notify me when the weekly allowance is nearly gone

```yaml
automation:
  - alias: "OpenCode Go weekly allowance almost spent"
    triggers:
      - trigger: numeric_state
        entity_id: sensor.opencode_go_weekly_usage
        above: 80
    actions:
      - action: notify.mobile_app_phone
        data:
          title: "OpenCode Go"
          message: >-
            Weekly usage at {{ states('sensor.opencode_go_weekly_usage') }}%.
            Resets {{ as_timestamp(states('sensor.opencode_go_weekly_reset')) | timestamp_custom('%A %H:%M') }}.
```

### Tell me when I'm rate limited

```yaml
automation:
  - alias: "OpenCode Go rate limited"
    triggers:
      - trigger: state
        entity_id: binary_sensor.opencode_go_rate_limited
        to: "on"
    actions:
      - action: notify.mobile_app_phone
        data:
          title: "OpenCode Go is rate limited"
          message: >-
            Exhausted: {{ state_attr('binary_sensor.opencode_go_rate_limited', 'limited_meters') | join(', ') }}
```

## Dashboard example

`examples/dashboard.yaml` has a ready-made card set — gauges for the three windows plus a compact entity row:

```yaml
type: vertical-stack
cards:
  - type: gauge
    entity: sensor.opencode_go_5_hour_usage
    name: 5-hour
    min: 0
    max: 100
    severity:
      green: 0
      yellow: 70
      red: 90
  - type: entities
    entities:
      - sensor.opencode_go_5_hour_usage
      - sensor.opencode_go_weekly_usage
      - sensor.opencode_go_monthly_usage
      - binary_sensor.opencode_go_rate_limited
```

## How it works

One `GET` per poll interval:

```bash
curl https://opencode.ai/inference/go/v1/usage \
  -H "Authorization: Bearer $OPENCODE_GO_API_KEY"
```

```json
{
  "usage": {
    "rolling": { "status": "ok",           "percent": 2, "resetsAt": "2026-12-10T15:12:16.000Z" },
    "weekly":  { "status": "ok",           "percent": 1, "resetsAt": "2026-12-14T00:00:00.000Z" },
    "monthly": { "status": "ok",           "percent": 0, "resetsAt": "2027-01-09T13:40:39.000Z" }
  }
}
```

- `401` → `invalid_auth` at setup, or a failed update with a reauth prompt afterwards
- `403` → `no_subscription` (key valid, workspace has no active Go subscription)
- Unknown extra meters are ignored, missing ones simply produce no entity — a future API addition cannot break an existing install.

Per the OpenCode docs, quota is **shared across models and weighted per model**, so 2% here is not 2% of a dollar amount. The usage page on the console explains the weighting; this integration only reports what the meter says.

## Development

```bash
python -m venv .venv && .venv/bin/pip install -r requirements_test.txt
.venv/bin/pytest -q          # Home Assistant test harness, no live API needed
.venv/bin/ruff check .
```

The brand images are generated, not hand-drawn:

```bash
pip install pillow && python scripts/generate_brand.py
```

It writes `custom_components/opencode_go/brand/icon.png` (256×256) and `icon@2x.png` (512×512) — square, transparent, trimmed — which Home Assistant ≥ 2026.3 serves from the integration directory itself.

CI runs `hassfest`, the HACS action, and the test suite on every push.

## License

MIT — see [LICENSE](LICENSE).
