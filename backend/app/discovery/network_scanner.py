import asyncio
import ipaddress
import time

from app.discovery.network_interfaces import NetworkInterfaceManager


class NetworkScanner:

    def __init__(self, timeout=0.5, concurrency=10):

        self.timeout = timeout
        self.semaphore = asyncio.Semaphore(concurrency)

    async def check_port(self, ip, port, source_ip):

        async with self.semaphore:

            start_time = time.perf_counter()
            writer = None

            try:

                reader, writer = await asyncio.wait_for(
                    asyncio.open_connection(
                        host=ip,
                        port=port,
                        local_addr=(source_ip, 0)
                    ),
                    timeout=self.timeout
                )

                response_time = (
                    time.perf_counter() - start_time
                ) * 1000

                return {
                    "ip_address": ip,
                    "port": port,
                    "status": "reachable",
                    "possible_protocol": "Modbus TCP",
                    "response_time_ms": round(
                        response_time, 2
                    )
                }

            except (asyncio.TimeoutError, OSError):

                return None

            finally:

                if writer is not None:

                    writer.close()

                    try:
                        await writer.wait_closed()
                    except OSError:
                        pass

                await asyncio.sleep(0.05)

    async def scan_network(self, network, source_ip):

        subnet = ipaddress.ip_network(
            network,
            strict=False
        )

        if subnet.version != 4:
            raise ValueError("Only IPv4 is supported")

        if subnet.num_addresses > 256:
            raise ValueError(
                "Select an approved /24 or smaller network"
            )

        if ipaddress.ip_address(source_ip) not in subnet:
            raise ValueError(
                "Source IP must belong to selected network"
            )

        hosts = [
            str(ip)
            for ip in subnet.hosts()
            if str(ip) != source_ip
        ]

        print(f"\nScanning network: {network}")
        print(f"Source IP: {source_ip}")
        print(f"Total hosts: {len(hosts)}")
        print("Checking Modbus TCP port 502...\n")

        start_time = time.perf_counter()

        tasks = [
            self.check_port(ip, 502, source_ip)
            for ip in hosts
        ]

        results = await asyncio.gather(*tasks)

        discovered_devices = [
            result
            for result in results
            if result is not None
        ]

        discovered_devices.sort(
            key=lambda device: ipaddress.ip_address(
                device["ip_address"]
            )
        )

        scan_time = time.perf_counter() - start_time

        return {
            "network": network,
            "scanned_hosts": len(hosts),
            "discovered_devices": len(discovered_devices),
            "scan_time_seconds": round(scan_time, 2),
            "devices": discovered_devices
        }


    async def scan_virtual_meters(
        self,
        start_port=1502,
        end_port=1601,
    ):
        if not 1 <= start_port <= end_port <= 65535:
            raise ValueError("Invalid port range")

        if end_port - start_port + 1 > 500:
            raise ValueError("Maximum 500 ports per scan")

        host = "127.0.0.1"

        start_time = time.perf_counter()

        tasks = [
            self.check_port(
                ip=host,
                port=port,
                source_ip=host,
            )
            for port in range(
                start_port,
                end_port + 1,
            )
        ]

        results = await asyncio.gather(*tasks)

        discovered_devices = [
            result
            for result in results
            if result is not None
        ]

        discovered_devices.sort(
            key=lambda device: device["port"]
        )

        return {
            "network": "127.0.0.1/32",
            "scan_type": "virtual",
            "scanned_ports": end_port - start_port + 1,
            "discovered_devices": len(discovered_devices),
            "scan_time_seconds": round(
                time.perf_counter() - start_time,
                2,
            ),
            "devices": discovered_devices,
        }

async def main():

    interfaces = NetworkInterfaceManager.get_interfaces()

    if not interfaces:
        print("No active network interfaces found.")
        return

    print("\n===== SELECT NETWORK INTERFACE =====\n")

    for index, interface in enumerate(interfaces, start=1):

        print(
            f"{index}. {interface['interface']} | "
            f"{interface['ip_address']} | "
            f"{interface['network']}"
        )

    try:

        choice = int(input("\nSelect interface: "))

        if not 1 <= choice <= len(interfaces):
            print("Invalid selection.")
            return

        selected = interfaces[choice - 1]

    except ValueError:

        print("Please enter a valid number.")
        return

    print(f"\nSelected: {selected['network']}")

    confirm = input(
        "Confirm this is an approved test network (yes/no): "
    )

    if confirm.strip().lower() != "yes":
        print("Scan cancelled.")
        return

    scanner = NetworkScanner(
        timeout=0.5,
        concurrency=10
    )

    results = await scanner.scan_network(
        network=selected["network"],
        source_ip=selected["ip_address"]
    )

    print("\n===== NETWORK SCAN RESULTS =====\n")

    print(f"Network: {results['network']}")
    print(f"Scanned hosts: {results['scanned_hosts']}")
    print(
        f"Discovered endpoints: "
        f"{results['discovered_devices']}"
    )
    print(
        f"Scan time: "
        f"{results['scan_time_seconds']} seconds"
    )

    for device in results["devices"]:

        print("-" * 45)

        for key, value in device.items():
            print(f"{key}: {value}")

    if not results["devices"]:

        print("\nNo reachable Modbus TCP endpoints found.")


if __name__ == "__main__":

    asyncio.run(main())