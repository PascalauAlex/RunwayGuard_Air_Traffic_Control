import threading
from datetime import datetime, UTC
from proto.registry_service_proto import registry_service_pb2, registry_service_pb2_grpc
from models.tower import Tower
import grpc
import time

def hearth_beat_generator(tower : Tower, stop_event : threading.Event):

    while not stop_event.is_set():
        hb = registry_service_pb2.HearthBeatRequest(node_id=tower.node_id,
                                                    address=tower.address,
                                                    status=registry_service_pb2.Status.ALIVE)
        print(f"[HearthBeat]:[{datetime.now(tz=UTC)}][{tower.node_id}][{tower.address}]")
        yield hb
        stop_event.wait(0.5)


def send_heartbeat(tower : Tower, target : str, stop_event : threading.Event):
    print("[SEND HEARTHBEAT] started...")
    with grpc.insecure_channel(target = target) as channel:
        try:
            stub = registry_service_pb2_grpc.RegistryServiceStub(channel=channel)
            response, call = stub.HearthBeat.with_call(
                hearth_beat_generator(tower=tower,stop_event=stop_event)
            )
            print(f"Akn:{response.akn}\nCall: {call.code()}")
            time.sleep(0.5)
        except grpc.RpcError as e:
            print(e)
        finally:
            print("[HearthBeat service] is closing...")
            channel.close()














