import json
import os

from ryu.base.app_manager import RyuApp, lookup_service_brick
from ryu.lib.hub import spawn, sleep

from logger import console
from ryu_apps.common import TOPOLOGY

DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data')
OUT = os.path.join(DATA_DIR, 'topology.json')
PERIOD = 5


class TopologyDump(RyuApp):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        console.warning("TopologyDump démarré ; fichier prévu : %s", OUT)
        spawn(self._loop)

    def _loop(self):
        saved = False
        warned_empty = False

        while True:
            try:
                topo = lookup_service_brick(TOPOLOGY)
                if topo is None:
                    console.warning(
                        "Application topology indisponible ; nouvel essai dans %s s",
                        PERIOD,
                    )
                else:
                    nodes = topo.get_nodes()
                    if not nodes and not warned_empty:
                        console.warning("Topologie vide : découverte en attente")
                        warned_empty = True
                    elif nodes:
                        warned_empty = False

                    self._dump(topo, nodes)
                    if not saved:
                        console.warning("Topologie enregistrée dans %s", OUT)
                        saved = True
            except Exception:
                # Affiche aussi la trace complète, puis réessaie.
                console.exception("Échec de l'export vers %s", OUT)
                saved = False

            sleep(PERIOD)

    def _dump(self, topo, nodes):
        data = {
            'nodes': [
                {
                    'id': str(node.id),
                    'type': node.type.value,
                    'ip': node.main_interface.ipv4 if node.main_interface else None,
                    'mac': node.main_interface.mac if node.main_interface else None,
                    'label': node.label,
                    'state': node.state,
                }
                for node in nodes.values()
            ],
            'links': [],
        }

        for src, destinations in topo.get_links().items():
            for dst, link in destinations.items():
                data['links'].append({
                    'src': str(src),
                    'dst': str(dst),
                    'src_port': link.src_port.name,
                    'dst_port': link.dst_port.name,
                    'stp_active': link.state,
                    'capacity': link.get_capacity(),
                    'bandwidth': link.get_bandwidth(),
                    'delay': link.specs.delay,
                })

        os.makedirs(DATA_DIR, exist_ok=True)
        temporary = OUT + '.tmp'
        with open(temporary, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        os.replace(temporary, OUT)







