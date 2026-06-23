# Changelog

All notable changes to the ASA-to-SRX Conversion Script are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/).

## [v4.5] - Parser Rewrite and Edge Case Hardening

Comprehensive rewrite of the ACL parser and route table engine to resolve critical translation errors and handle the full range of Cisco ASA syntax.

### Fixed
- **[CRITICAL] Object-Group Protocol Misparsed:** When the ACL protocol field was `object-group <name>`, the parser captured the literal keyword `"object-group"` as the application instead of the service group name. Additionally, the service group name was incorrectly consumed as the source address, corrupting all subsequent fields. The parser now correctly extracts the group name and advances the token index past both the keyword and the name.
- **[CRITICAL] Multi-Character Route Codes Dropped:** The `show route` regex only matched single-character route codes (`C`, `S`, `O`, `B`). Routes with multi-character codes (`O IA`, `O E1`, `O E2`, `D EX`) were silently excluded from the routing table, causing `find_zone_from_routing_table` to default affected networks (including /31 point-to-point links) to `untrust` instead of the correct zone.
- **[CRITICAL] Invalid SRX `application-set` in Policy Match:** The policy output used `application-set` in the `match` clause, which is not valid SRX syntax. Juniper SRX uses the `application` keyword for both individual applications and application-sets. All policy output now uses `application`.
- **Route Interface Name Extraction:** The route regex captured trailing uptime values (e.g., `inside, 00:05:12`) as part of the interface name. Now extracts only the interface name by stopping at commas and whitespace.
- **Trailing Keywords Polluting Service Field:** The old parser joined all remaining tokens after the destination as the service part, capturing `log`, `inactive`, and `time-range` keywords. The new token-walking parser stops after the destination port operator.

### Added
- **`object <name>` Support in ACLs:** Named objects (not just object-groups) are now recognized in source and destination address fields.
- **`any4` Keyword Support:** `any4` is now treated identically to `any` in ACL address fields.
- **`lt` (Less Than) Operator:** Translates to port range `1-{port-1}` (e.g., `lt 1024` becomes `1-1023`).
- **`neq` (Not Equal) Operator:** Mapped to `any` application since SRX has no direct equivalent.
- **`range` Operator:** Translates `range <start> <end>` to Juniper port range format, with service name resolution via `CISCO_SERVICE_TO_PORT_MAP`.
- **Source Port Operator Handling:** TCP/UDP ACLs with source port specifications (e.g., `eq 80` between source and destination) are now detected and skipped so that destination address parsing is not shifted.
- **`interface <nameif>` in ACL Addresses:** Resolves to `any` since SRX zones already imply the interface boundary.

### Changed
- **ACL Parser Architecture:** Replaced the fragile index-arithmetic parser with a token-walking design using `parse_addr()` and `parse_port_op()` helpers. Each field is consumed sequentially with explicit index tracking, eliminating off-by-one and field-shifting bugs.
- **Route Regex Engine:** Rewritten to `^[A-Za-z\*\s]+?` prefix pattern, matching all standard ASA route code formats including OSPF inter-area, external, EIGRP external, BGP, and RIP.

## [v4.4] - The Final, Hardened Release

The most stable and accurate iteration, incorporating critical bug fixes based on detailed real-world examples.

### Fixed
- **[MAJOR] Corrected ACL Parsing Logic:** Rewrote the core ACL parser to correctly distinguish between the protocol/service field and the source/destination fields, even when all are object-groups. This resolves the critical bug where a service object-group was mistaken for a source address (the "TANIUM-PORTS" issue).
- **[MAJOR] Robust Service Group Translation:** The service-object group translation logic was completely overhauled to correctly parse all inline definition types: bare protocols (`icmp`), numeric ports (`eq 1503`), port ranges (`range 2776 2777`), and mixed ranges (`range sip 5061`). This ensures complex groups like "PPS-VVOIP" are now translated correctly into Juniper application-sets.
- **Host Object Definitions:** Corrected a bug where `HOST-` address objects were used in security policies but were not being added to the `juniper_addresses.txt` definition file.

