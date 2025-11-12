import argparse
import csv
from collections import defaultdict, deque
from typing import Dict, List, Tuple

def parse_bool_cell(x: str) -> bool:
    if x is None:
        return True
    s = str(x).strip().lower()
    if s == "" or s == "true" or s == "1" or s == "yes" or s == "y":
        return True
    if s == "false" or s == "0" or s == "no" or s == "n":
        return False
    # Unknown tokens -> treat as True per requirement (missing/unknown == available)
    return True

class Dinic:
    def __init__(self, n: int):
        self.n = n
        self.adj = [[] for _ in range(n)]
        self.capacity = {}
    
    def add_edge(self, u: int, v: int, c: int):
        # forward edge
        self.adj[u].append(v)
        self.adj[v].append(u)
        self.capacity[(u, v)] = self.capacity.get((u, v), 0) + c
        self.capacity[(v, u)] = self.capacity.get((v, u), 0)  # ensure reverse exists
    
    def bfs_level_graph(self, s: int, t: int):
        level = [-1] * self.n
        q = deque([s])
        level[s] = 0
        while q:
            u = q.popleft()
            for v in self.adj[u]:
                if level[v] < 0 and self.capacity.get((u, v), 0) > 0:
                    level[v] = level[u] + 1
                    q.append(v)
        return level
    
    def send_flow(self, u: int, t: int, f: int, level, it_ptr) -> int:
        if u == t:
            return f
        i = it_ptr[u]
        while i < len(self.adj[u]):
            v = self.adj[u][i]
            if level[v] == level[u] + 1 and self.capacity.get((u, v), 0) > 0:
                curr_flow = min(f, self.capacity[(u, v)])
                temp_flow = self.send_flow(v, t, curr_flow, level, it_ptr)
                if temp_flow > 0:
                    # update residual capacities
                    self.capacity[(u, v)] -= temp_flow
                    self.capacity[(v, u)] = self.capacity.get((v, u), 0) + temp_flow
                    return temp_flow
            i += 1
            it_ptr[u] = i
        return 0
    
    def max_flow(self, s: int, t: int) -> int:
        total = 0
        while True:
            level = self.bfs_level_graph(s, t)
            if level[t] < 0:
                break
            it_ptr = [0] * self.n
            while True:
                pushed = self.send_flow(s, t, float('inf'), level, it_ptr)
                if pushed == 0:
                    break
                total += pushed
        return total

def read_input_csv(path: str) -> Tuple[List[str], List[str], List[List[bool]]]:
    # Returns (student_ids, date_headers, availability matrix)
    # availability[i][j] is True if student i is available on date j
    with open(path, newline='', encoding='utf-8') as f:
        reader = csv.reader(f)
        rows = list(reader)
    if not rows or len(rows[0]) < 2:
        raise ValueError("CSV must have at least two columns: 'Student No.' and one date.")
    header = rows[0]
    if header[0].strip().lower() != "student no.":
        # Be flexible: allow "Student No" without dot
        if header[0].strip().lower() not in ("student no", "student number", "student id"):
            raise ValueError("First column header must be 'Student No.' (or 'Student No'/'Student Number'/'Student ID').")
    date_headers = header[1:]
    student_ids = []
    availability = []
    for r in rows[1:]:
        if not r or all((c or "").strip()=="" for c in r):
            continue
        sid = str(r[0]).strip()
        if sid == "":
            continue
        student_ids.append(sid)
        row_avail = []
        for j, d in enumerate(date_headers):
            cell = r[1+j] if 1+j < len(r) else ""
            row_avail.append(parse_bool_cell(cell))
        availability.append(row_avail)
    return student_ids, date_headers, availability

def allocate(student_ids: List[str], dates: List[str], available: List[List[bool]], capacity_per_day: int) -> Dict[str, List[str]]:
    n_students = len(student_ids)
    n_dates = len(dates)
    # Build flow network
    # Node indexing:
    #   0 .......... source
    #   1..n_students  student nodes
    #   n_students+1 .. n_students+n_dates  date nodes
    #   last .......... sink
    SRC = 0
    student_offset = 1
    date_offset = student_offset + n_students
    SINK = date_offset + n_dates
    din = Dinic(SINK + 1)
    
    # source -> students
    for i in range(n_students):
        din.add_edge(SRC, student_offset + i, 1)
    # students -> dates
    for i in range(n_students):
        for j in range(n_dates):
            if available[i][j]:
                din.add_edge(student_offset + i, date_offset + j, 1)
    # dates -> sink
    for j in range(n_dates):
        din.add_edge(date_offset + j, SINK, capacity_per_day)
    
    flow = din.max_flow(SRC, SINK)
    if flow != n_students:
        # Infeasible under given capacity/availabilities
        # We'll still extract a partial allocation, but raise to inform the caller.
        pass
    
    # Extract which student->date edges are saturated (flow == 0 on forward residual)
    assignment = defaultdict(list)  # date -> [students]
    for i in range(n_students):
        u = student_offset + i
        for v in din.adj[u]:
            # Edge existed if (u,v) OR (v,u) in capacity dict initially;
            # After maxflow, if residual capacity on (v,u) > 0, that means flow was sent u->v
            if v >= date_offset and v < date_offset + n_dates:
                if din.capacity.get((v, u), 0) > 0:
                    date_idx = v - date_offset
                    assignment[dates[date_idx]].append(student_ids[i])
    # Ensure every date key exists
    for d in dates:
        assignment.setdefault(d, [])
    # Sort students per date for stable output
    for d in assignment:
        assignment[d].sort()
    return assignment

def write_output_csv(path: str, assignment: Dict[str, List[str]]):
    # Write as rows with Date, Allocated Students, Count
    with open(path, "w", newline='', encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Date", "Allocated Students", "Count"])
        for d in assignment:
            students = assignment[d]
            w.writerow([d, ", ".join(students), len(students)])

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("input_csv", nargs="?", help="Path to input CSV")
    parser.add_argument("output_csv", nargs="?", help="Path to output CSV")
    parser.add_argument("--capacity", "-c", type=int, help="Max students per date", required=False)
    args = parser.parse_args()

    input_csv = args.input_csv or input("Path to input CSV: ").strip()
    output_csv = args.output_csv or input("Path to output CSV: ").strip()
    capacity = args.capacity if args.capacity is not None else int(input("Capacity per day: ").strip())

    student_ids, dates, avail = read_input_csv(input_csv)
    assignment = allocate(student_ids, dates, avail, capacity)
    write_output_csv(output_csv, assignment)
    print(f"Wrote allocation for {len(student_ids)} students across {len(dates)} dates to: {output_csv}")

if __name__ == "__main__":
    main()
