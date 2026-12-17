"""
graph.py - Knowledge graph of people (actors/directors) and movies.

The graph is UNDIRECTED and BIPARTITE:  G = (V, E),  V = People U Movies.
An edge {person, movie} means "this person worked on this movie".
It is stored as an ADJACENCY LIST: a dict mapping each node to a list of
its neighbors.  Both directions are stored, so every edge appears twice.
"""

from collections import defaultdict, deque


# ----------------------------------------------------------------- helpers
def normalize(text):
    """Lowercase + collapse whitespace so 'Tom  Hanks ' == 'tom hanks'."""
    return " ".join(text.lower().split())


class NodeNotFound(KeyError):
    pass


class AmbiguousNode(KeyError):
    pass


# ------------------------------------------------------------------- graph
class KnowledgeGraph:
    def __init__(self):
        self.adj = defaultdict(list)    # node key -> list of neighbor keys
        self.node_type = {}             # node key -> "person" | "movie"
        self.label = {}                 # node key -> display name
        self.roles = defaultdict(set)   # (person key, movie key) -> {"actor", ...}

    # ----------------------------------------------------------- building
    @staticmethod
    def movie_label(title, year):
        # Two different films can share a title, so the year is part of the key.
        return f"{title.strip()} ({year})"

    def _add_node(self, display, node_type):
        key = normalize(display)
        if key not in self.node_type:
            self.node_type[key] = node_type
            self.label[key] = display.strip()
            self.adj[key] = []          # make sure every node has a list
        return key

    def add_credit(self, person, title, year, role):
        """Add the edge person -- movie (and remember the role)."""
        p = self._add_node(person, "person")
        m = self._add_node(self.movie_label(title, year), "movie")
        if m not in self.adj[p]:        # avoid duplicate edges
            self.adj[p].append(m)
            self.adj[m].append(p)
        self.roles[(p, m)].add(role.strip().lower())

    # ------------------------------------------------------------ lookups
    def resolve(self, query, kind=None):
        """
        Turn what the user typed into a node key.
        kind = "person", "movie" or None (either).
        A movie may be typed with or without its year if that is unambiguous.
        """
        q = normalize(query)
        if q in self.node_type and kind in (None, self.node_type[q]):
            return q
        if kind in (None, "movie"):
            matches = [k for k, t in self.node_type.items()
                       if t == "movie" and k.rsplit(" (", 1)[0] == q]
            if len(matches) == 1:
                return matches[0]
            if len(matches) > 1:
                options = ", ".join(self.label[k] for k in matches)
                raise AmbiguousNode(f"'{query}' matches several movies: {options}")
        raise NodeNotFound(f"'{query}' is not in the graph.")

    def neighbors(self, key):
        return self.adj[key]

    def movies_of(self, person):
        return sorted(self.adj[person], key=lambda k: self.label[k])

    def people_in(self, movie):
        return sorted(self.adj[movie], key=lambda k: self.label[k])

    def role_text(self, person, movie):
        return "/".join(sorted(self.roles[(person, movie)]))

    def stats(self):
        people = sum(1 for t in self.node_type.values() if t == "person")
        movies = len(self.node_type) - people
        edges = sum(len(v) for v in self.adj.values()) // 2
        return people, movies, edges

    # ---------------------------------------------------------------- BFS
    def bfs_path(self, start, goal):
        """
        Shortest path from start to goal as a list of node keys, or None.
        BFS explores level by level, so the first time it reaches `goal`
        it has used the fewest possible edges.   Time: O(V + E).
        """
        if start == goal:
            return [start]
        parent = {start: None}          # doubles as the visited set
        queue = deque([start])
        while queue:
            node = queue.popleft()
            for nbr in self.adj[node]:
                if nbr not in parent:
                    parent[nbr] = node
                    if nbr == goal:
                        return self._rebuild(parent, goal)
                    queue.append(nbr)
        return None

    @staticmethod
    def _rebuild(parent, node):
        path = []
        while node is not None:
            path.append(node)
            node = parent[node]
        return path[::-1]

    def degrees_of_separation(self, person_a, person_b):
        """Number of shared movies in the shortest chain (path length / 2)."""
        path = self.bfs_path(person_a, person_b)
        return None if path is None else (len(path) - 1) // 2

    def bfs_levels(self, start, max_depth=None):
        """Nodes grouped by distance from start: {0: [start], 1: [...], ...}"""
        dist = {start: 0}
        queue = deque([start])
        while queue:
            node = queue.popleft()
            if max_depth is not None and dist[node] >= max_depth:
                continue
            for nbr in self.adj[node]:
                if nbr not in dist:
                    dist[nbr] = dist[node] + 1
                    queue.append(nbr)
        levels = defaultdict(list)
        for node, d in dist.items():
            levels[d].append(node)
        return dict(levels)

    # ---------------------------------------------------------------- DFS
    def dfs_reachable(self, start, max_depth=None):
        """
        Everything reachable from start, as {node: depth}, found with an
        explicit-stack DFS.  Time: O(V + E) without a depth limit.

        With a depth limit, a node first reached by a long route might later be
        reachable by a shorter one, so we allow re-visiting a node whenever we
        find it at a smaller depth.  That keeps the result correct.
        """
        best = {}
        stack = [(start, 0)]
        while stack:
            node, depth = stack.pop()
            if node in best and (max_depth is None or best[node] <= depth):
                continue
            best[node] = depth
            if max_depth is None or depth < max_depth:
                for nbr in self.adj[node]:
                    stack.append((nbr, depth + 1))
        return best

    def connected_components(self):
        """Clusters of nodes that can reach each other (BFS from each unseen node)."""
        seen, components = set(), []
        for start in self.node_type:
            if start in seen:
                continue
            comp, queue = {start}, deque([start])
            seen.add(start)
            while queue:
                node = queue.popleft()
                for nbr in self.adj[node]:
                    if nbr not in seen:
                        seen.add(nbr)
                        comp.add(nbr)
                        queue.append(nbr)
            components.append(comp)
        return sorted(components, key=len, reverse=True)

    # ---------------------------------------------------- set-style queries
    def common_movies(self, person_a, person_b):
        """Movies both people worked on (intersection of their neighbor sets)."""
        shared = set(self.adj[person_a]) & set(self.adj[person_b])
        return sorted(shared, key=lambda k: self.label[k])

    def collaborators(self, person):
        """{other person: [shared movies]} for everyone who shares a movie."""
        result = defaultdict(list)
        for movie in self.adj[person]:
            for other in self.adj[movie]:
                if other != person:
                    result[other].append(movie)
        return dict(result)

    # ----------------------------------------------------------- printing
    def describe_path(self, path):
        """Human-readable chain, e.g.  Tom Hanks <—(actor)—> Apollo 13 (1995) <—(actor)—> Kevin Bacon"""
        parts = [self.label[path[0]]]
        for a, b in zip(path, path[1:]):
            person, movie = (a, b) if self.node_type[a] == "person" else (b, a)
            parts.append(f"<—({self.role_text(person, movie)})—> {self.label[b]}")
        return " ".join(parts)