### Changed
- **Fully Explicit Application Definitions:** All `junos-` prefixes have been eliminated. The script now creates explicit, custom applications for port-less protocols (`icmp`, `esp`, `ah`) and dynamic ranges (`gt 1023`), ensuring no reliance on predefined vendor names.

## [v4.3] - Explicit Service Logic and GUI

Introduced a stricter, more explicit translation model and a user-friendly interface.

### Changed
- **[REWRITE] Explicit Service-to-Port Translation:** Removed the old, unreliable dictionary of predefined service names. Implemented a new, comprehensive `CISCO_SERVICE_TO_PORT_MAP` based on user data. All services are now translated into an explicit `protocol_port` format (e.g., `https` becomes `tcp_443`).
- **Focused Output:** The script was modified to produce a curated list of 10 specific output files (5 Cisco, 5 Juniper) for focused analysis.

### Added
- **User Interface:** Replaced command-line interaction with a `tkinter`-based GUI, featuring file selection buttons for a streamlined user experience.

## [v4.2] - Longest Prefix Match Engine

A fundamental shift in the script's core logic for determining policy direction, greatly increasing accuracy.

### Added
- **[MAJOR] Dual-File Input:** The script was re-engineered to accept two source files: `show running-config` and `show route`.
- **[CORE LOGIC] Longest Prefix Match:** For every policy, the script now performs a longest prefix match for both the source and destination IP addresses to determine the true `from-zone` and `to-zone`, eliminating previous guesswork.

### Changed
- **[REWRITE] "Show Route" as Source of Truth:** The policy translation engine was rewritten to use the live routing table as the definitive source for zone resolution.

## [v4.1] - Initial Bug Fixes and Refinements (Phase 3)

Addressed the most glaring errors from the Phase 2 script.

### Fixed
- **Corrected Object-Group Parsing:** Fixed a "greedy" regular expression that was incorrectly capturing configuration lines after `object-group service` blocks.
- **Corrected `access-group` Logic:** Addressed a fundamental flaw where the script was incorrectly matching an ACL to an interface's logical `nameif` instead of its physical name, which caused most policies to be skipped.

### Added
- **Auditing Files:** Added the functionality to output raw Cisco configuration blocks (interfaces, routes, etc.) for easier cross-checking and troubleshooting.

## [v4.0] - Corrected ACL Application and Zone Logic

A major revision addressing a fundamental flaw in how the script interpreted the relationship between access-list rules and their application on interfaces via the `access-group` command. This resulted in a drastic increase in the accuracy and completeness of the generated SRX security policies.

### Fixed
- **[MAJOR] Rewrote ACL-to-Interface Mapping:** The script now correctly parses the `access-group <acl_name> <direction> interface <nameif>` syntax. It properly associates an ACL with the interface's logical `nameif`, allowing it to determine the correct zone (`trust`, `untrust`, `dmz`, etc.) for the traffic's entry or exit point. This resolves the primary bug that caused most policies to be skipped or incorrectly assigned to an "unknown" zone.

### Changed
- **Context-Aware Policy Generation:** The script now understands that a single ACL name can be applied in multiple contexts. It generates a unique SRX security policy for each specific application of an ACL rule. Policy names now include the interface and ACL name (e.g., `untrust-ANY-1`) for better traceability.
- **Refined Zone Determination Logic:** For `in`-direction ACLs, the `from-zone` is correctly set to the interface's zone. For `out`-direction ACLs, the `to-zone` is correctly set to the interface's zone. The opposing zone is determined by performing a lookup against the ASA's route table and interface subnets.

## [v3.8] - Initial Bug Fixes and Logic Refinements (Phase 2)

Focused on fixing a critical parsing error and making initial enhancements to the security policy logic.

### Fixed
- **Corrected Service Object Group Parsing:** The regular expression used to find `object-group service` blocks was fixed. The previous version was too "greedy" and would mistakenly capture all configuration lines after the last group.

### Changed
- **Improved Interface Data Capture:** The script was updated to parse and store the `security-level` for each interface, providing a richer context for policy decisions.
- **Bidirectional ACL Support:** The script was modified to recognize `access-group` commands applied in both the `in` and `out` directions on an interface.

