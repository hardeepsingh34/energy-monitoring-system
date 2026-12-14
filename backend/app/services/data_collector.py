import asyncio
import time
from datetime import datetime, timezone


class DataCollector:
    def __init__(self, connection_manager, polling_interval=1.0):
        if polling_interval <= 0:
            raise ValueError('Polling interval must be positive')
        self.connection_manager = connection_manager
        self.polling_interval = polling_interval
        self.running = False
        self.task = None
        self.cycle_count = 0
        self.cycle_time_ms = 0.0
        self.latest_snapshot = None

    async def collect_once(self):
        start = time.perf_counter()
        devices = await self.connection_manager.read_all()
        self.cycle_count += 1
        self.cycle_time_ms = round((time.perf_counter() - start) * 1000, 2)
        online = sum(d['status'] == 'online' for d in devices)
        self.latest_snapshot = dict(timestamp=datetime.now(timezone.utc).isoformat(),
                                    cycle_count=self.cycle_count, cycle_time_ms=self.cycle_time_ms,
                                    total_devices=len(devices), online_devices=online,
                                    offline_devices=len(devices)-online, devices=devices)
        return self.latest_snapshot

    async def collection_loop(self):
        try:
            while self.running:
                start = time.perf_counter()
                self.print_summary(await self.collect_once())
                await asyncio.sleep(max(0, self.polling_interval - (time.perf_counter()-start)))
        finally:
            self.running = False

    def print_summary(self, snapshot):
        print(f"\nCycle: {snapshot['cycle_count']} | Time: {snapshot['cycle_time_ms']} ms | Online: {snapshot['online_devices']}/{snapshot['total_devices']}")
        for d in snapshot['devices']:
            model = d['device'].get('model_name', 'Unknown')
            readings = d['readings']
            if d['status'] != 'online' or readings is None:
                print(f"{model} | Status: {d['status'].upper()} | Last success: {d['last_success']}")
                continue
            v, a, p, e = (readings.get(k, {}).get('value') for k in ('voltage_l1', 'current_l1', 'active_power', 'total_energy'))
            print(f"{model} | Voltage: {v} V | Current: {a} A | Power: {p} kW | Energy: {e} kWh | Read: {d['read_time_ms']} ms")

    async def start(self):
        if self.task and not self.task.done():
            return
        self.running = True
        self.task = asyncio.create_task(self.collection_loop())
        print('Continuous data collector started.')

    async def stop(self):
        self.running = False
        if self.task:
            self.task.cancel()
            await asyncio.gather(self.task, return_exceptions=True)
            self.task = None
        await self.connection_manager.disconnect_all()
        print('Continuous data collector stopped.')

    def get_latest_snapshot(self):
        return self.latest_snapshot
