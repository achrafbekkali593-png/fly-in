from parser import Parser
from typing import List, Dict, Tuple, Optional, Set
from metadata import ZoneType, Color
import sys

class Zone:
    def __init__(
        self,
        name: str,
        coordinates: Tuple[int, int],
        zone_type: ZoneType = ZoneType.NORMAL,
        color: Optional[str] = None,
        zone_capacity: Optional[int] = 1
    ) -> None:
        self.name : str = name
        self.coordinates :Tuple[int, int] = coordinates
        self.zone_type : ZoneType = zone_type
        self.color : Optional[str] = color
        self.zone_capacity : int = zone_capacity
        self.drones: list[int] = []  # IDs currently in this zone. ints
        self.neighbors: list[Connection] = []
        self.is_start: bool = False
        self.is_end: bool = False
    def move_cost(self)-> int:
        """Return turn cost to ENTER this zone (1, 2 restricted)."""
        return 2 if self.zone_type is ZoneType.RESTRICTED else 1

    def is_blocked(self)-> bool:
        """Return True when drones may never enter this zone."""
        return self.zone_type is ZoneType.BLOCKED

    def is_priority(self)-> bool:
         """Return True when pathfinding should favour this zone."""
         return self.zone_type is ZoneType.PRIORITY

    def has_capacity(self)-> bool:
        """True if another drone can fit (respecting max_drones)."""
        if self.is_start or self.is_end:
            return True
        return len(self.drones) < self.zone_capacity

    def add_drone(self, drone_id: int) -> None:
        """Put a drone in this zone (or book its seat while it flies)."""
        self.drones.append(drone_id)
    
    # here
    def remove_drone(self, drone_id: int)-> None:
        """Take a drone out of this zone."""
        if drone_id in self.drones:
            self.drones.remove(drone_id)

class Drone:
    def __init__(self, drone_id: int, path: List[Zone]) -> None:
        self.id : int = drone_id
        self.path : list[Zone] = path        # ordered Zones to follow
        self.step : int = 0
        self.position: Optional[Zone] = path[0]   # None while flying
        self.transit: Optional[Connection] = None
        self.transit_left: int = 0     # turns remaining on that connection
        self.delivered: bool = False
        path[0].add_drone(drone_id)


    def next_zone(self) -> Optional[Zone]:
        """The zone this drone wants to enter next, or None."""
        if self.delivered or self.step + 1 >= len(self.path): # check if you can change this
            return None
        return self.path[self.step + 1]




class Connection:
    def __init__(
        self,
        zone_a : Zone,
        zone_b : Zone,
        max_link_capacity : int = 1
    )-> None:
        self.a : Zone = zone_a
        self.b : Zone = zone_b
        #   TODO:     self.name: str = f"{zone_a.name}-{zone_b.name}"
        self.max_link_capacity : int = max_link_capacity
        self.in_transit: list[int] = []      # list drones ID  sitting on the connection across turns




    def other(self, zone: Zone) -> Zone:
        """Given one endpoint, return the other."""
        if zone == self.a:
            return self.b
        elif zone == self.b:
            return self.a

    def has_capacity(self)-> bool:
        return len(self.in_transit) < self.max_link_capacity 

