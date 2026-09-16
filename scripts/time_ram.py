import time

# Same N in time_ram.py and time_disk.py.
N = 10000

start = time.perf_counter()

students = {}
for i in range(N):
    roll = "ZSA-" + str(i)
    students[roll] = {
        "name": "Student " + str(i),
        "roll": roll,
        "batch": "2026",
        "score": str(i % 100),
    }

found = 0
for i in range(N):
    roll = "ZSA-" + str(i)
    student = students[roll]
    if student["roll"] == roll:
        found += 1

elapsed = time.perf_counter() - start

print("RAM (dict in memory)")
print("  students:", N)
print("  found:   ", found)
print("  time:    ", round(elapsed, 4), "seconds")
