students = {}

def print_student(student):
    print()
    print("  Name:        ", student["name"])
    print("  Roll number: ", student["roll"])
    print("  Batch:       ", student["batch"])
    print("  Exam score:  ", student["score"])
    print()


while True:
    print()
    print("1. Add a student")
    print("2. Find a student by roll number")
    print("3. Exit")
    choice = input("Choose 1, 2 or 3: ")

    if choice == "1":
        name = input("Name: ")
        roll = input("Roll number: ")
        batch = input("Batch: ")
        score = input("Exam score: ")
        students[roll] = {
            "name": name,
            "roll": roll,
            "batch": batch,
            "score": score,
        }
        print("Saved.")
        print_student(students[roll])

    elif choice == "2":
        roll = input("Roll number: ")
        if roll in students:
            print_student(students[roll])
        else:
            print("No student with that roll number.")

    elif choice == "3":
        print("Bye!")
        break

    else:
        print("Please type 1, 2 or 3.")
