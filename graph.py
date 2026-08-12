from typing import List, Dict, Tuple, Optional, Set
from metadata import ZoneType
from parser import Parser


class Zone:
    def __init__(
        self,
        name: str,
        coordinates: Tuple[int, int],
        zone_type: ZoneType = ZoneType.NORMAL,
        color: Optional[str] = None,
        zone_capacity: int = 1,
    ) -> None:
        self.name: str = name
        self.coordinates: Tuple[int, int] = coordinates
        self.zone_type: ZoneType = zone_type
        self.color: Optional[str] = color
        self.zone_capacity: int = zone_capacity
        self.drones: list[int] = []  # IDs currently in this zone. ints
        self.neighbors: list[Connection] = []
        self.is_start: bool = False
        self.is_end: bool = False

    def move_cost(self) -> int:
        """Return turn cost to ENTER this zone (1, 2 restricted)."""
        return 2 if self.zone_type is ZoneType.RESTRICTED else 1

    def is_blocked(self) -> bool:
        """Return True when drones may never enter this zone."""
        return self.zone_type is ZoneType.BLOCKED

    def is_priority(self) -> bool:
        """Return True when pathfinding should favour this zone."""
        return self.zone_type is ZoneType.PRIORITY

    def has_capacity(self) -> bool:
        """True if another drone can fit (respecting max_drones)."""
        if self.is_start or self.is_end:
            return True
        return len(self.drones) < self.zone_capacity

    def add_drone(self, drone_id: int) -> None:
        """Put a drone in this zone (or book its seat while it flies)."""
        self.drones.append(drone_id)

    def remove_drone(self, drone_id: int) -> None:
        """Take a drone out of this zone."""
        if drone_id in self.drones:
            self.drones.remove(drone_id)


class Drone:
    def __init__(self, drone_id: int, path: List[Zone]) -> None:
        self.id: int = drone_id
        self.path: list[Zone] = path  # ordered Zones to follow
        self.step: int = 0
        self.position: Optional[Zone] = path[0]  # None while flying
        self.transit: Optional[Connection] = None
        self.delivered: bool = False
        path[0].add_drone(drone_id)

    def next_zone(self) -> Optional[Zone]:
        """The zone this drone wants to enter next, or None."""
        if self.delivered or self.step + 1 >= len(self.path):
            return None
        return self.path[self.step + 1]


class Connection:
    def __init__(
        self, zone_a: Zone, zone_b: Zone, max_link_capacity: int = 1
    ) -> None:
        self.a: Zone = zone_a
        self.b: Zone = zone_b
        self.name: str = f"{zone_a.name}-{zone_b.name}"
        #   TODO:     self.name: str = f"{zone_a.name}-{zone_b.name}"
        self.max_link_capacity: int = max_link_capacity
        self.in_transit: list[int] = (
            []
        )  # list drones ID  sitting on the connection across turns

    def other(self, zone: Zone) -> Zone:
        """Given one endpoint, return the other."""
        if zone == self.a:
            return self.b
        elif zone == self.b:
            return self.a
        raise ValueError(f"{zone.name} is not part of connection {self.name}")

    def has_capacity(self) -> bool:
        return len(self.in_transit) < self.max_link_capacity


class Graph:
    def __init__(self) -> None:
        self.zones: Dict[str, Zone] = {}  # name -> Zone.obj
        self.connections: list[Connection] = []  # list of Connection.obj
        self.start: Optional[Zone] = None  # Zone
        self.end: Optional[Zone] = None  # Zone
        self.nb_drones: int = 0

    def add_zone(
        self, zone: Zone, is_start: bool = False, is_end: bool = False
    ) -> None:
        self.zones[zone.name] = zone
        zone.is_start = is_start
        zone.is_end = is_end
        if is_start:
            self.start = zone
        if is_end:
            self.end = zone

    def add_connection(
        self,
        name_a: str,  # TODO: str?
        name_b: str,  # TODO: str?
        max_link_capacity: int = 1,
    ) -> None:
        zone_a = self.zones[name_a]
        zone_b = self.zones[name_b]
        link = Connection(zone_a, zone_b, max_link_capacity)
        self.connections.append(link)
        zone_a.neighbors.append(link)
        zone_b.neighbors.append(link)
        """Link two existing zones"""

    def make_graph(
        self,
        parser_info: Parser,
    ) -> None:
        for config in parser_info.configs:
            match config.type_:
                case "nb_drones":
                    assert isinstance(config.value, int)
                    self.nb_drones = config.value
                case "hub" | "start_hub" | "end_hub":
                    assert isinstance(config.value, str)
                    assert config.x is not None and config.y is not None
                    assert config.metadata is not None
                    zone_name = config.metadata["zone"]
                    zone_color = config.metadata["color"]
                    zone_max_drones = config.metadata["max_drones"]
                    assert isinstance(zone_name, str)
                    assert zone_color is None or isinstance(zone_color, str)
                    assert isinstance(zone_max_drones, int)
                    zone_ = Zone(
                        config.value,
                        (config.x, config.y),
                        ZoneType(zone_name),
                        zone_color,
                        zone_max_drones,
                    )
                    if config.type_ == "end_hub":
                        self.add_zone(zone_, is_end=True)
                    elif config.type_ == "start_hub":
                        self.add_zone(zone_, is_start=True)
                    elif config.type_ == "hub":
                        self.add_zone(zone_)

        for config in parser_info.configs:
            if config.type_ == "connection":
                assert isinstance(config.value, str)
                assert config.metadata is not None
                n_zones = config.value.split("-")
                max_link_capacity = config.metadata["max_link_capacity"]
                assert isinstance(max_link_capacity, int)
                self.add_connection(
                    n_zones[0],
                    n_zones[1],
                    max_link_capacity,
                )

    def link_between(self, zone_a: Zone, zone_b: Zone) -> Connection:
        """Return the connection linking the two given zones."""
        for link in zone_a.neighbors:
            if link.other(zone_a) is zone_b:
                return link
        raise ValueError(
            f"no connection between {zone_a.name} and {zone_b.name}\n"
        )

    def cheap_unvisited_zone(
        self, best_cost: Dict[str, Tuple[int, int]], visited: Set[str]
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
        banned_links: Optional[Set[str]] = None,
    ) -> list[Zone]:
        # TODO: do we need closed_zones
        assert self.start is not None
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
                if target.name in visited or target.name in closed_zones:
                    continue
                turns, ordinary = best_cost[name]
                extra = 0 if target.is_priority() else 1
                cost = (turns + target.move_cost(), ordinary + extra)
                # TODO: why we need to check in best_cost? is it that we
                # Already did best_cost[name] before?
                if (
                    target.name not in best_cost
                    or cost < best_cost[target.name]
                ):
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
            # case where we have a path that have all zone+links , capacity = 2
            if paths and path == paths[-1]:
                return paths
            paths.append(path)
            for index in range(len(path) - 1):
                link = self.link_between(path[index], path[index + 1])
                if link.max_link_capacity == 1:
                    banned_links.add(link.name)
            for zone in path[1:-1]:
                if zone.zone_capacity == 1:
                    banned_zones.add(zone.name)

    def path_cost(self, path: List[Zone]) -> int:
        """Turns one lonely drone needs to fly the whole path."""
        return sum(zone.move_cost() for zone in path[1:])
