"""100 local Modbus TCP meters; requires pymodbus==3.8.6."""
import asyncio
import math
import multiprocessing as mp
import random
import struct
import time
from pymodbus.datastore import ModbusSequentialDataBlock, ModbusSlaveContext, ModbusServerContext
from pymodbus.device import ModbusDeviceIdentification
from pymodbus.server import ModbusTcpServer

KEYS = [
    "voltage_l1",
    "voltage_l2",
    "voltage_l3",
    "current_l1",
    "current_l2",
    "current_l3",
    "frequency",
    "power_factor",
    "active_power",
    "reactive_power",
    "apparent_power",
    "total_energy",
    "voltage_l12",
    "voltage_l23",
    "voltage_l31",
    "voltage_avg",
    "voltage_ll_avg",
    "current_neutral",
    "current_avg",
    "voltage_thd_l1",
    "voltage_thd_l2",
    "voltage_thd_l3",
    "voltage_thd_avg",
    "current_thd_l1",
    "current_thd_l2",
    "current_thd_l3",
    "current_thd_avg",
    "apparent_energy",
]
CONFIGS = [("Virtual Schneider", "SIM-PM5560", 0, "big"),
           ("Virtual Siemens", "SIM-PAC3200", 100, "little"),
           ("Virtual ABB", "SIM-M4M20", 200, "big")]

class Meter:
    def __init__(self, index, config):
        self.port = 1502 + index
        self.vendor, self.model, self.offset, self.word = config
        self.rng = random.Random(1000 + index)
        self.base = self.rng.uniform(10, 80)
        self.energy = self.rng.uniform(100, 1000)
        self.apparent = self.energy / 0.92
        self.last = time.monotonic()
        self.store = ModbusSlaveContext(hr=ModbusSequentialDataBlock(0, [0]*500))
        self.context = ModbusServerContext(slaves=self.store, single=True)

    def update(self):
        r = self.rng
        v = [r.uniform(228, 242) for _ in range(3)]
        i = [self.base*r.uniform(.85,1.15) for _ in range(3)]
        pf = r.uniform(.85,.99)
        ll = [math.sqrt(v[a]**2+v[b]**2+v[a]*v[b]) for a,b in [(0,1),(1,2),(2,0)]]
        neutral = math.sqrt(max(0, sum(x*x for x in i)-i[0]*i[1]-i[1]*i[2]-i[2]*i[0]))
        vt = [r.uniform(1,4) for _ in range(3)]
        it = [r.uniform(3,12) for _ in range(3)]
        s = sum(a * b for a, b in zip(v, i)) / 1000
        p = s * pf
        q = math.sqrt(max(s**2 - p**2, 0))
        now = time.monotonic()
        dt = (now-self.last)/3600
        self.last = now
        self.energy += p*dt
        self.apparent += s*dt
        values = dict(zip(['voltage_l1','voltage_l2','voltage_l3'],v))
        values.update(zip(['current_l1','current_l2','current_l3'],i))
        values.update(zip(['voltage_l12','voltage_l23','voltage_l31'],ll))
        values.update(zip(['voltage_thd_l1','voltage_thd_l2','voltage_thd_l3'],vt))
        values.update(zip(['current_thd_l1','current_thd_l2','current_thd_l3'],it))
        values.update(frequency=r.uniform(49.8,50.2),power_factor=pf,active_power=p,total_energy=self.energy,apparent_energy=self.apparent,voltage_avg=sum(v)/3,voltage_ll_avg=sum(ll)/3,current_neutral=neutral,current_avg=sum(i)/3,voltage_thd_avg=sum(vt)/3,current_thd_avg=sum(it)/3)
        values.update(
            reactive_power=q,
            apparent_power=s,
        )
        regs=[]
        for key in KEYS:
            words=list(struct.unpack('>HH',struct.pack('>f',values[key] if key else 0)))
            regs.extend(words if self.word=='big' else words[::-1])
        self.store.setValues(3,self.offset,regs)

async def run_group(group):
    config=CONFIGS[group]
    meters=[Meter(n,config) for n in range(group,100,3)]
    identity=ModbusDeviceIdentification()
    identity.VendorName=config[0]
    identity.ProductCode=config[1]
    identity.ProductName=config[1]
    identity.ModelName=config[1]
    identity.MajorMinorRevision='1.0'
    servers=[]
    try:
        for meter in meters:
            meter.update()
            server=ModbusTcpServer(meter.context,identity=identity,address=('127.0.0.1',meter.port))
            servers.append(server)
            asyncio.create_task(server.serve_forever())
            print(f'{meter.model} listening on {meter.port}',flush=True)
        while True:
            await asyncio.sleep(1)
            for meter in meters: meter.update()
    finally:
        for server in servers: await server.shutdown()

def worker(group):
    asyncio.run(run_group(group))

if __name__=='__main__':
    mp.freeze_support()
    processes=[mp.Process(target=worker,args=(g,)) for g in range(3)]
    try:
        for p in processes: p.start()
        while all(p.is_alive() for p in processes): time.sleep(1)
    except KeyboardInterrupt:
        pass
    finally:
        for p in processes:
            if p.is_alive(): p.terminate()
        for p in processes:
            if p.pid is not None: p.join()
