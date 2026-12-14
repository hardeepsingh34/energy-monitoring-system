import socket
import ipaddress
import psutil


class NetworkInterfaceManager:

    @staticmethod
    def get_interfaces():

        interfaces = psutil.net_if_addrs()
        stats = psutil.net_if_stats()

        results = []

        for interface_name, addresses in interfaces.items():

            interface_stats = stats.get(interface_name)

            if not interface_stats:
                continue

            if not interface_stats.isup:
                continue

            for address in addresses:

                if address.family != socket.AF_INET:
                    continue

                if not address.netmask:
                    continue

                ip = ipaddress.ip_address(address.address)

                if ip.is_loopback or ip.is_link_local:
                    continue

                try:

                    network = ipaddress.ip_network(
                        f"{address.address}/{address.netmask}",
                        strict=False
                    )

                    results.append({
                        "interface": interface_name,
                        "ip_address": address.address,
                        "subnet_mask": address.netmask,
                        "network": str(network),
                        "prefix_length": network.prefixlen,
                        "network_address": str(
                            network.network_address
                        ),
                        "broadcast_address": str(
                            network.broadcast_address
                        ),
                        "speed_mbps": interface_stats.speed,
                        "status": "active"
                    })

                except ValueError:
                    continue

        return results


if __name__ == "__main__":

    interfaces = NetworkInterfaceManager.get_interfaces()

    print("\n===== AVAILABLE NETWORK INTERFACES =====\n")

    for interface in interfaces:

        for key, value in interface.items():
            print(f"{key}: {value}")

        print("-" * 45)