class Graph:
    def __init__(self) -> None:
        self.zones : Dict[str, Zone] = {}           # name -> Zone.obj
        self.connections : list[Connection] = []     # list of Connection.obj
        self.start : Optional[Zone] = None         # Zone
        self.end : Optional[Zone] = None           # Zone
        self.nb_drones: int = 0
    
    
    def add_zone(
        self,
        zone : Zone,
        is_start :bool = False,
        is_end :bool = False
    )-> None:
        self.zones[zone.name] =  zone
        zone.is_start = is_start
        zone.is_end = is_end
        if is_start:
            self.start = zone
        if is_end:
            self.end = zone

    def add_connection(
        self,
        name_a: str, # TODO: str?
        name_b: str, # TODO: str?
        max_link_capacity: int = 1
    )-> None:
        zone_a = self.zones[name_a]
        zone_b = self.zones[name_b]
        link = Connection(zone_a, zone_b, max_link_capacity)
        self.connections.append(link)
        zone_a.neighbors.append(link)
        zone_b.neighbors.append(link)
        """Link two existing zones"""



    def make_graph(
            self,
            parser_info : Parser,
    )-> None:
        for config in parser_info.configs:
            match config.type_:
                case "nb_drones":
                    self.nb_drones = config.value
                case "hub" | "start_hub" | "end_hub":
                    zone_ = Zone(
                        config.value,
                        (config.x, config.y),
                        config.metadata["zone"],
                        config.metadata["color"],
                        config.metadata["max_drones"]
                    )
                    if config.type_ == "end_hub":
                         self.add_zone(zone_,is_end=True)
                    elif config.type_ == "start_hub":
                        self.add_zone(zone_,is_start=True)
                    elif config.type_ == "hub":
                        self.add_zone(zone_)
                
        for config in parser_info.configs:
            if config.type_ == "connection":
                n_zones = config.value.split("-") 
                self.add_connection(
                    n_zones[0],
                    n_zones[1],
                    config.metadata["max_link_capacity"]
                )
    def link_between(self, zone_a: Zone, zone_b: Zone) -> Connection:
        """Return the connection linking the two given zones."""
        for link in zone_a.neighbors:
            if link.other(zone_a) is zone_b:
                return link
        raise ValueError(f"no connection between {zone_a.name} "
                         f"and {zone_b.name}\n")

    def cheap_unvisited_zone(
        self,
        best_cost: Dict[str, Tuple[int, int]],
        visited: Set[str]
    ) -> str:
        """Return the unvisited reached zone with the smallest distance."""
        chosen = ""
        for name in best_cost:
            if name in visited:
                continue
            if not chosen or best_cost[name] < best_cost[chosen]:
                chosen = name
        return chosen
    

    def ft_shortest_path(
        self,
        banned_zones: Optional[Set[str]] = None,
        banned_links: Optional[Set[str]] = None
    )-> list[Zone]:
        # TODO: do we need closed_zones
        closed_zones = banned_zones if banned_zones is not None else set()
        closed_links = banned_links if banned_links is not None else set()
        best_cost: Dict[str, Tuple[int, int]] = {self.start.name: (0, 0)}
        parent: Dict[str, Zone] = {}
        visited: Set[str] = set()
        while True:
            name = self.cheap_unvisited_zone(best_cost, visited)
            if not name:
                return []
            visited.add(name)
            current = self.zones[name]
            if current is self.end:
                path = [current]
                while path[-1].name in parent:
                    path.append(parent[path[-1].name])
                path.reverse()
                return path
            for link in current.neighbors:
                target = link.other(current)
                if link.name in closed_links or target.is_blocked():
                    continue
                if target.name in visited or target.name in closed_zones :
                    continue
                turns, ordinary = best_cost[name]
                extra = 0 if target.is_priority() else 1
                cost = (turns + target.move_cost(), ordinary + extra)
                # TODO: why we need to check in best_cost? is it that we Already did best_cost[name ] before?
                if target.name not in best_cost or cost < best_cost[target.name]:
                    best_cost[target.name] = cost
                    parent[target.name] = current



    def find_paths(self) -> list[list[Zone]]:
        """Return candidate paths start->end, weighted by move_cost,
        preferring priority zones. Disjoint or overlapping as needed."""
        paths: List[List[Zone]] = []
        banned_zones: Set[str] = set()
        banned_links: Set[str] = set()
        while True:
            path = self.ft_shortest_path(banned_zones, banned_links)
            if not path:
                return paths
    def path_cost(self, path: List[Zone]) -> int:
        """Turns one lonely drone needs to fly the whole path."""
        return sum(zone.move_cost() for zone in path[1:])
                

