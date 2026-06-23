# ASA2SRX

```
            _____         ___   _____ _____  __   __
     /\    / ____|  /\   |__ \ / ____|  __ \ \ \ / /
    /  \  | (___   /  \     ) | (___ | |__  | \ V / 
   / /\ \  \___ \ / /\ \   / / \___ \|  _  /   > <  
  / ____ \ ____) / ____ \ / /_ ____) | | \ \  / . \ 
 /_/    \_\_____/_/    \_\____|_____/|_|  \_\/_/ \_\
```

A Python tool that converts Cisco ASA firewall configurations into Juniper SRX-formatted `set` commands, enabling faster and more accurate firewall migration.

**Version:** 4.5

**Date:** 08 APR 2026

---

## What It Does

ASA2SRX takes two Cisco ASA text outputs -- `show running-config` and `show route` -- and produces ready-to-review Juniper SRX configuration commands. The `show route` output serves as the **source of truth** for mapping networks to SRX security zones.

The script translates the following ASA elements into their SRX equivalents:

| Cisco ASA | Juniper SRX |
|-----------|-------------|
| `object network` (host/subnet) | `set security address-book global address` |
| `object-group network` | `set security address-book global address-set` |
| `object service` | `set applications application` |
| `object-group service` | `set applications application-set` |
| `access-list extended` | `set security policies from-zone ... to-zone ...` |

### Zone Resolution

For every ACL rule, the script performs a **longest-prefix-match** lookup against the parsed routing table to determine the correct `from-zone` and `to-zone`. This means the translated policies reflect the ASA's actual forwarding behavior, not a static or assumed zone mapping.

The default zone map is:

| ASA `nameif` | SRX Zone |
|--------------|----------|
| `outside` | `untrust` |
| `inside` | `trust` |
| `dmz` | `dmz` |

Custom `nameif` values not in this map are passed through as-is.

### Output Files

The script generates **10 output files** organized under `output/<hostname>/`:

```
output/<hostname>/
  cisco/
    <hostname>_cisco_network_objects.txt
    <hostname>_cisco_network_object_groups.txt
    <hostname>_cisco_service_objects.txt
    <hostname>_cisco_service_object_groups.txt
    <hostname>_cisco_acls.txt
  juniper/
    <hostname>_juniper_addresses.txt
    <hostname>_juniper_address_sets.txt
    <hostname>_juniper_applications.txt
    <hostname>_juniper_application_sets.txt
    <hostname>_juniper_policies.txt
```

The **Cisco files** are extracted raw configuration blocks for audit and cross-referencing. The **Juniper files** contain the translated `set` commands, ready for review and staged deployment.

---

## What It Cannot Do

This tool is a **translation aid**, not a push-button migration. The following are out of scope or not yet supported:

- **NAT rules** -- ASA NAT (static, dynamic, PAT) is not parsed or translated.
- **VPN / crypto maps** -- Site-to-site and remote-access VPN configurations are not handled.
- **Class maps and policy maps** -- QoS and inspection policies are not translated.
- **BGP / routing protocol ACLs** -- Only interface-applied ACLs (via `access-group`) are translated. Route-map or distribute-list ACLs are ignored.
- **User/identity-based rules** -- No translation of identity firewall or AAA-tied policies.
- **Logging and alerting config** -- Syslog, SNMP, and alert configurations are not carried over.
- **Failover / HA** -- Active/standby or clustering configuration is not addressed.
- **Remark lines** -- ACL remarks (`access-list <name> remark ...`) are not carried into the output.
- **`neq` port operator** -- The SRX has no direct equivalent to "not equal to port X." These rules are translated with `application any` and must be manually refined.
- **Source port specifications** -- Source ports in ACLs are detected and skipped (not translated) since SRX policies match on destination ports. If source port filtering is critical, manual policy adjustment is required.
- **Default route zone resolution** -- The default route (`0.0.0.0/0`) is excluded from the routing table to prevent it from becoming a catch-all. Addresses that match only the default route will resolve to `untrust`.

---

## Requirements

- **Python 3.3+** (uses the `ipaddress` standard library module)
- **tkinter** (included with most Python installations; may require `sudo apt install python3-tk` on some Linux distributions)
- No external dependencies or `pip install` required

---

## How to Use It

### 1. Collect ASA Outputs

