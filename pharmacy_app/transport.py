from dataclasses import dataclass

@dataclass
class TransportSolution:
    plan: list[list[float]]
    total_cost: float
    suppliers: list[str]
    consumers: list[str]
    costs: list[list[float]]
    iterations: int

def balance_transport_problem(
    supply: list[float],
    demand: list[float],
    costs: list[list[float]],
    suppliers: list[str],
    consumers: list[str],
) -> tuple[list[float], list[float], list[list[float]], list[str], list[str]]:
    """Приводит транспортную задачу к закрытому виду при необходимости"""
    sup = [float(x) for x in supply]
    dem = [float(x) for x in demand]
    mat = [[float(v) for v in row] for row in costs]
    sup_names = list(suppliers)
    dem_names = list(consumers)

    total_sup = sum(sup)
    total_dem = sum(dem)

    if total_sup > total_dem:
        diff = total_sup - total_dem
        dem.append(diff)
        dem_names.append("Фиктивный склад/резерв")
        for row in mat:
            row.append(0.0)
    elif total_dem > total_sup:
        diff = total_dem - total_sup
        sup.append(diff)
        sup_names.append("Фиктивный поставщик")
        mat.append([0.0 for _ in dem])

    return sup, dem, mat, sup_names, dem_names

def _min_element_initial_plan(
    supply: list[float],
    demand: list[float],
    costs: list[list[float]],
) -> list[list[float]]:
    """Находит начальное опорное решение методом минимального элемента"""
    m, n = len(supply), len(demand)
    rem_sup = supply[:]
    rem_dem = demand[:]
    plan = [[0.0] * n for _ in range(m)]

    while True:
        best_val = None
        best_cell = None
        for i in range(m):
            if rem_sup[i] <= 1e-9:
                continue
            for j in range(n):
                if rem_dem[j] <= 1e-9:
                    continue
                if best_val is None or costs[i][j] < best_val:
                    best_val = costs[i][j]
                    best_cell = (i, j)

        if best_cell is None:
            break

        i, j = best_cell
        qty = min(rem_sup[i], rem_dem[j])
        plan[i][j] = qty
        rem_sup[i] -= qty
        rem_dem[j] -= qty

    return plan

def _compute_potentials(
    plan: list[list[float]],
    costs: list[list[float]],
) -> tuple[list[float | None], list[float | None]]:
    """Вычисляет потенциалы u_i и v_j по базисным клеткам: u_i + v_j = c_ij"""
    m, n = len(costs), len(costs[0])
    u: list[float | None] = [None] * m
    v: list[float | None] = [None] * n
    u[0] = 0.0

    changed = True
    while changed:
        changed = False
        for i in range(m):
            for j in range(n):
                if plan[i][j] > 1e-9:
                    if u[i] is not None and v[j] is None:
                        v[j] = costs[i][j] - u[i]
                        changed = True
                    elif v[j] is not None and u[i] is None:
                        u[i] = costs[i][j] - v[j]
                        changed = True

    return u, v

def _find_cycle(
    basis: set[tuple[int, int]],
    start: tuple[int, int],
) -> list[tuple[int, int]] | None:
    """Ищет замкнутый цикл по базисным клеткам с началом/концом в клетке start"""
    nodes = list(basis | {start})
    n_nodes = len(nodes)
    idx_map = {pos: k for k, pos in enumerate(nodes)}
    start_idx = idx_map[start]

    # path хранит индексы узлов; next_dir: True = идти по строке, False = по столбцу
    def dfs(curr_idx: int, expect_row_move: bool, path: list[int]) -> list[int] | None:
        r, c = nodes[curr_idx]
        for nxt_idx in range(n_nodes):
            nr, nc = nodes[nxt_idx]
            if expect_row_move:
                if nr == r and nc != c:
                    if nxt_idx == start_idx and len(path) >= 4:
                        return path
                    if nxt_idx not in path:
                        res = dfs(nxt_idx, False, path + [nxt_idx])
                        if res:
                            return res
            else:
                if nc == c and nr != r:
                    if nxt_idx == start_idx and len(path) >= 4:
                        return path
                    if nxt_idx not in path:
                        res = dfs(nxt_idx, True, path + [nxt_idx])
                        if res:
                            return res
        return None

    res_indices = dfs(start_idx, True, [start_idx])
    if not res_indices:
        return None
    return [nodes[k] for k in res_indices]

def solve_transport_problem(
    supply: list[float],
    demand: list[float],
    costs: list[list[float]],
    suppliers: list[str] | None = None,
    consumers: list[str] | None = None,
    max_iter: int = 100,
) -> TransportSolution:
    """Решает транспортную задачу методом потенциалов (MODI)"""
    m, n = len(supply), len(demand)
    sup_names = suppliers or [f"Склад {i + 1}" for i in range(m)]
    dem_names = consumers or [f"Аптека {j + 1}" for j in range(n)]

    sup, dem, mat, s_names, d_names = balance_transport_problem(
        supply, demand, costs, sup_names, dem_names
    )
    plan = _min_element_initial_plan(sup, dem, mat)

    rows, cols = len(sup), len(dem)
    iterations = 0

    for _ in range(max_iter):
        iterations += 1
        u, v = _compute_potentials(plan, mat)

        # Если граф потенциалов распался аккуратно добавим нулевой базис
        while any(x is None for x in u) or any(y is None for y in v):
            added = False
            for i in range(rows):
                for j in range(cols):
                    if plan[i][j] <= 1e-9:
                        u_ok = u[i] is not None
                        v_ok = v[j] is not None
                        if u_ok ^ v_ok:
                            plan[i][j] = 1e-9
                            u, v = _compute_potentials(plan, mat)
                            added = True
                            break
                if added:
                    break
            if not added:
                break

        # Оценки свободных клеток: delta_ij = c_ij - (u_i + v_j)
        min_delta = 0.0
        entering_cell: tuple[int, int] | None = None
        for i in range(rows):
            for j in range(cols):
                if u[i] is not None and v[j] is not None:
                    delta = mat[i][j] - (u[i] + v[j])
                    if delta < min_delta - 1e-7:
                        min_delta = delta
                        entering_cell = (i, j)

        # Все оценки >= 0 — план оптимален
        if entering_cell is None:
            break

        basis = {(i, j) for i in range(rows) for j in range(cols) if plan[i][j] > 0.0}
        cycle = _find_cycle(basis, entering_cell)
        if not cycle:
            break

        # Чётные позиции цикла получают +, нечётные — -
        minus_cells = [cycle[idx] for idx in range(1, len(cycle), 2)]
        theta = min(plan[r][c] for r, c in minus_cells)

        for idx, (r, c) in enumerate(cycle):
            if idx % 2 == 0:
                plan[r][c] += theta
            else:
                plan[r][c] = max(0.0, plan[r][c] - theta)

    # Убираем микро-эпсилон из нулевых ячеек для чистого вывода
    clean_plan = [
        [0.0 if val < 1e-6 else round(val, 2) for val in row]
        for row in plan
    ]
    total_cost = round(
        sum(clean_plan[i][j] * mat[i][j] for i in range(rows) for j in range(cols)),
        2,
    )

    return TransportSolution(
        plan=clean_plan,
        total_cost=total_cost,
        suppliers=s_names,
        consumers=d_names,
        costs=mat,
        iterations=iterations,
    )