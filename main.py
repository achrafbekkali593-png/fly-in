from simulation import Simulation
from parser import Parser
from graph import Graph
import sys


    




def main()-> None:
    try:
        if len(sys.argv) != 2:
            print(f"Usage: python3 {sys.argv[0]} config_file.txt")
            sys.exit(1)
        if not sys.argv[1].endswith(".txt"):
            raise ValueError(
                f" configfile's name should ends with .txt\n"
            )
        # TODO: interupt key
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