"""Region-independent numerical primitives for measured PS observations."""

import numpy as np
from collections import deque
from itertools import combinations
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import minimum_spanning_tree
from scipy.spatial import cKDTree

def temporal_system(dates, records, reference_date):
    positions = {d: i for i, d in enumerate(dates)}
    ref = positions[reference_date]
    rows = np.arange(len(records))
    a = np.zeros((len(records), len(dates)))
    a[rows, [positions[p["reference"]] for p in records]] = -1
    a[rows, [positions[p["secondary"]] for p in records]] = 1
    other = np.arange(len(dates)) != ref
    if np.linalg.matrix_rank(a[:, other]) != (len(dates) - 1):
        raise ValueError("Measured training interferograms do not connect all training epochs")
    inverse = np.zeros((len(dates), len(records)))
    inverse[other] = np.linalg.pinv(a[:, other])
    return a, inverse

def fit_epoch_model(relative_phase, epoch_height_response, time_years, toward_scale):
    """Solve the height/rate model in acquisition space, counting each acquisition once."""
    center = relative_phase - relative_phase.mean(axis=0)
    days = (time_years - time_years.mean()) / toward_scale
    h = epoch_height_response - epoch_height_response.mean(axis=0)
    tt = days @ days
    hh = (h * h).sum(axis=0)
    th = days @ h
    determinant = tt * hh - th * th
    identifiable = (hh > 0) & (determinant > tt * hh * 1e-4)
    trial = np.where(identifiable, determinant, np.nan)
    tr = days @ center
    hr = (h * center).sum(axis=0)
    rate = (hh * tr - th * hr) / trial
    height = (tt * hr - th * tr) / trial
    residual = center - days[:, None] * rate - h * height
    variance = (residual**2).sum(axis=0) / (len(days) - 3)
    return rate, height, np.sqrt(variance * hh / trial), relative_phase - epoch_height_response * height

def network_cycles(dates, pairs):
    edges = {(p["reference"], p["secondary"]): i for i, p in enumerate(pairs)}
    if len(edges) != len(pairs) or len(set(dates)) != len(dates):
        raise ValueError("Duplicate dates or pair edges")
    positions = {day: i for i, day in enumerate(dates)}
    if any(a not in positions or b not in positions or a >= b for a, b in edges):
        raise ValueError("Cycle analysis requires chronologically ordered edges")
    neighbors = {day: set() for day in dates}
    for a, b in edges:
        neighbors[a].add(b)
        neighbors[b].add(a)
    loops = []
    for a in dates:
        for b, c in combinations(sorted(day for day in neighbors[a] if day > a), 2):
            if (b, c) in edges:
                loops.append(("triangle", (a, b, c, a),
                              ((edges[a, b], 1), (edges[b, c], 1), (edges[a, c], -1))))

    tree = {day: [] for day in dates}

    def tree_path(a, b):
        todo = deque([(a, (a,), ())])
        seen = {a}
        while todo:
            day, walk, trace = todo.popleft()
            if day == b:
                return walk, trace
            for next_day, idx, sign in tree[day]:
                if next_day not in seen:
                    todo.append((next_day, (*walk, next_day), (*trace, (idx, sign))))
                    seen.add(next_day)
        return None

    order = sorted(edges, key=lambda ab: (abs(positions[ab[1]] - positions[ab[0]]), ab))
    for a, b in order:
        idx = edges[a, b]
        route = tree_path(a, b)
        if route is None:
            tree[a].append((b, idx, 1))
            tree[b].append((a, idx, -1))
        elif len(route[0]) > 3:
            walk, trace = route
            loops.append(("fundamental", (*walk, a), (*trace, (idx, -1))))
    return loops

def usable_triangles(endpoints):
    edge_id = {tuple(edge): i for i, edge in enumerate(endpoints)}
    adjacent = {}
    for a, b in endpoints:
        adjacent.setdefault(a, set()).add(b)
    return np.array([
        (index, edge_id[b, c], edge_id[a, c])
        for (a, b), index in edge_id.items()
        for c in sorted(adjacent[a] & adjacent.get(b, set()))
    ], dtype=int).reshape(-1, 3)

def integrate_confidence_forest(edges, phase, coherence):
    points, paired = np.unique(edges, return_inverse=True)
    rows, cols = paired.reshape(edges.shape).T
    n = len(points)
    cost = csr_matrix((1 / coherence, (rows, cols)), shape=(n, n))
    tree = minimum_spanning_tree(cost).tocoo()
    step = {(a, b): i for i, (a, b) in enumerate(zip(rows, cols))}
    connected = [[] for _ in points]
    forest_edges = np.zeros(len(edges), dtype=bool)
    for a, b in zip(tree.row, tree.col):
        i = step[a, b]
        forest_edges[i] = True
        connected[a].append((b, i, -1))
        connected[b].append((a, i, 1))
    projected = np.zeros((phase.shape[0], n), dtype=float)
    visited = np.zeros(n, dtype=bool)
    for seed in range(n):
        if visited[seed]:
            continue
        visited[seed] = True
        stack = [seed]
        while stack:
            vertex = stack.pop()
            for neighbor, i, sign in connected[vertex]:
                if not visited[neighbor]:
                    visited[neighbor] = True
                    projected[:, neighbor] = projected[:, vertex] + sign * phase[:, i]
                    stack.append(neighbor)
    return points, projected, rows, cols, forest_edges

def spatial_closure(endpoints, unwrapped):
    pairs = [{"reference": int(a), "secondary": int(b)} for a, b in endpoints]
    paths = network_cycles(sorted(np.unique(endpoints).tolist()), pairs)
    report = {}
    for kind in ("triangle", "fundamental"):
        phases = np.array([
            sum(sign * unwrapped[:, i].astype(float) for i, sign in trace)
            for selected, _, trace in paths if selected == kind
        ])
        turns = np.rint(phases / (2 * np.pi))
        report[kind] = {
            "cycles": len(phases), "training_phase_checks": int(phases.size),
            "nonzero_integer_cycle_differences": int(np.count_nonzero(turns)),
            "fractional_residual_max_abs_rad": (
                float(np.max(np.abs(phases - turns * (2 * np.pi)))) if phases.size else None
            ),
        }
    return report

def nearby_arcs(xy, radius, max_neighbors):
    tree = cKDTree(xy)
    if max_neighbors is None:
        return tree.query_pairs(radius, output_type="ndarray")
    _, indices = tree.query(xy, k=min(len(xy), max_neighbors + 1), distance_upper_bound=radius)
    point, position = np.where((indices < len(xy)) & (indices != np.arange(len(xy))[:, None]))
    return np.unique(np.sort(np.column_stack((point, indices[point, position])), axis=1), axis=0)

def distributed_leaders(xy, dispersion, spacing, per_cell):
    cells, indexes = np.unique(np.floor(xy / spacing), axis=0, return_inverse=True)
    counts = np.zeros(len(cells), dtype=int)
    selected = []
    for i in np.argsort(dispersion, kind="stable"):
        tag = indexes[i]
        if counts[tag] < per_cell:
            selected.append(i)
            counts[tag] += 1
    return np.asarray(selected, dtype=int)
