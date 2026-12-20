import threading
import time

from models.tower import Tower
from services.register_service import register_tower
from services.hearthbeat_service import send_heartbeat

if __name__ == "__main__":
    tower = Tower(node_id="node_3",address="localhost:5000")
    register_tower(tower=tower,target="[::]:50051")
    print("Hearth beat service...")
    stop_event = threading.Event()
    worker = threading.Thread(
        target=send_heartbeat,
        args=(tower,"[::]:50051",stop_event)
    )
    worker.start()

    try:
        while worker.is_alive():
            worker.join(timeout=0.5)
    except KeyboardInterrupt:
        print(f"Stopping tower: {tower.node_id}")
        stop_event.set()
        worker.join()