On the Cisco ASA, run the following commands and save each output to a separate `.txt` file:

```
show running-config
show route
```

Ensure the output is complete and untruncated. If using a terminal emulator, set the terminal length to 0 first:

```
terminal pager 0
```

### 2. Run the Script

```bash
python asa2srx.py
```

A GUI window will open with two file selection buttons.

### 3. Select Input Files

- Click **"Select 'show run' file"** and choose the `show running-config` output file.
- Click **"Select 'show route' file"** and choose the `show route` output file.

### 4. Run Conversion

Click **"Run Conversion"**. On success, a dialog will display the output directory path. On failure, the error message will be shown.

### 5. Review the Output

**Do not paste the Juniper output directly into a production device.**

1. Start with the **Cisco source files** under `cisco/` to verify the parser captured your objects, groups, and ACLs completely.
2. Review `juniper_policies.txt` against `cisco_acls.txt` line by line. Pay attention to:
   - Zone assignments (`from-zone` / `to-zone`) -- verify they make sense for your topology.
   - Application names -- confirm the `protocol_port` format maps to the correct service.
   - Any `application any` entries, which indicate the script could not determine the specific service (e.g., `ip` protocol ACLs, `neq` operators).
3. Review `juniper_addresses.txt` and `juniper_address_sets.txt` for completeness.
4. Load the Juniper commands into a **lab or staging SRX** and validate with `show security policies` and commit checks before any production deployment.

---

## How NOT to Use It

- **Do not treat the output as production-ready.** This is a translation starting point. Every environment has nuances that require human review.
- **Do not skip the routing table input.** Running the conversion without an accurate `show route` will result in incorrect zone assignments for most policies.
- **Do not use partial or filtered config outputs.** The parser expects complete `show running-config` output. If sections are missing, objects may be referenced in ACLs but never defined.
- **Do not use this for ASA-to-ASA migrations.** The output is Juniper SRX `set` command syntax only.
- **Do not assume 1:1 rule parity.** Some Cisco constructs (NAT-tied ACLs, identity rules, inspection policies) have no direct SRX equivalent and will not appear in the output.

---

## Known Limitations and Edge Cases

| Scenario | Behavior |
|----------|----------|
| ACL not applied via `access-group` | Skipped entirely (not translated) |
| `nameif` not in `ZONE_MAP` | Raw `nameif` string used as zone name |
| Duplicate address-book entries | Deduplicated automatically |
| Empty object groups | Output file created but may be empty |
| Non-extended ACLs (standard) | Skipped (only `extended` ACLs are parsed) |
| Object-group used as source port | Treated as start of destination address |
| ICMP type/code in ACLs | Type and code are not translated to SRX ICMP application fields |

---

## Project Structure

```
asa2srx/
  asa2srx.py              # Main script
  README.md               # This file
  CHANGELOG.md            # Version history
  FUNCTION_REFERENCE.md   # Detailed function-by-function documentation
  output/                 # Generated on first run (gitignored)
    <hostname>/
      cisco/              # Extracted ASA configuration blocks
      juniper/            # Translated SRX set commands
```

---

## Planned Enhancements

- BGP and route-map ACL translation
- Class map and policy map translation
- Destination address edge cases (single host matching multiple subnets)
- Performance and regex optimization
- Modular architecture for easier extension

---

## Feedback

This tool is under active development. If you encounter issues or have suggestions, please open an issue on this repository with:

1. **A description of the problem** -- what happened vs. what you expected.
2. **The ASA platform and software version** (e.g., ASA 5525-X running 9.16(4)).
3. **A sanitized example** -- if possible, include the relevant snippet from your `show running-config` and `show route` that triggered the issue (with sensitive IPs/names redacted).
4. **The output produced** -- include the relevant lines from the Juniper output file so we can compare expected vs. actual.

Feedback on the following areas is especially valuable:

- **ACL formats not handled** -- if you have ACL syntax that the script skips or mistranslates, that example helps us harden the parser.
- **Zone mapping accuracy** -- if `from-zone`/`to-zone` assignments don't match your expected topology, the routing table parsing may need adjustment for your environment.
- **Service translation gaps** -- if a Cisco service name is not in the translation table, let us know and we will add it.
- **Multi-context ASA configs** -- if you are running ASA in multi-context mode, please note this in your issue as the parser has not been tested against multi-context output.
