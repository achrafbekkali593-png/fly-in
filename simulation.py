from typing import List, Tuple
from graph import Graph, Zone, Drone
from metadata import Color


class Simulation:
    def __init__(self, graph: Graph) -> None:
        self.graph: Graph = graph
        assert graph.end is not None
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
        for number in range(1, self.graph.nb_drones + 1):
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
            moves: List[str] = self.play_turn()
            if not moves:
                raise ValueError(
                    f"the simulation is stuck at turn {self.turn}\n"
                )
            print(" ".join(self.paint(move) for move in moves))
            self.turn += 1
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
        # Sorting on -step puts the drones that runs to much first, and the
        # id only keeps the order steady between two drones on the same
        # step: the ordering only for drones queued behind each other on
        # the same path
        order: List[Tuple[int, int]] = []
        for drone in self.drones:
            if not drone.delivered:
                order.append((-drone.step, drone.id))
        order.sort()
        done_moves: List[Tuple[int, str]] = []
        for _, drone_id in order:
            drone = self.drones[drone_id - 1]
            if drone.transit is not None:
                move = self.keep_flying(drone)
            else:
                move = self.try_move(drone)
            if move:
                done_moves.append((drone.id, move))
        # The moves are printed in the order of the drones, not in the
        # order they were played.
        done_moves.sort()
        moves: List[str] = []
        for _, move in done_moves:
            moves.append(move)
        return moves

    def paint(self, move: str) -> str:
        """Color the destination zone of a move, for the terminal."""
        drone, _, target = move.partition("-")
        zone = self.graph.zones.get(target)
        if zone is None:  # a connection name, no color for connections
            return move
        return f"{drone}-{Color.paint(zone.name, zone.color)}"

    def keep_flying(self, drone: Drone) -> str:
        """Advance a drone already flying towards a restricted zone."""
        drone.transit = None
        # drone finally drop in the zone (step++)
        drone.step += 1
        # drone just land after 2 turns
        drone.position = drone.path[drone.step]
        if drone.position is self.end:
            drone.delivered = True
        return f"D{drone.id}-{drone.position.name}"

    def try_move(self, drone: Drone) -> str:
        """Try to move a drone one zone forward, return the move done."""
        here = drone.position
        target = drone.next_zone()
        # here is None for mypy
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
        drone.position = None
        return f"D{drone.id}-{link.name}"
