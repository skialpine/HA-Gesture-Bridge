# Discovery catalog

An installation creates one `sensor.ha_gesture_bridge_catalog`, even when no gesture controls are configured. Its registry unique ID is `ha_gesture_bridge_catalog`. Renaming the entity in HA preserves that identity; consumers should allow a different entity ID.

The sensor state is the number of catalog rows. Its attributes are:

| Attribute | Meaning |
| --- | --- |
| `catalog_contract_version` | Schema version, currently `2.0`. Consumers should reject unsupported major versions and ignore unfamiliar additive fields. |
| `catalog_names_version` | Names projection format, currently integer `1`. |
| `catalog_names_revision` | SHA-256 hash of the names projection. |
| `catalog_names_total` | Number of names rows, equal to the sensor state. |
| `catalog_names_pages` | Number of byte-bounded names pages (zero for an empty catalog or explicit error). |
| `catalog_names_page_NNN` | A list of names-only rows for page `001` through `064`; only existing pages are published. |
| `catalog_names_error` | Optional `record_too_large` or `catalog_limit`; the names projection is unavailable without truncation. |

## Preferred device representation

HA chooses the preferred entries using its entity and device registries. A verified, non-inverted switch-as-light wrapper replaces the underlying switch. A gesture control replaces the ordinary representations of its physical source when the source device has one unambiguous eligible load component. Configuration and diagnostic entities do not count as source-load candidates. The preferred gesture entry uses the physical source name and area and lists the replaced entity IDs in `entity_aliases`.

The physical source association takes precedence over a separate linked HA target. A C4 light group controlled by a wall switch therefore remains a separate light entry. When no physical source relation is available, an explicit linked-load relation may consolidate that load with its gesture control. Groups are never inferred from names, and two independently addressable endpoints or several controls for one source remain separate when there is no unique preferred control.

These are discovery decisions only. `source_entity_id` and aliases never invent or authorize an HA load: only `bridge_load` describes an explicitly configured controlled load. Consumers should validate the preferred entity against their current native discovery before applying aliases. If the preferred entity is missing or incompatible, retain the ordinary native selection.

## Updates and consumer behavior

Entity, device, and area registry updates and relevant state changes refresh the catalog. Refreshing never calls a device service, creates a gesture, or changes an aggregate's event identity. The revision tracks the names projection. On/off changes, brightness feedback and repeated physical gestures leave the sensor publication stable when that projection stays the same.

Names-page attributes are excluded from Recorder history to avoid large attribute records. The sensor count, contract version, revision and small names manifest remain recordable. Consumers read the current sensor attributes for discovery.

Keep manual exact entity ID entry available alongside a friendly-name picker. Show domain/area/ID where needed to disambiguate names, preserve unavailable existing selections, and refresh options from the catalog rather than silently replacing a selection. Treat capability and availability changes as metadata, never as button presses.

The catalog contains household names and identifiers for authorized local discovery. Downloaded diagnostics intentionally contain anonymous counts and fixed categories: configured control/source counts, source types, linked load domains, invalid control count, aggregate/source readiness and availability counts, unmapped action count, and error count. Diagnostics omit all household IDs/names, mappings, topics, payloads, credentials, arbitrary metadata, and raw error text.

Opt-in [latency acknowledgments](latency.md) additionally expose bounded numeric/UTC timestamp samples in downloaded diagnostics. They retain anonymous control indexes and gesture sequences for local correlation while still omitting household identifiers and payloads. These diagnostic timings are not added to the discovery catalog.

## Bounded names transport

Receivers needing only names/areas should first request the names manifest, then request one `catalog_names_page_NNN` attribute at a time together with the manifest. Each row contains `entity_id`, `domain`, `friendly_name` and nullable `area_name`, plus the optional `entity_aliases`, `source_entity_id` and `is_group` preference fields. Capability and live state payloads are omitted. Names are sorted by exact ID and are not shortened. Each page's compact, ASCII-escaped JSON occupies at most 16 KiB, leaving room for a 32 KiB proxy response envelope. The projection supports at most 10,000 rows, 64 pages and 512 KiB of compact names data; a larger record or projection reports an explicit error.

Validate the same names revision, total and page count on every response, reject duplicate/missing IDs, and publish only after all pages have passed validation. A rename or area edit during transfer invalidates the whole enrichment; a load merely turning on/off does not change the names revision. Empty catalogs use total zero and no pages. Errors or incompatible versions leave native discovery usable.

## Migrating legacy catalog readers

The sensor now publishes the names projection. The old `catalog_entities`, `catalog_revision`, and `catalog_devices_*` attributes have been retired. Use the names pages for display names and areas, the [picker service](#picker-service) for physical-device choices, and native Home Assistant entity state for live load feedback. Keep the configured names-sensor entity ID if an existing picker uses it as a display override.

Update the consolidated Control4 Coordinator and its Switch and Light drivers in the same maintenance window as the Bridge. The updated Coordinator requires catalog schema `2.x` for names-sensor overrides. If you maintain a custom names sensor, update it to publish `catalog_contract_version: "2.0"` with the existing version `1` names pages. After restarting Home Assistant, open Device Setup and confirm the same physical device can be selected and prepared through the shared picker. The consolidated drivers use native Home Assistant discovery for ordinary devices on installations without the Bridge.

## Picker service

The admin-only `ha_gesture_bridge.get_devices` service returns a bounded
read-only list of physical device choices and native light and switch groups.
The version 1 envelope contains `revision`, `total`, `pages`, `page` and
`unchanged`. Request page 1 without a revision to read a fresh list. Send that
revision when requesting later pages. If the list changes during a transfer, the
service returns `snapshot_changed`. Sending a matching revision on page 1 gives
an unchanged confirmation without `entities`.

The picker keeps its result until a relevant HA state, registry, or config
entry changes. Requests for an unchanged revision return the manifest from
that cache. `native_revision` is a separate opaque token for consumers that
also read native lighting metadata. It changes when inputs to that native
projection may have changed, even when the picker revision stays the same. To
qualify a new supplement, obtain the same token before and after reading its
state and registry records. An HA restart changes the token. Regular on/off
feedback and brightness changes leave it warm. The picker service supports
5,000 rows and 256 pages with a 16 KiB page and 4 MiB aggregate limit.

Physical device choices can include `attributes.device_choice.source_load.name`
with the Home Assistant endpoint’s display name. It is capped at 128 characters
and omitted when the only available label is the entity ID.

Starting with HA Gesture Bridge 0.1.3, `eligibility_version: 1` accompanies every
response, including unchanged confirmations. It guarantees that the service excludes disabled devices and
disabled, hidden, configuration or diagnostic entities. It excludes Control4
exports by entity platform, entity config entry, device identifier namespace
or device config entry, including lights that wrap exported switches. Exact
non-inverted switch-as-light wrappers can collapse with eligible switches.
When Home Assistant hides a wrapped switch, its visible wrapper can retain its
physical device association. A hidden registry entry is ineligible as a
selection alias.

Changes to the published choices affect the revision, including changes to
their eligibility. The advertised eligibility applies to that revision and is
separate from driver-family capabilities and current control readiness. Older
helpers omit the field. Consumers can use their existing verification path
with an absent or unsupported eligibility version.
