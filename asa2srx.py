#############################################################################################
#             _____         ___   _____ _____  __   __
#      /\    / ____|  /\   |__ \ / ____|  __ \ \ \ / /
#     /  \  | (___   /  \     ) | (___ | |__  | \ V / 
#    / /\ \  \___ \ / /\ \   / / \___ \|  _  /   > <  
#   / ____ \ ____) / ____ \ / /_ ____) | | \ \  / . \ 
#  /_/    \_\_____/_/    \_\____|_____/|_|  \_\/_/ \_\
#                                               
# Version 4.5                                            
# 08APR2026
# Future enhancements planned:
#     - Service/application hashtable (complete)
#     - Destination addresses edge case lookup, i.e. single host with two matching subnets
#     - BGP ACL translation
#     - Source and destination being hosts, and matching them to zones (complete)
#     - Class map and policy map translation
#     - Dynamic zone mapping    
#     - Performance enhancements
#     - Modularity
#     - Optimize regex
#     - Accomodate for Cisco [gt #] ACLs (complete)
#############################################################################################

import re
import os
import sys
import tkinter as tk
from tkinter import filedialog, messagebox

# --- Configuration ---
ZONE_MAP = {"outside": "untrust", "inside": "trust", "dmz": "dmz"}

CISCO_SERVICE_TO_PORT_MAP = {
    'aol': {'proto': 'tcp', 'port': '5190'}, 'bgp': {'proto': 'tcp', 'port': '179'},
    'chargen': {'proto': 'tcp', 'port': '19'}, 'cifs': {'proto': 'tcp', 'port': '3020'},
    'citrix-ica': {'proto': 'tcp', 'port': '1494'}, 'cmd': {'proto': 'tcp', 'port': '514'},
    'ctiqbe': {'proto': 'tcp', 'port': '2748'}, 'daytime': {'proto': 'tcp', 'port': '13'},
    'discard': {'proto': 'tcp', 'port': '9'}, 'domain': {'proto': 'tcp', 'port': '53'},
    'echo': {'proto': 'tcp', 'port': '7'}, 'exec': {'proto': 'tcp', 'port': '512'},
    'finger': {'proto': 'tcp', 'port': '79'}, 'ftp': {'proto': 'tcp', 'port': '21'},
    'ftp-data': {'proto': 'tcp', 'port': '20'}, 'gopher': {'proto': 'tcp', 'port': '70'},
    'h323': {'proto': 'tcp', 'port': '1720'}, 'hostname': {'proto': 'tcp', 'port': '101'},
    'http': {'proto': 'tcp', 'port': '80'}, 'https': {'proto': 'tcp', 'port': '443'},
    'ident': {'proto': 'tcp', 'port': '113'}, 'imap4': {'proto': 'tcp', 'port': '143'},
    'irc': {'proto': 'tcp', 'port': '194'}, 'kerberos': {'proto': 'tcp', 'port': '88'},
    'klogin': {'proto': 'tcp', 'port': '543'}, 'kshell': {'proto': 'tcp', 'port': '544'},
    'ldap': {'proto': 'tcp', 'port': '389'}, 'ldaps': {'proto': 'tcp', 'port': '636'},
    'login': {'proto': 'tcp', 'port': '513'}, 'lotusnotes': {'proto': 'tcp', 'port': '1352'},
    'lpd': {'proto': 'tcp', 'port': '515'}, 'netbios-ssn': {'proto': 'tcp', 'port': '139'},
    'nfs': {'proto': 'tcp', 'port': '2049'}, 'nntp': {'proto': 'tcp', 'port': '119'},
    'pcanywhere-data': {'proto': 'tcp', 'port': '5631'}, 'pim-auto-rp': {'proto': 'tcp', 'port': '496'},
    'pop2': {'proto': 'tcp', 'port': '109'}, 'pop3': {'proto': 'tcp', 'port': '110'},
    'pptp': {'proto': 'tcp', 'port': '1723'}, 'rsh': {'proto': 'tcp', 'port': '514'},
    'rtsp': {'proto': 'tcp', 'port': '554'}, 'sip': {'proto': 'tcp', 'port': '5060'},
    'smtp': {'proto': 'tcp', 'port': '25'}, 'sqlnet': {'proto': 'tcp', 'port': '1521'},
    'ssh': {'proto': 'tcp', 'port': '22'}, 'sunrpc': {'proto': 'tcp', 'port': '111'},
    'tacacs': {'proto': 'tcp', 'port': '49'}, 'talk': {'proto': 'tcp', 'port': '517'},
    'telnet': {'proto': 'tcp', 'port': '23'}, 'uucp': {'proto': 'tcp', 'port': '540'},
    'whois': {'proto': 'tcp', 'port': '43'}, 'www': {'proto': 'tcp', 'port': '80'},
    'biff': {'proto': 'udp', 'port': '512'}, 'bootpc': {'proto': 'udp', 'port': '68'},
    'bootps': {'proto': 'udp', 'port': '67'}, 'cifs-udp': {'proto': 'udp', 'port': '3020'},
    'discard-udp': {'proto': 'udp', 'port': '9'}, 'dnsix': {'proto': 'udp', 'port': '195'},
    'domain-udp': {'proto': 'udp', 'port': '53'}, 'echo-udp': {'proto': 'udp', 'port': '7'},
    'http-udp': {'proto': 'udp', 'port': '80'}, 'isakmp': {'proto': 'udp', 'port': '500'},
    'kerberos-udp': {'proto': 'udp', 'port': '88'}, 'mobile-ip': {'proto': 'udp', 'port': '434'},
    'nameserver': {'proto': 'udp', 'port': '42'}, 'netbios-dgm': {'proto': 'udp', 'port': '138'},
    'netbios-ns': {'proto': 'udp', 'port': '137'}, 'nfs-udp': {'proto': 'udp', 'port': '2049'},
    'ntp': {'proto': 'udp', 'port': '123'}, 'pcanywhere-status': {'proto': 'udp', 'port': '5632'},
    'pim-auto-rp-udp': {'proto': 'udp', 'port': '496'}, 'radius': {'proto': 'udp', 'port': '1645'},
    'radius-acct': {'proto': 'udp', 'port': '1646'}, 'rip': {'proto': 'udp', 'port': '520'},
    'secureid-udp': {'proto': 'udp', 'port': '5510'}, 'sip-udp': {'proto': 'udp', 'port': '5060'},
    'snmp': {'proto': 'udp', 'port': '161'}, 'snmptrap': {'proto': 'udp', 'port': '162'},
    'sunrpc-udp': {'proto': 'udp', 'port': '111'}, 'syslog': {'proto': 'udp', 'port': '514'},
    'tacacs-udp': {'proto': 'udp', 'port': '49'}, 'talk-udp': {'proto': 'udp', 'port': '517'},
    'tftp': {'proto': 'udp', 'port': '69'}, 'time': {'proto': 'udp', 'port': '37'},
    'who': {'proto': 'udp', 'port': '513'}, 'www-udp': {'proto': 'udp', 'port': '80'},
    'xdmcp': {'proto': 'udp', 'port': '177'},
    'icmp': {'proto': 'icmp', 'port': None}, 'esp': {'proto': 'esp', 'port': None},
    'ah': {'proto': 'ah', 'port': None},
}

