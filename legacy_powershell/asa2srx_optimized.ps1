<#          _____         ___   _____ _____  __   __
     /\    / ____|  /\   |__ \ / ____|  __ \ \ \ / /
    /  \  | (___   /  \     ) | (___ | |__  | \ V / 
   / /\ \  \___ \ / /\ \   / / \___ \|  _  /   > <  
  / ____ \ ____) / ____ \ / /_ ____) | | \ \  / . \ 
 /_/    \_\_____/_/    \_\____|_____/|_|  \_\/_/ \_\
                                               
Version 1.0                                           
11JUL2024
Future enhancements planned:
    - Service/application hashtable
    - Destination addresses edge case lookup, i.e. single host with two matching subnets
    - BGP ACL translation
    - Source and destination being hosts, and matching them to zones
    - Class map and policy map translation
    - Performance enhancements
    - Modularity
    - Optimize regex
    - Accomodate for Cisco "gt #" ACLs (greater than port#)
#>

#Add-Type -AssemblyName System.Windows.Forms

# Prompts for file selection using a Windows Form
function Select-InputFile {
    $OpenFileDialog = New-Object System.Windows.Forms.OpenFileDialog
    $OpenFileDialog.Filter = "Text files (*.txt)|*.txt|All files (*.*)|*.*"
    if ($OpenFileDialog.ShowDialog() -eq "OK") {
        return $OpenFileDialog.FileName
    } else {
        Write-Error "No file selected. Exiting script."
        exit
    }
}

# Initialize directory and lists
$ciscoConfigFile = Select-InputFile
$Dir = Get-Item $ciscoConfigFile | Select-Object -ExpandProperty DirectoryName
$Path = $Dir

# Initialize hashtable to store zone addresses
$ZoneAddresses = @{}

# Regex patterns to match relevant lines
$interfacePattern = "^interface (\S+)"
$addressPattern = "^object network (\S+)"
$addressRangePattern = "^ network-object (\d+\.\d+\.\d+\.\d+ \d+\.\d+\.\d+\.\d+)"
$addressSubnetPattern = "^ subnet (\d+\.\d+\.\d+\.\d+ \d+\.\d+\.\d+\.\d+)"
$addressHostPattern = "^ host (\d+\.\d+\.\d+\.\d+)"
$accessGroupPattern = "^access-group (\S+) (?:(in|out)) interface (\S+)"
$routePattern = "^route (\S+) (\d+\.\d+\.\d+\.\d+ \d+\.\d+\.\d+\.\d+) (\d+\.\d+\.\d+\.\d+)"

# Initialize variables to store current context
$currentInterface = $null
$currentObject = $null

# Create lists to write to
$AddList = New-Object System.Collections.Generic.List[System.Object]
$AppsList = New-Object System.Collections.Generic.List[System.Object]
$AddSetList = New-Object System.Collections.Generic.List[System.Object]
$AppSetList = New-Object System.Collections.Generic.List[System.Object]
$PoliciesList = New-Object System.Collections.Generic.List[System.Object]
$NetObjList = New-Object System.Collections.Generic.List[System.Object]
$SerObjList = New-Object System.Collections.Generic.List[System.Object]
$NetGrpList = New-Object System.Collections.Generic.List[System.Object]
$SerGrpList = New-Object System.Collections.Generic.List[System.Object]
$ACLsList = New-Object System.Collections.Generic.List[System.Object]

$content = Get-Content $ciscoConfigFile

# Converts subnet mask to CIDR notation
function ConvertTo-Cidr {
    param ($ip, $mask)

    $binaryMask = [Convert]::ToString([IPAddress]::Parse($mask).Address, 2)
    $bits = ($binaryMask.ToCharArray() | Where-Object { $_ -eq '1' }).Length
    return "$ip/$bits"
}

# Cleans up object/group names; replaces spaces with _; replaces . with - for policies; replaces _ with / for addresses
function Clean-Name {
    param($name, $addy)
    if ($name -cmatch '"(.*)"') {
        $name = $matches[1].Replace(' ', '_')
    } else {
        $name = $name.Replace(' ', '_')
    }
    if ($addy) {
        if ($name -cmatch "\.") {
            $name = $name.Replace('_', '/')
        }
    } else {
        if ($name -cmatch "\.") {
            $name = $name.Replace('.', '-')
        }
    }
    return "$name"
}

# Determines the destination zone based on the destination address
function Get-DestinationZone {
    param (
        [string]$destinationAddress,
        [hashtable]$zoneAddresses
    )
    
    # Iterate through each zone and its associated addresses
    foreach ($zone in $zoneAddresses.Keys) {
        foreach ($address in $zoneAddresses[$zone]) {
            if (Test-AddressInRange -address $destinationAddress -range $address) {
                return $zone
            }
        }
    }

    # Return unknown if no match is found
    return "unknown"
}

# Checks if an address is within a given range
function Test-AddressInRange {
    param (
        [string]$address,
        [string]$range
    )

    # Convert address and range to IPNetwork objects for comparison
    try {
        $ipNetwork = [IPNetwork]::Parse($range)
        return [IPNetwork]::Contains($ipNetwork, $address)
    } catch {
        Write-Host "Invalid IP address or range: $address, $range"
        return $false
    }
}

# Defines a hashtable to map Cisco ASA services to Juniper SRX native services; not currently used
function Convert-CiscoToJuniperServices {
    $serviceMap = @{
        ftp          = "junos-ftp"
        http         = "junos-http"
        https        = "junos-https"
        ssh          = "junos-ssh"
        telnet       = "junos-telnet"
        dns_tcp      = "junos-dns-tcp"
        dns_udp      = "junos-dns-udp"
        snmp         = "junos-snmp"
        smtp         = "junos-smtp"
        pop3         = "junos-pop3"
        imap         = "junos-imap"
        ldaps_tcp    = "junos-ldp-tcp"
        ldaps_udp    = "junos-ldp-udp"
        tftp         = "udp/69"  # Custom as there is no direct junos service
        nntp         = "junos-nntp"
        ntp          = "junos-ntp"
        tacacs_tcp   = "junos-tacacs"
        tacacs_udp   = "junos-tacacs-udp"
        rdp          = "tcp/3389"  # Custom as there is no direct junos service
        ping         = "junos-ping"
        ping6        = "junos-ping6"
        bootpc       = "junos-bootpc"
        bootps       = "junos-bootps"
        msrpc        = "junos-msrpc"
        rip          = "junos-rip"
        ripng        = "junos-ripng"
        bgp          = "junos-bgp"
        ospf         = "junos-ospf"
        ospf3        = "junos-ospf3"
        irc          = "junos-irc"
        rlogin       = "junos-rlogin"
        rsh          = "junos-rsh"
        radius       = "junos-radius"
        radius_acct  = "junos-radius-acct"
        kerberos     = "junos-kerberos"
        kerberos_sec = "junos-kerberos-sec"
        nfs          = "junos-nfs"
        syslog       = "junos-syslog"
        pptp         = "junos-pptp"
        l2tp         = "junos-l2tp"
        radius_dtls  = "junos-radius-dtls"
        gre          = "junos-gre"
    }

    # Loop through the hashtable and create variables for each service
    foreach ($service in $serviceMap.Keys) {
        Set-Variable -Name $service -Value $serviceMap[$service] -Scope Global
    }
}

# Handles network object to address conversion
function Handle-NetworkObject {
    param ($line)
    if ($line -match "object network (\S+)") {
        $global:networkObjectName = Clean-Name $matches[1]
        $NetObjList.Add($line)
    } elseif ($line -match "^\ssubnet (.*) (.*)") {
        $subnet = $matches[1]
        $mask = $matches[2]
        $cidr = ConvertTo-Cidr -ip $subnet -mask $mask
        $NetObjList.Add($line)
        $AddList.Add("set security address-book global address $global:networkObjectName $cidr")
    } elseif ($line -match "^\shost (.*)") {
        $ip = $matches[1]
        $NetObjList.Add($line)
        $AddList.Add("set security address-book global address $global:networkObjectName $ip/32")
    }
}

# Handles network object group to address-set conversion
function Handle-NetworkObjectGroup {
    param ($line)
    if ($line -match "^object-group network (\S+)") {
        $global:objectGroupName = Clean-Name $matches[1]
        $NetGrpList.Add($line)
    } elseif ($line -match "^\snetwork-object object (.*)") {
        $object = Clean-Name $matches[1]
        $NetGrpList.Add($line)
        $AddSetList.Add("set security address-book global address-set $global:objectGroupName address $object")
    } elseif ($line -match "^\snetwork-object (.*) (.*)") {
        $subnet = $matches[1]
        $mask = $matches[2]
        $cidr = ConvertTo-Cidr -ip $subnet -mask $mask
        $NetGrpList.Add($line)
        $AddSetList.Add("set security address-book global address-set $global:objectGroupName address $cidr")
    } elseif ($line -match "^\snetwork-object host (.*)") {
        $ip = $matches[1]
        $NetGrpList.Add($line)
        $AddSetList.Add("set security address-book global address-set $global:objectGroupName address $ip/32")
    }
}

# Handles service object to application conversion
function Handle-ServiceObject {
    param ($line)
    if ($line -match "^object service (\S+)") {
        $global:serviceObjectName = $matches[1]
        $SerObjList.Add($line)
    } elseif ($line -match "^\sservice (\w+) destination eq (.*)") {
        $protocol = $matches[1]
        $port = $matches[2]
        $SerObjList.Add($line)
        $AppsList.Add("set applications application $global:serviceObjectName protocol $protocol destination-port $port")
    } elseif ($line -match "^\sservice (.*) destination range (\S+) (\S+)") {
        $protocol = $matches[1]
        $portStart = $matches[2]
        $portEnd = $matches[3]
        $SerObjList.Add($line)
        $AppsList.Add("set applications application $global:serviceObjectName protocol $protocol destination-port $portStart-$portEnd")
    }
}

# Handles service object group to application group conversion
function Handle-ServiceObjectGroup {
    param ($line)
    if ($line -match "^object-group service (\S+)") {
        $global:objectGroupName = Clean-Name $matches[1]
        $SerGrpList.Add($line)
    } elseif ($line -match "^\sservice-object (\w+) destination eq (.*)") {
        $protocol = $matches[1]
        $port = $matches[2]
        $SerGrpList.Add($line)
        $AppSetList.Add("set applications application $global:objectGroupName protocol $protocol destination-port $port")
    } elseif ($line -match "service-object (\w+) destination range (\S+) (\S+)") {
        $protocol = $matches[1]
        $portStart = $matches[2]
        $portEnd = $matches[3]
        $AppSetList.Add("set applications application $global:objectGroupName protocol $protocol destination-port $portStart-$portEnd")
    }
}

# Handles interfaces and access groups
function Handle-InterfaceAccessGroup {
    param ($line)
    if ($line -match $interfacePattern) {
        $currentInterface = $matches[1]
    } elseif ($line -match $accessGroupPattern) {
        $aclName = $matches[1]
        $flowDirection = $matches[2]
        $interfaceName = $matches[3]
        $zone = switch ($interfaceName) {
            "outside" { "untrust" }
            "inside" { "trust" }
            "dmz" { "dmz" }
            default { "unknown" }
        }
        if (-not $ZoneAddresses.ContainsKey($zone)) {
            $ZoneAddresses[$zone] = @()
        }
        # Store the access-group to interface mapping (if needed for further processing)
        # $AccessGroupToInterface[$aclName] = $interfaceName
    }
}

# Adds addresses and routes to the zone table
function Handle-Routes {
    param ($line)
    if ($line -match $addressPattern) {
        $currentObject = $matches[1]
    } elseif ($line -match $addressRangePattern -or $line -match $addressHostPattern -or $line -match $addressSubnetPattern) {
        $address = $matches[1]
        $zone = switch ($currentInterface) {
            "GigabitEthernet0/0" { "untrust" }
            "GigabitEthernet0/1" { "trust" }
            "GigabitEthernet0/2" { "dmz" }
            default { "unknown" }
        }
        if (-not $ZoneAddresses.ContainsKey($zone)) {
            $ZoneAddresses[$zone] = @()
        }
        $ZoneAddresses[$zone] += $address
    }
    elseif ($line -match $routePattern) {
        $interfaceName = $matches[1]
        $routeNetwork = $matches[2]
        $nextHop = $matches[3]
        $zone = switch ($interfaceName) {
            "outside" { "untrust" }
            "inside" { "trust" }
            "dmz" { "dmz" }
            default { "unknown" }
        }
        $ZoneAddresses[$zone] += $routeNetwork
    }
}

# Handles ACL to policy conversion
function Handle-ACLsPolicies {
    param ($line)
    if ($line -match "^access-list (.*) extended (?:(permit|deny)) (?:(tcp|udp|ip|icmp)) (?:(any|object (\S+)|object-group (\S+))) (?:(any|object (\S+)|object-group (\S+))) range (\S+) (\S+)") {
        $policyName = Clean-Name $matches[1]
        $action = $matches[2]
        $protocol = $matches[3]
        $source = $matches[4].Replace("object ", '').Replace("object-group ", '')
        $destination = $matches[7].Replace("object ", '').Replace("object-group ", '')
        $portStart = $matches[10]
        $portEnd = $matches[11]
        $fromZone = $matches[1].Replace("outside_access_in", 'untrust').Replace("inside_access_in", 'trust')
        $toZone = "unknown"
        $ACLsList.Add($line)
        $global:serviceObjectName = "${protocol}_${portStart}_${portEnd}"
        $AppsList.Add("set applications application $global:serviceObjectName protocol $protocol destination-port $portStart-$portEnd")
        $PoliciesList.Add("set security policies from-zone $fromZone to-zone $toZone policy $policyName match source-address $source destination-address $destination application $global:serviceObjectName")
        $PoliciesList.Add("set security policies from-zone $fromZone to-zone $toZone policy $policyName then $action")
    } elseif ($line -match "^access-list (.*) extended (?:(permit|deny)) (?:(tcp|udp|ip|icmp)) (?:(any|object (\S+)|object-group (\S+))) (?:(any|object (\S+)|object-group (\S+))) eq (\S+)") {
        $policyName = Clean-Name $matches[1]
        $action = $matches[2]
        $protocol = $matches[3]
        $source = $matches[4].Replace("object ", '').Replace("object-group ", '')
        $destination = $matches[7].Replace("object ", '').Replace("object-group ", '')
        $port = $matches[10]
        $fromZone = $matches[1].Replace("outside_access_in", 'untrust').Replace("inside_access_in", 'trust')
        $toZone = "unknown"
        $ACLsList.Add($line)
        $global:serviceObjectName = "${protocol}_${port}"
        $AppsList.Add("set applications application $global:serviceObjectName protocol $protocol destination-port $port")
        $PoliciesList.Add("set security policies from-zone $fromZone to-zone $toZone policy $policyName match source-address $source destination-address $destination application $global:serviceObjectName")
        $PoliciesList.Add("set security policies from-zone $fromZone to-zone $toZone policy $policyName then $action")
    } elseif ($line -match "^access-list (.*) extended (?:(permit|deny)) (?:(tcp|udp|ip|icmp|object (\S+)|object-group (\S+))) (?:(any|object (\S+)|object-group (\S+))) (?:(any|object (\S+)|object-group (\S+)))") {
        $policyName = Clean-Name $matches[1]
        $action = $matches[2]
        $protocol = $matches[3].Replace("object ", '').Replace("object-group ", '')
        $source = $matches[6].Replace("object ", '').Replace("object-group ", '')
        $destination = $matches[9].Replace("object ", '').Replace("object-group ", '')
        $fromZone = $matches[1].Replace("outside_access_in", 'untrust').Replace("inside_access_in", 'trust')
        $toZone = "unknown"
        $ACLsList.Add($line)
        #$AppsList.Add("set applications application $global:serviceObjectName protocol $protocol destination-port $port")
        $PoliciesList.Add("set security policies from-zone $fromZone to-zone $toZone policy $policyName match source-address $source destination-address $destination application $protocol")
        $PoliciesList.Add("set security policies from-zone $fromZone to-zone $toZone policy $policyName then $action")
    }
}

# Main loop to parse the ASA configuration
foreach ($line in $content) {
    if ($line -match "^hostname (.*)") {
        $hostname = $matches[1]

        # Setup output files, paths, and file removal
        $AddFile = "${hostname}_juniper_addresses.txt"
        $AppsFile = "${hostname}_juniper_applications.txt"
        $AddSetFile = "${hostname}_juniper_address_sets.txt"
        $AppSetFile = "${hostname}_juniper_application_sets.txt"
        $PoliciesFile = "${hostname}_juniper_policies.txt"
        $NetObjFile = "${hostname}_cisco_network_objects.txt"
        $SerObjFile = "${hostname}_cisco_service_objects.txt"
        $NetGrpFile = "${hostname}_cisco_object_groups_network.txt"
        $SerGrpFile = "${hostname}_cisco_object_groups_service.txt"
        $ACLsFile = "${hostname}_cisco_acls.txt"

        $srxpath = "$Path\$hostname\juniper"
        $asapath = "$Path\$hostname\cisco"
        $AddPath = "$srxpath\$AddFile"
        $AppsPath = "$srxpath\$AppsFile"
        $AddSetPath = "$srxpath\$AddSetFile"
        $AppSetPath = "$srxpath\$AppSetFile"
        $PoliciesPath = "$srxpath\$PoliciesFile"
        $NetObjPath = "$asapath\$NetObjFile"
        $SerObjPath = "$asapath\$SerObjFile"
        $NetGrpPath = "$asapath\$NetGrpFile"
        $SerGrpPath = "$asapath\$SerGrpFile"
        $ACLsPath = "$asapath\$ACLsFile"

        if (-not (Test-Path $srxpath)) {
            New-Item -Path $srxpath -ItemType Directory
        }
        if (-not (Test-Path $asapath)) {
            New-Item -Path $asapath -ItemType Directory
        }
        Remove-Item -Path $AddPath -ErrorAction Ignore
        Remove-Item -Path $AppsPath -ErrorAction Ignore
        Remove-Item -Path $AddSetPath -ErrorAction Ignore
        Remove-Item -Path $AppSetPath -ErrorAction Ignore
        Remove-Item -Path $PoliciesPath -ErrorAction Ignore
        Remove-Item -Path $NetObjPath -ErrorAction Ignore
        Remove-Item -Path $SerObjPath -ErrorAction Ignore
        Remove-Item -Path $NetGrpPath -ErrorAction Ignore
        Remove-Item -Path $SerGrpPath -ErrorAction Ignore
        Remove-Item -Path $ACLsPath -ErrorAction Ignore
        New-Item -Path $AddPath -ItemType File
        New-Item -Path $AppsPath -ItemType File
        New-Item -Path $AddSetPath -ItemType File
        New-Item -Path $AppSetPath -ItemType File
        New-Item -Path $PoliciesPath -ItemType File
        New-Item -Path $NetObjPath -ItemType File
        New-Item -Path $SerObjPath -ItemType File
        New-Item -Path $NetGrpPath -ItemType File
        New-Item -Path $SerGrpPath -ItemType File
        New-Item -Path $ACLsPath -ItemType File
    }

    # Call the modular functions for different configurations
    Handle-NetworkObject -line $line
    Handle-NetworkObjectGroup -line $line
    Handle-ServiceObject -line $line
    Handle-ServiceObjectGroup -line $line
    Handle-InterfaceAccessGroup -line $line
    Handle-Routes -line $line
    Handle-ACLsPolicies -line $line
}

# Writes lists that are in memory to files
Add-Content -Path $AddPath -Value $AddList
Add-Content -Path $AppsPath -Value $AppsList
Add-Content -Path $AddSetPath -Value $AddSetList
Add-Content -Path $AppSetPath -Value $AppSetList
Add-Content -Path $PoliciesPath -Value $PoliciesList
Add-Content -Path $NetObjPath -Value $NetObjList
Add-Content -Path $SerObjPath -Value $SerObjList
Add-Content -Path $NetGrpPath -Value $NetGrpList
Add-Content -Path $SerGrpPath -Value $SerGrpList
Add-Content -Path $ACLsPath -Value $ACLsList

Invoke-Item $Path
