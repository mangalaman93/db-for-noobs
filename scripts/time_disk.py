import time

# Same N in time_ram.py and time_disk.py.
N = 10000
path = "students.txt"

start = time.perf_counter()

file = open(path, "w")
for i in range(N):
    roll = "ZSA-" + str(i)
    name = "Student " + str(i)
    batch = "2026"
    score = str(i % 100)
    file.write(roll + "," + name + "," + batch + "," + score + "\n")
file.close()

found = 0
for i in range(N):
    want = "ZSA-" + str(i)
    file = open(path, "r")
    for line in file:
        roll = line.strip().split(",")[0]
        if roll == want:
            found += 1
            break
    file.close()

elapsed = time.perf_counter() - start

print("Disk (text file)")
print("  students:", N)
print("  found:   ", found)
print("  time:    ", round(elapsed, 4), "seconds")
print("  file:    ", path)