# --- Helper Functions ---
def clean_name(name):
    return name.strip('"').replace(' ', '_').replace('.', '-')

def convert_to_cidr(ip, mask):
    try:
        from ipaddress import ip_network
        return str(ip_network(f"{ip}/{mask}", strict=False))
    except (ValueError, ImportError):
        return None

# --- Parsers ---
def parse_running_config(file_content):
    structure = {
        'hostname': 'asa-config', 'interfaces': {}, 'network_objects': {}, 'network_object_groups': {},
        'service_objects': {}, 'service_object_groups': {}, 'acls': [], 'acl_applications': []
    }
    hostname_match = re.search(r"^hostname (\S+)", file_content, re.MULTILINE)
    if hostname_match: structure['hostname'] = hostname_match.group(1)
    
    structure['acls'] = re.findall(r"^access-list .*", file_content, re.MULTILINE)
    structure['acl_applications'] = re.findall(r"^access-group .*", file_content, re.MULTILINE)

    interface_blocks = re.findall(r"^(interface .*?)(?=^interface |\Z)", file_content, re.DOTALL | re.MULTILINE)
    for block in interface_blocks:
        if_name_match = re.search(r"interface (\S+)", block)
        if not if_name_match: continue
        physical_name = if_name_match.group(1)
        structure['interfaces'][physical_name] = {'physical_name': physical_name}
        match = re.search(r"nameif (.*)", block, re.MULTILINE)
        if match: structure['interfaces'][physical_name]['nameif'] = match.group(1).strip()

    block_pattern = r"^{block_type} (.*?)\n((?: .*\n)*)"
    for obj_type in ['network', 'service']:
        for match in re.finditer(block_pattern.format(block_type=f"object-group {obj_type}"), file_content, re.MULTILINE):
            name, body = match.group(1).strip(), match.group(2)
            structure[f'{obj_type}_object_groups'][name] = f"object-group {obj_type} {name}\n{body}".strip()
        for match in re.finditer(block_pattern.format(block_type=f"object {obj_type}"), file_content, re.MULTILINE):
            name, body = match.group(1).strip(), match.group(2)
            structure[f'{obj_type}_objects'][name] = f"object {obj_type} {name}\n{body}".strip()
    return structure

