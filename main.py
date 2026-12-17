"""main.py - Command-line menu for the movie knowledge graph.

Usage:  python main.py [path/to/credits.csv]
"""

import os
import sys

from graph import AmbiguousNode, NodeNotFound
from loader import load_graph

DEFAULT_CSV = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "credits.csv")

MENU = """
Movie Knowledge Graph
 1. Movies a person worked on
 2. Cast and director of a movie
 3. How are two people connected?
 4. Explore a network around a node
 5. Movies two people share
 6. Everyone a person has worked with
 7. List all names
 8. Seperate clusters in the data
 0. Quit
"""


def ask_node(g, prompt, kind=None):
    """Prompt until the user types a valid name; blank input cancels (returns None)."""
    while True:
        text = input(prompt).strip()
        if not text:
            return None
        try:
            return g.resolve(text, kind)
        except (NodeNotFound, AmbiguousNode) as err:
            print(f"  {err.args[0]}")


def show_movies_of_person(g):
    p = ask_node(g, "Person: ", "person")
    if p is None:
        return
    print(f"\n{g.label[p]} worked on {len(g.adj[p])} movie(s):")
    for m in g.movies_of(p):
        print(f"  - {g.label[m]}  [{g.role_text(p, m)}]")


def show_people_of_movie(g):
    m = ask_node(g, "Movie: ", "movie")
    if m is None:
        return
    print(f"\n{g.label[m]}")
    for p in g.people_in(m):
        print(f"  - {g.label[p]}  [{g.role_text(p, m)}]")


def show_connection(g):
    a = ask_node(g, "First name: ")
    if a is None:
        return
    b = ask_node(g, "Second name: ")
    if b is None:
        return
    path = g.bfs_path(a, b)
    if path is None:
        print(f"\nNo connection: {g.label[a]} and {g.label[b]} are in different clusters.")
        return
    print("\n" + g.describe_path(path))
    if g.node_type[a] == g.node_type[b] == "person":
        n = (len(path) - 1) // 2
        print(f"Degrees of separation: {n} (number of movies in the chain)")


def show_explore(g):
    start = ask_node(g, "Start from (person or movie): ")
    if start is None:
        return
    raw = input("Max steps away (blank = no limit): ").strip()
    limit = int(raw) if raw.isdigit() else None
    found = g.dfs_reachable(start, limit)
    people = sorted((g.label[k] for k in found if k != start and g.node_type[k] == "person"))
    movies = sorted((g.label[k] for k in found if k != start and g.node_type[k] == "movie"))
    scope = "no depth limit" if limit is None else f"within {limit} step(s)"
    print(f"\nFrom {g.label[start]} ({scope}) DFS reaches {len(people)} people and {len(movies)} movies.")
    print("  People:", ", ".join(people) or "none")
    print("  Movies:", ", ".join(movies) or "none")


def show_common(g):
    a = ask_node(g, "First person: ", "person")
    if a is None:
        return
    b = ask_node(g, "Second person: ", "person")
    if b is None:
        return
    shared = g.common_movies(a, b)
    if shared:
        print(f"\n{g.label[a]} and {g.label[b]} share:")
        for m in shared:
            print(f"  - {g.label[m]}")
    else:
        print(f"\n{g.label[a]} and {g.label[b]} have no movies in common.")


def show_collaborators(g):
    p = ask_node(g, "Person: ", "person")
    if p is None:
        return
    collab = g.collaborators(p)
    print(f"\n{g.label[p]} has worked with {len(collab)} people:")
    for other in sorted(collab, key=lambda k: g.label[k]):
        movies = ", ".join(g.label[m] for m in collab[other])
        print(f"  - {g.label[other]}  ({movies})")

def show_all_nodes(g):
    print("\nPEOPLE:")
    for k in sorted((k for k, t in g.node_type.items() if t == "person"), key=lambda k: g.label[k]):
        print("  ", g.label[k])
    print("MOVIES:")
    for k in sorted((k for k, t in g.node_type.items() if t == "movie"), key=lambda k: g.label[k]):
        print("  ", g.label[k])

def show_components(g):
    comps = g.connected_components()
    print(f"\nThe data splits into {len(comps)} separate cluster(s):")
    for i, comp in enumerate(comps, 1):
        movies = sorted(g.label[k] for k in comp if g.node_type[k] == "movie")
        people = sum(1 for k in comp if g.node_type[k] == "person")
        print(f"  {i}. {people} people, {len(movies)} movies: {', '.join(movies)}")


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_CSV
    g = load_graph(path)
    people, movies, edges = g.stats()
    print(f"Loaded {people} people, {movies} movies, {edges} credits.")
    while True:
        print(MENU)
        try:
            choice = input("Choose: ").strip()
        except EOFError:
            break
        if choice == "0":
            break
        elif choice == "1":
            show_movies_of_person(g)
        elif choice == "2":
            show_people_of_movie(g)
        elif choice == "3":
            show_connection(g)
        elif choice == "4":
            show_explore(g)
        elif choice == "5":
            show_common(g)
        elif choice == "6":
            show_collaborators(g)
        elif choice == "7":
            show_all_nodes(g)
        elif choice == "8":
            show_components(g)
        else:
            print("Please enter a number from the menu.")
            continue
    print("Thank you!")


if __name__ == "__main__":
    main()
