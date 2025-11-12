# Exam-Date-Allocation
This assumes CSV with following structure

#ROW 1
"Student No., date-month-year, date-month-year..."

#ROW 1+n
"Student#, TRUE/FALSE, TRUE/FALSE..."

TRUE = Available
FALSE = Not Available
BLANK = Assume TRUE

1. A student is only assigned where available
2. No date exceeds user defined student capacity
3. Every student gets one slot

Problem and Solution:
Bipartite matching with capacities. We can use maximum flow formulation

We model as a flow network such that:
Nodes:
    Source - Single start node
    One node per student
    One node per date
    Sink - Single end node
Edges:
    Source -> Student : Capactiy = 1 #Student can be assigned once
    Student -> date : Capacity = 1 #Student can only go to one date and only if available
    Date -> sink : Capactiy = daily limit #Number of students that can attend that date

Once we find maximu flow through network each unit of flow from source -> student -> date -> sink represents one valid assignment.

Algorithms:

Compute max flow through Dinic's algorithm
1. Build a level graph BFS
2. Find blocking flow DFS
3. Repeat 1,2 until no augmenting paths remain
Runs in O(E*sqrt(V)) for bipartite graphs

Implementation:
read_input_csv(path)

    Reads CSV file, validates headers, converts true/false and blanks into boolean values.

    returns:
    student_ids
    dates
    availability

allocate(student_ids, dates, available, capacity_per_day)

    Build flow network using Dinic
    Run max_flow(SRC, SINK) to comput max assignment
    Extract which student-date edges carried flow

    Returns:
    Dictionary {date: [students allocated to that date]}

write_output_csv(path, assignment)

    writes final result as:
    Date,Allocated Students, Count
    day-month-year,"S_ID, S_ID1,...",x
    day-month-year,"S_ID, S_ID1,...",x
    ...

main()
    Command-line arguments and calls