def parse_show_route(file_content):
    from ipaddress import ip_network
    routing_table = []
    route_pattern = re.compile(r"^[A-Za-z\*\s]+?(\d{1,3}(?:\.\d{1,3}){3})\s+(\d{1,3}(?:\.\d{1,3}){3})\s+.*?,\s*([^\s,]+)")
    for line in file_content.splitlines():
        match = route_pattern.match(line.strip())
        if match:
            network, mask, if_name = match.groups()
            if network == '0.0.0.0' and mask == '0.0.0.0': continue
            cidr = convert_to_cidr(network, mask)
            if cidr:
                routing_table.append({'cidr': ip_network(cidr), 'if_name': if_name})
    routing_table.sort(key=lambda x: x['cidr'].prefixlen, reverse=True)
    return routing_table

# --- Translation Functions ---
def translate_objects_and_services(asa_config):
    results = {'addresses': [], 'address_sets': [], 'applications': [], 'application_sets': []}
    
    for name, block in asa_config['network_objects'].items():
        obj_name = clean_name(name)
        host_match = re.search(r'host (\S+)', block)
        subnet_match = re.search(r'subnet (\S+) (\S+)', block)
        if host_match: results['addresses'].append(f"set security address-book global address {obj_name} {host_match.group(1)}/32")
        elif subnet_match: results['addresses'].append(f"set security address-book global address {obj_name} {convert_to_cidr(subnet_match.group(1), subnet_match.group(2))}")

    for name, block in asa_config['network_object_groups'].items():
        group_name = clean_name(name)
        for line in block.split('\n')[1:]:
            parts = line.strip().split()
            if not parts: continue
            if parts[0] == 'network-object' and parts[1] == 'object': results['address_sets'].append(f"set security address-book global address-set {group_name} address {clean_name(parts[2])}")
            elif parts[0] == 'network-object' and parts[1] == 'host': results['address_sets'].append(f"set security address-book global address-set {group_name} address {parts[2]}/32")
            elif parts[0] == 'network-object': results['address_sets'].append(f"set security address-book global address-set {group_name} address {convert_to_cidr(parts[1], parts[2])}")
    
    for name, block in asa_config['service_objects'].items():
        match = re.search(r'service (\w+) destination eq (\S+)', block)
        if match:
            proto, port_or_name = match.groups()
            port = CISCO_SERVICE_TO_PORT_MAP.get(port_or_name, {}).get('port', port_or_name)
            app_name = f"{proto}_{port}"
            results['applications'].append(f"set applications application {app_name} protocol {proto} destination-port {port}")

    for name, block in asa_config['service_object_groups'].items():
        group_name = clean_name(name)
        for line in block.split('\n')[1:]:
            line = line.strip()
            if not line.startswith('service-object'): continue
            parts = line.split()
            custom_app_name = None
            proto = parts[1]
            if len(parts) == 2 and parts[1] != 'object':
                app_proto_info = CISCO_SERVICE_TO_PORT_MAP.get(proto, {})
                if app_proto_info and app_proto_info.get('port') is None:
                    custom_app_name = proto
                    results['applications'].append(f"set applications application {custom_app_name} protocol {proto}")
                else: continue
            elif len(parts) > 3:
                try:
                    if parts[2] == 'destination' and parts[3] == 'eq':
                        port_or_name = parts[4]
                        port = CISCO_SERVICE_TO_PORT_MAP.get(port_or_name, {}).get('port', port_or_name)
                        custom_app_name = f"{proto}_{port}"
                        results['applications'].append(f"set applications application {custom_app_name} protocol {proto} destination-port {port}")
                    elif parts[2] == 'destination' and parts[3] == 'range':
                        start_val, end_val = parts[4], parts[5]
                        start_port = CISCO_SERVICE_TO_PORT_MAP.get(start_val, {}).get('port', start_val)
                        end_port = CISCO_SERVICE_TO_PORT_MAP.get(end_val, {}).get('port', end_val)
                        custom_app_name = f"{proto}_{start_port}-{end_port}"
                        results['applications'].append(f"set applications application {custom_app_name} protocol {proto} destination-port {start_port}-{end_port}")
                except IndexError: continue
            if custom_app_name:
                results['application_sets'].append(f"set applications application-set {group_name} application {custom_app_name}")
    return results

