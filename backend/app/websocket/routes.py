import asyncio

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

router = APIRouter()


@router.websocket('/ws/live')
async def live_readings(websocket: WebSocket):
    await websocket.accept()
    collector = websocket.app.state.data_collector
    last_cycle = None

    async def send_updates():
        nonlocal last_cycle
        while True:
            snapshot = collector.get_latest_snapshot()
            if snapshot is not None:
                cycle = snapshot['cycle_count']
                if cycle != last_cycle:
                    await asyncio.wait_for(
                        websocket.send_json({
                            'type': 'meter_update',
                            'data': snapshot,
                        }), timeout=5
                    )
                    last_cycle = cycle
            await asyncio.sleep(0.1)

    async def watch_disconnect():
        while True:
            message = await websocket.receive()
            if message['type'] == 'websocket.disconnect':
                return

    tasks = [asyncio.create_task(send_updates()),
             asyncio.create_task(watch_disconnect())]
    try:
        done, _ = await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
        for task in done:
            task.result()
    except (WebSocketDisconnect, OSError, asyncio.TimeoutError):
        pass
    finally:
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        try:
            await websocket.close()
        except (RuntimeError, OSError, WebSocketDisconnect):
            pass