class Simulation:
    def __init__(self, graph: Graph) -> None:
        self.graph: Graph = graph
        self.end: Zone = graph.end
        self.paths: List[List[Zone]] = graph.find_paths()
        if not self.paths:
            raise ValueError("no valid path between the start and the end\n")
        self.drones: List[Drone] = self.share_drones()
        self.turn: int = 0

    def share_drones(self) -> List[Drone]:
        """Give the best path to each drone.
 
        A drone joins the path with the smallest cost + queue, so a
        longer road is used only when it really delivers a drone sooner
        than waiting behind the others on the short one.
        """

        costs = [self.graph.path_cost(path) for path in self.paths]
        load = [0] * len(self.paths)
        drones: List[Drone] = []
        for number in range(1,self.graph.nb_drones + 1):
            best = 0
            for index in range(len(self.paths)):
                if costs[index] + load[index] < costs[best] + load[best]:
                    best = index
            load[best] += 1
            drones.append(Drone(number, self.paths[best]))
        return drones
    

    def run(self) -> int:
        """Play the whole simulation and return the number of turns."""
        while not all(drone.delivered for drone in self.drones):
            self.turn += 1
            moves: List[str] = self.play_turn()
            if not moves:
                raise ValueError(f"the simulation is stuck at turn "
                                 f"{self.turn}\n")
            print(" ".join(self.paint(move) for move in moves))
        return self.turn

    def play_turn(self) -> List[str]:
        """Move every drone that can move, return the moves of the turn."""
        for link in self.graph.connections:
            # A one turn crossing is over, so the link is free again. A
            # drone flying to a restricted zone stays on it until it
            # lands: its transit still points to this link.
            staying: List[int] = []
            for drone_id in link.in_transit:
                if self.drones[drone_id - 1].transit is link:
                    staying.append(drone_id)
            link.in_transit = staying
        # The drone closest to the end moves first, so the zone it
        # leaves is free again for the drone right behind it. Sorting
        # on -step puts the biggest step first, and the id only keeps
        # the order steady between two drones on the same step.
        order: List[Tuple[int, int]] = []
        for drone in self.drones:
            if not drone.delivered:
                order.append((-drone.step, drone.id))
        order.sort()
        done: List[Tuple[int, str]] = []
        for _, drone_id in order:
            drone = self.drones[drone_id - 1]
            if drone.transit is not None:
                move = self.keep_flying(drone)
            else:
                move = self.try_move(drone)
            if move:
                done.append((drone.id, move))
        # The moves are printed in the order of the drones, not in the
        # order they were played.
        done.sort()
        moves: List[str] = []
        for _, move in done:
            moves.append(move)
        return moves
 
    def paint(self, move: str) -> str:
        """Color the destination zone of a move, for the terminal."""
        drone, _, target = move.partition("-")
        zone = self.graph.zones.get(target)
        if zone is None:      # a connection name, left as it is
            return move
        return f"{drone}-{Color.paint(zone.name, zone.color)}"
 
    def keep_flying(self, drone: Drone) -> str:
        """Advance a drone already flying towards a restricted zone."""
        link = drone.transit
        if link is None:
            return ""
        drone.transit_left -= 1
        if drone.transit_left > 0:
            return f"D{drone.id}-{link.name}"
        drone.transit = None
        drone.step += 1
        drone.position = drone.path[drone.step]
        if drone.position is self.end:
            drone.delivered = True
        return f"D{drone.id}-{drone.position.name}"
 
    def try_move(self, drone: Drone) -> str:
        """Try to move a drone one zone forward, return the move done."""
        here = drone.position
        target = drone.next_zone()
        if here is None or target is None:
            return ""
        link = self.graph.link_between(here, target)
        if not link.has_capacity() or not target.has_capacity():
            return ""
        here.remove_drone(drone.id)
        # The seat is booked right now, even for a two turn flight: a
        # drone is not allowed to wait on a connection.
        target.add_drone(drone.id)
        link.in_transit.append(drone.id)
        if target.move_cost() == 1:
            drone.step += 1
            drone.position = target
            if target is self.end:
                drone.delivered = True
            return f"D{drone.id}-{target.name}"
        drone.transit = link
        drone.transit_left = target.move_cost() - 1
        drone.position = None
        return f"D{drone.id}-{link.name}"
    




def main()-> None:
    try:
        if len(sys.argv) != 2:
            print(f"Usage: python3 {sys.argv[0]} config_file.txt")
            sys.exit(1)
        if not sys.argv[1].endswith(".txt"):
            raise ValueError(
                f" configfile's name should ends with .txt\n"
            )
        parser_info = Parser(sys.argv[1])
        parser_info.parse()
        drones_field = Graph()
        drones_field.make_graph(parser_info)
        Simulation(drones_field).run()
    except FileNotFoundError:
        print(f"Error The file {parser_info.file_name} not found")
        sys.exit(1)
    except PermissionError:
        print(
            f"no permission to read {parser_info.file_name}, "
            f"use the command: chmod +r map.txt"
        )
        sys.exit(1)
    except ValueError as e:
        print(f"Error: {e}", end="")
        sys.exit(1)

if __name__ == "__main__":
    main()