def translate_acls(asa_config, routing_table):
    from ipaddress import ip_address
    policies, new_addrs, new_apps = [], [], []

    def find_zone_from_routing_table(ip_str):
        if not ip_str or ip_str == 'any' or ip_str.startswith('object'): return 'untrust'
        try:
            target_ip = ip_address(ip_str.split('/')[0])
            for route in routing_table:
                if target_ip in route['cidr']: return ZONE_MAP.get(route['if_name'], route['if_name'])
        except (ValueError, ImportError): return 'untrust'
        return 'untrust'

    def parse_addr(parts, idx):
        """Parse an address field (any/host/object/object-group/network-mask) starting at idx."""
        if idx >= len(parts): return 'any', idx
        token = parts[idx]
        if token in ('any', 'any4'): return 'any', idx + 1
        if token in ('host', 'object', 'object-group', 'interface'):
            return f"{token} {parts[idx+1]}", idx + 2
        if re.match(r'\d', token): return f"{parts[idx]} {parts[idx+1]}", idx + 2
        return token, idx + 1

    def parse_port_op(parts, idx, allow_obj_group=False):
        """Parse optional port operator (eq/gt/lt/neq/range/object-group) at idx."""
        if idx >= len(parts): return None, idx
        token = parts[idx]
        if token in ('eq', 'gt', 'lt', 'neq') and idx + 1 < len(parts):
            return (token, parts[idx+1]), idx + 2
        if token == 'range' and idx + 2 < len(parts):
            return ('range', parts[idx+1], parts[idx+2]), idx + 3
        if allow_obj_group and token == 'object-group' and idx + 1 < len(parts):
            return ('object-group', parts[idx+1]), idx + 2
        return None, idx

    acl_map = {line.split()[1]: [] for line in asa_config['acls']}
    for line in asa_config['acls']: acl_map[line.split()[1]].append(line)
    active_acls = {app.split()[1] for app in asa_config['acl_applications']}

    for acl_name in active_acls:
        if acl_name not in acl_map: continue
        for i, acl_line in enumerate(acl_map[acl_name]):
            try:
                parts = acl_line.split()
                if 'extended' not in parts: continue
                action_idx = parts.index('extended') + 1
                action = parts[action_idx]
                idx = action_idx + 1

                # --- Parse protocol field ---
                proto = parts[idx]
                svc_group_name = None
                idx += 1
                if proto == 'object-group':
                    svc_group_name = parts[idx]
                    idx += 1

                # --- Parse source address ---
                src_part, idx = parse_addr(parts, idx)

                # --- Skip optional source port operators (TCP/UDP only) ---
                if proto in ('tcp', 'udp', '6', '17') and not svc_group_name:
                    _, new_idx = parse_port_op(parts, idx)
                    if new_idx != idx: idx = new_idx

                # --- Parse destination address ---
                dst_part, idx = parse_addr(parts, idx)

                # --- Parse optional destination port/service operator ---
                dst_port_op = None
                if proto in ('tcp', 'udp', '6', '17') and not svc_group_name:
                    dst_port_op, idx = parse_port_op(parts, idx, allow_obj_group=True)

            except (ValueError, IndexError): continue

            pol_name = f"{clean_name(acl_name)}-{i+1}"

            def proc_addr(part, suffix):
                if part == "any": return "any", "any"
                if part.startswith("host"):
                    ip = part.split()[1]; addr_name = f"HOST-{ip.replace('.', '-')}"
                    new_addrs.append(f"set security address-book global address {addr_name} {ip}/32")
                    return ip, addr_name
                if part.startswith("object-group"): return None, clean_name(part.split()[1])
                if part.startswith("object"): return None, clean_name(part.split()[1])
                if part.startswith("interface"): return None, "any"
                try:
                    ip, mask = part.split(); cidr = convert_to_cidr(ip, mask)
                    if cidr:
                        addr_name = f"NET-{pol_name}-{suffix}"; new_addrs.append(f"set security address-book global address {addr_name} {cidr}")
                        return cidr, addr_name
                except ValueError: pass
                return None, clean_name(part)

            src_ip_str, src_name = proc_addr(src_part, 'src')
            dst_ip_str, dst_name = proc_addr(dst_part, 'dst')

            from_zone = find_zone_from_routing_table(src_ip_str)
            to_zone = find_zone_from_routing_table(dst_ip_str)

            # --- Determine application ---
            if svc_group_name:
                app_val = clean_name(svc_group_name)
            elif dst_port_op:
                op = dst_port_op[0]
                if op == 'eq':
                    port_or_name = dst_port_op[1]
                    port = CISCO_SERVICE_TO_PORT_MAP.get(port_or_name, {}).get('port', port_or_name)
                    p = CISCO_SERVICE_TO_PORT_MAP.get(port_or_name, {}).get('proto', proto)
                    app_val = f"{p}_{port}"
                    new_apps.append(f"set applications application {app_val} protocol {p} destination-port {port}")
                elif op == 'gt':
                    port_num = int(dst_port_op[1])
                    port_range = f"{port_num + 1}-65535"
                    app_val = f"{proto}_{port_range}"
                    new_apps.append(f"set applications application {app_val} protocol {proto} destination-port {port_range}")
                elif op == 'lt':
                    port_num = int(dst_port_op[1])
                    port_range = f"1-{port_num - 1}"
                    app_val = f"{proto}_{port_range}"
                    new_apps.append(f"set applications application {app_val} protocol {proto} destination-port {port_range}")
                elif op == 'neq':
                    app_val = "any"
                elif op == 'range':
                    start_val, end_val = dst_port_op[1], dst_port_op[2]
                    start_port = CISCO_SERVICE_TO_PORT_MAP.get(start_val, {}).get('port', start_val)
                    end_port = CISCO_SERVICE_TO_PORT_MAP.get(end_val, {}).get('port', end_val)
                    app_val = f"{proto}_{start_port}-{end_port}"
                    new_apps.append(f"set applications application {app_val} protocol {proto} destination-port {start_port}-{end_port}")
                elif op == 'object-group':
                    app_val = clean_name(dst_port_op[1])
                else:
                    app_val = "any"
            else:
                proto_lookup = CISCO_SERVICE_TO_PORT_MAP.get(proto)
                if proto_lookup and proto_lookup.get('port') is None:
                    app_val = proto
                    new_apps.append(f"set applications application {app_val} protocol {proto}")
                else:
                    app_val = "any"

            policies.append(f"set security policies from-zone {from_zone} to-zone {to_zone} policy {pol_name} match source-address {src_name} destination-address {dst_name} application {app_val}")
            policies.append(f"set security policies from-zone {from_zone} to-zone {to_zone} policy {pol_name} then {action}")

    return policies, new_addrs, new_apps

