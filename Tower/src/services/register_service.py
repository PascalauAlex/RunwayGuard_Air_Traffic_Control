import time

import grpc
from grpc import RpcError

from models.tower import Tower
from proto.registry_service_proto import registry_service_pb2, registry_service_pb2_grpc

def register_tower(tower: Tower, target : str):
    with grpc.insecure_channel(target=target) as channel:
        try:
            stub = registry_service_pb2_grpc.RegistryServiceStub(channel=channel)
            request = registry_service_pb2.TowerInfo(node_id=tower.node_id,address=tower.address)
            response , call = stub.Register.with_call(
                request=request
            )
            print(f"Epoch number: {response.epoch_number}")
        except RpcError as e:
            print(e)
        finally:
            # Channel will close after sending tower info
            print(f"Channel channel on connexion : {target} is closing...")
            time.sleep(1)
            channel.close()