## [v3.2] - Initial Python Script (Phase 2)

The baseline version for the second phase of development.

### Added
- A single-file script for converting Cisco ASA configurations.
- Parses network/service objects and object groups.
- Parses interfaces, routes, and ACLs.
- Generates separate output files for Juniper addresses, applications, and policies.

### Known Issues
- Inaccurate parsing of `object-group service`.
- Incomplete and often incorrect SRX security policy generation due to flawed `access-group` logic.

## [v3.0] - Full Network-Aware Translation

Major rearchitecture into a two-pass system for a more holistic and accurate migration.

### Changed
- **[MAJOR] Two-Pass System:**
  - **Pass 1 (Analysis):** The script now first builds a complete model of the ASA's network structure by parsing all interface blocks (capturing `nameif`, IP, description, and applied `access-group`) and all route statements.
  - **Pass 2 (Contextual Translation):** The ACL translator uses the parsed routing table to determine the egress interface for a policy's destination address, dynamically assigning the correct `to-zone` instead of defaulting to `any` or `untrust`.
- **Corrected Address-Set Syntax:** The network object group translator was rewritten to use the correct `set security address-book global address-set` syntax, adding members directly without creating unnecessary intermediate address objects.

### Fixed
- **Guaranteed File Generation:** The file output logic was finalized to ensure all target output files are created, even if they are empty.

## [v2.3] - Operator Support and Formatting Fixes

### Added
- **`gt` Operator Support:** The ACL translator now recognizes and correctly translates the `gt` (greater than) operator, converting it to the proper Juniper port range (e.g., `gt 1023` becomes `1024-65535`).

### Fixed
- **File-Writing Bug:** Corrected a bug that was adding a blank line after every line in the output files.
- **Source File Output:** Adjusted to use double newlines for multi-line object blocks while using single newlines for single-line ACLs, improving readability.

### Changed
- **Object-Group Protocol Handling:** Refined the ACL parser to handle rules where the protocol is an `object-group`, correctly translating this to use `application-set` in the Juniper policy.

## [v2.2] - Advanced ACL and Object Parsing

### Fixed
- **ACL Regular Expression Overhaul:** Rewrote the ACL regex to correctly parse more complex rules, including those with `host`, `any`, network-to-network definitions, and non-TCP/UDP protocols like `esp` and `ah`.
- **Multi-Line Object Capture:** Corrected the main parsing function to properly capture the full, multi-line content of object and `object-group` blocks, ensuring source files are no longer empty or incomplete.

### Added
- **Service Translation Table:** Integrated a comprehensive `CISCO_TO_JUNIPER_SERVICES` table to map common Cisco application names to their standard `junos-*` equivalents, reducing "unknown" application errors.

## [v2.1] - Zone-Aware Policy Direction

### Added
- **Outbound Policy Support:** Added support for outbound policies.

### Changed
- **Intelligent Zone Assignment:** The ACL translator now inspects the access-list name for `_access_in` or `_access_out` to determine the correct `from-zone` and `to-zone` direction, moving beyond a static `any` zone.

## [v2.0] - Initial Python Translation and Modernization

Complete rewrite from PowerShell to Python 3.

### Changed
- **Modern Libraries:** Replaced PowerShell cmdlets with standard Python libraries (`os`, `re`, `ipaddress`, `tkinter`).
- **Modular Design:** Introduced dedicated functions for parsing and translating each configuration type (e.g., `translate_network_objects`, `translate_acls`).
- **Structured Parsing:** Implemented a more structured parsing approach that categorizes configuration lines in a first pass before processing.
- **File Organization:** Established the `output/[hostname]/[cisco|juniper]` directory structure in the project's root folder.

## [v1.0] - Original PowerShell Script

Initial script written in PowerShell (`asa2srx_optimized.txt`).

### Added
- Prompts for input file using a Windows Form.
- Parses Cisco ASA `show run` and `show route` output using regular expressions in a single loop.
- Translates network objects, service objects, network groups, service groups, and ACLs.
- Outputs translated Juniper configuration and sourced Cisco snippets into separate files in the same directory as the input file.
- Basic functions for CIDR conversion and name cleaning.