# --- Main Application Logic ---
def process_and_write_files(running_config_content, route_content):
    asa_config = parse_running_config(running_config_content)
    routing_table = parse_show_route(route_content)
    hostname = asa_config['hostname']
    base_output_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output", hostname)
    juniper_dir, cisco_dir = os.path.join(base_output_dir, "juniper"), os.path.join(base_output_dir, "cisco")
    os.makedirs(juniper_dir, exist_ok=True); os.makedirs(cisco_dir, exist_ok=True)

    obj_svc_translations = translate_objects_and_services(asa_config)
    policies_list, acl_addrs, acl_apps = translate_acls(asa_config, routing_table)
    
    obj_svc_translations['addresses'].extend(acl_addrs)
    obj_svc_translations['applications'].extend(acl_apps)

    output_files = {
        os.path.join(cisco_dir, f"{hostname}_cisco_network_objects.txt"): list(asa_config['network_objects'].values()),
        os.path.join(cisco_dir, f"{hostname}_cisco_network_object_groups.txt"): list(asa_config['network_object_groups'].values()),
        os.path.join(cisco_dir, f"{hostname}_cisco_service_objects.txt"): list(asa_config['service_objects'].values()),
        os.path.join(cisco_dir, f"{hostname}_cisco_service_object_groups.txt"): list(asa_config['service_object_groups'].values()),
        os.path.join(cisco_dir, f"{hostname}_cisco_acls.txt"): asa_config['acls'],
        os.path.join(juniper_dir, f"{hostname}_juniper_addresses.txt"): sorted(list(set(obj_svc_translations['addresses']))),
        os.path.join(juniper_dir, f"{hostname}_juniper_address_sets.txt"): sorted(list(set(obj_svc_translations['address_sets']))),
        os.path.join(juniper_dir, f"{hostname}_juniper_applications.txt"): sorted(list(set(obj_svc_translations['applications']))),
        os.path.join(juniper_dir, f"{hostname}_juniper_application_sets.txt"): sorted(list(set(obj_svc_translations['application_sets']))),
        os.path.join(juniper_dir, f"{hostname}_juniper_policies.txt"): policies_list,
    }

    for path, data in output_files.items():
        if not data: continue
        with open(path, 'w', encoding='utf-8') as f: f.write("\n".join(data))
        
    return base_output_dir

