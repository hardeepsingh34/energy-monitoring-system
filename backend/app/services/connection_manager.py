import asyncio
import time
from datetime import datetime, timezone
from app.protocols.modbus_tcp import ModbusTCPReader


class ManagedDevice:
    def __init__(self, device, driver):
        self.device = device
        self.driver = driver
        self.device_id = f"{device['ip_address']}:{device.get('port', 502)}:{device.get('unit_id', 1)}"
        self.reader = ModbusTCPReader(device=device, driver=driver)
        self.lock = asyncio.Lock()
        self.status = 'disconnected'
        self.latest_readings = None
        self.last_success = self.last_attempt = self.last_error = None
        self.read_time_ms = None
        self.successful_reads = self.failed_reads = self.consecutive_failures = 0
        self.next_retry = 0.0

    def get_snapshot(self):
        return dict(device_id=self.device_id, device=self.device,
                    driver_id=self.driver['driver_id'], status=self.status,
                    read_time_ms=self.read_time_ms, last_success=self.last_success,
                    last_attempt=self.last_attempt, last_error=self.last_error,
                    successful_reads=self.successful_reads, failed_reads=self.failed_reads,
                    consecutive_failures=self.consecutive_failures, readings=self.latest_readings)


class ConnectionManager:
    def __init__(self, max_concurrent=20, max_retry_delay=30):
        self.devices = {}
        self.semaphore = asyncio.Semaphore(max_concurrent)
        self.max_retry_delay = max_retry_delay

    def register_device(self, device, driver):
        key = f"{device['ip_address']}:{device.get('port', 502)}:{device.get('unit_id', 1)}"
        if key not in self.devices:
            self.devices[key] = ManagedDevice(device, driver)
            print(f"Device registered: {key} | {device.get('model_name')}")
        return key

    @staticmethod
    def utc_now():
        return datetime.now(timezone.utc).isoformat()

    @staticmethod
    def mark_stale(readings):
        if readings is None:
            return None
        return {name: {**p, 'quality': 'invalid' if p.get('quality') == 'invalid' else 'stale'} for name, p in readings.items()}

    async def read_device(self, device_id):
        m = self.devices[device_id]
        async with m.lock:
            if time.monotonic() < m.next_retry:
                return m.get_snapshot()
            async with self.semaphore:
                m.last_attempt = self.utc_now()
                start = time.perf_counter()
                try:
                    m.latest_readings = await m.reader.read_all()
                    m.status = 'online'
                    m.last_success = self.utc_now()
                    m.last_error = None
                    m.successful_reads += 1
                    m.consecutive_failures = 0
                    m.next_retry = 0.0
                except asyncio.CancelledError:
                    m.reader.disconnect()
                    m.status = 'disconnected'
                    m.latest_readings = self.mark_stale(m.latest_readings)
                    raise
                except Exception as error:
                    m.reader.disconnect()
                    m.status = 'offline'
                    m.failed_reads += 1
                    m.consecutive_failures += 1
                    m.last_error = str(error)
                    m.latest_readings = self.mark_stale(m.latest_readings)
                    delay = min(2 ** min(m.consecutive_failures - 1, 10), self.max_retry_delay)
                    m.next_retry = time.monotonic() + delay
                    print(f'Communication failed: {device_id} | {error} | Retry in {delay}s')
                finally:
                    m.read_time_ms = round((time.perf_counter() - start) * 1000, 2)
                return m.get_snapshot()

    async def read_all(self):
        return await asyncio.gather(*(self.read_device(k) for k in list(self.devices)))

    def get_latest_data(self):
        return [m.get_snapshot() for m in self.devices.values()]

    async def remove_device(self, device_id):
        m = self.devices.get(device_id)
        if m is None:
            return False
        async with m.lock:
            m.reader.disconnect()
            self.devices.pop(device_id, None)
        return True

    async def disconnect_all(self):
        for m in list(self.devices.values()):
            async with m.lock:
                m.reader.disconnect()
                m.status = 'disconnected'
                m.latest_readings = self.mark_stale(m.latest_readings)
        print('All meter connections closed.')