# --- GUI Class ---
class ConverterApp:
    def __init__(self, root):
        self.root = root
        self.root.title("ASA to SRX Converter")
        self.root.geometry("600x250")
        self.run_config_path, self.route_path = None, None
        frame = tk.Frame(root, padx=10, pady=10)
        frame.pack(expand=True, fill="both")
        run_config_frame = tk.Frame(frame)
        run_config_frame.pack(fill='x', pady=5)
        run_config_button = tk.Button(run_config_frame, text="Select 'show run' file", command=self.select_run_config)
        run_config_button.pack(side="left", padx=(0, 10))
        self.run_config_label = tk.Label(run_config_frame, text="No file selected", fg="grey")
        self.run_config_label.pack(side="left")
        route_frame = tk.Frame(frame)
        route_frame.pack(fill='x', pady=5)
        route_button = tk.Button(route_frame, text="Select 'show route' file", command=self.select_route_file)
        route_button.pack(side="left", padx=(0, 10))
        self.route_label = tk.Label(route_frame, text="No file selected", fg="grey")
        self.route_label.pack(side="left")
        button_frame = tk.Frame(frame)
        button_frame.pack(pady=20)
        run_button = tk.Button(button_frame, text="Run Conversion", command=self.run_conversion, width=15, height=2)
        run_button.pack(side="left", padx=10)
        exit_button = tk.Button(button_frame, text="Exit", command=root.quit, width=15, height=2)
        exit_button.pack(side="left", padx=10)

    def select_run_config(self):
        path = filedialog.askopenfilename(title="Select 'show running-config' file", filetypes=(("Text files", "*.txt"), ("All files", "*.*")))
        if path:
            self.run_config_path = path
            self.run_config_label.config(text=os.path.basename(path), fg="black")

    def select_route_file(self):
        path = filedialog.askopenfilename(title="Select 'show route' file", filetypes=(("Text files", "*.txt"), ("All files", "*.*")))
        if path:
            self.route_path = path
            self.route_label.config(text=os.path.basename(path), fg="black")

    def run_conversion(self):
        if not self.run_config_path or not self.route_path:
            messagebox.showerror("Error", "Please select both a 'run' and 'route' file.")
            return
        try:
            with open(self.run_config_path, 'r', encoding='utf-8', errors='ignore') as f: run_content = f.read()
            with open(self.route_path, 'r', encoding='utf-8', errors='ignore') as f: route_content = f.read()
            output_dir = process_and_write_files(run_content, route_content)
            messagebox.showinfo("Success", f"Conversion complete!\nFiles saved in:\n{output_dir}")
        except Exception as e:
            messagebox.showerror("An Error Occurred", f"An unexpected error occurred during conversion:\n{e}")

# --- Main Execution ---
if __name__ == "__main__":
    try:
        from ipaddress import ip_address
    except ImportError:
        messagebox.showerror("Dependency Error", "This script requires Python 3.3+ for the 'ipaddress' module.")
        sys.exit(1)
    root = tk.Tk()
    app = ConverterApp(root)
    root.mainloop()
