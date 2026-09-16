# Slides

Edit this file, then run `python3 build.py` in this folder.

Slides are split by a line that is only `---`. Optional first lines: `class: center-slide` and `skip: label`. Speaker notes start at `Notes:`. Boxes: `:::ask` `:::subtitle` `:::big` `:::muted` `:::layer` `:::boxes` and `::box`.

Numbering: `section.slide`. First slide of a section names the section. 1 intro · 2 the problem · 3 files · 4 RAM vs disk · 5 timing · 6 pain with files · 7 what a database is · 8 SQL · 9 inside the box · 10 indexes · 11 other kinds · 12 build one · 13 questions.

---

class: center-slide

# How Computers Remember

:::subtitle
Aman Mangal
YugabyteDB
15 September, 2026
:::

---

skip: 1.1 · intro

## Who I am

- Aman Mangal, from Jaipur
- Studied computer science: IIT Bombay, then Georgia Tech
- Worked at small as well as large companies: Bell Labs, Zeotap, Arista Networks
- Now I help build databases: Dgraph (Graph Database)
- Currently working at YugabyteDB (Distributed Postgres)

---

class: center-slide
skip: 1.2

## What is the difference between a computer and a human?

Notes:
A human remembers after sleep. A computer forgets when the program stops, unless we write the data down.

---

skip: 2.1 · the problem

## The problem

Zenith School of AI wants a register of students:

- name
- roll number
- batch
- exam score

We need to be able to find a student by roll number.

Notes:
Run `scripts/student.py`: add a student, find by roll, close, run again. The student is gone. That is RAM.

---

class: check-slide
skip: 2.2 · check

## Quick check

:::ask

- While the program is running, where does `name` live?
- You close the program. What happens to it?
- Is a Python list a good place for the school register? Why not?
- We never typed the names into the code. So where were they?
:::

Notes:
- In RAM, while the program is running.
- It is gone.
- No. The list dies when the program stops.
- In RAM, from what they typed.

---

class: center-slide
skip: 2.3

:::big
If a variable is gone when the program ends…
:::

## Then how does WhatsApp still have your chats?

Notes:
Something writes the chats down somewhere that survives restart. That place is not RAM.

---

skip: 2.4

## A program forgets.

The school cannot. We need a place that:

- still has the data after the program stops
- can find one student without reading everyone
- stays right when two people type at once
- does not leave half a record if the computer dies

Notes:
That place is a database. Variables and lists already failed the first line.

---

skip: 2.5

## You download a 2 GB movie

:::big
Would you keep the whole movie only in RAM?
:::

:::ask
**Ask.** What happens to RAM when you restart the laptop?
Why can you still play the movie tomorrow?
:::

Notes:
The movie is a file on disk.

---

skip: 3.1 · files · live

## Save it in a file

1. Write students to `students.txt`
2. Close Python
3. Open Python again
4. Read the file — they are still there

:::ask
**Ask.** Did we solve "data dies with the program"?
Can we find one student in 10,000?
Can two people write at once?
:::

Notes:
Files fix "gone when the program ends". They do not fix search or two people writing.

---

class: check-slide
skip: 3.2 · check

## Quick check

:::ask

- In your own words: what is a file?
- What is a path?
- Restart the laptop. Is the file still there? Is RAM still there?
- Files fixed one problem for us. Which one?
- Which problems did files *not* fix?
:::

Notes:
- A named bunch of bytes on disk.
- Where the file sits, e.g. `students.txt`.
- File yes. RAM no.
- Data still there after the program stops.
- Finding one student, two people saving at once.

---

skip: 4.1 · RAM vs disk

## Why we need both

|                              | RAM       | SSD           | Hard disk |
| ---------------------------- | --------- | ------------- | --------- |
| How it feels                 | Instant   | Fast          | Slow      |
| Still there after power off? | No        | Yes           | Yes       |
| Cost per GB                  | Costliest | In the middle | Cheapest  |


:::ask
**Ask.** If RAM is so fast, why not keep the whole internet only in RAM?
If disk remembers everything, why do we need RAM at all?
:::

Notes:
We want fast, cheap, huge, and it survives shutdown. One box cannot be all four.
Doubtnut / Zeotap: the database was slow because the disk was slow.

---

skip: 4.2

## How much slower is disk?

:::muted
Pretend one RAM read is one second. Then roughly:
:::


| What                                  | Time     | Feels like     |
| ------------------------------------- | -------- | -------------- |
| 1 RAM read                            | ~100 ns  | 1 second       |
| Read from SSD                         | ~100 µs  | ~15–20 minutes |
| Find a spot on an old hard disk       | ~5–10 ms | ~1–2 days      |
| A message to another country and back | ~150 ms  | ~weeks         |


:::ask
**Ask.** Finding one student takes one slow disk read. Fine for 1 student? For 1 million?
Why would a database keep a copy of busy data in RAM?
:::

Notes:
They do not need to remember ns. RAM is much faster than disk.

---

class: center-slide
skip: 4.3

Remember this:

## Disk is slow.<br>RAM is small.<br>Crashes happen.

---

class: check-slide
skip: 4.4 · check

## Quick check

:::ask

- Which is faster: RAM or disk?
- Which one is still there after you shut down?
- So why does a computer have both?
- Roughly how much slower is disk? Ten times? A thousand?
:::

Notes:
"A lot slower" is enough. Guess the ratio, then run the scripts.

---

skip: 5.1 · timing · live

## Let's time it

Same number of Zenith students (`N = 10000`):

1. `scripts/time_ram.py` — dict in RAM
2. `scripts/time_disk.py` — text file on disk

Print both times. Disk time divided by RAM time is the ratio.

Notes:
`python3 scripts/time_ram.py` then `python3 scripts/time_disk.py`. Same `N`. Ratio = disk time / RAM time.

---

class: center-slide
skip: 5.2

## Disk was ~___× slower

:::ask
**Ask.** Which number would you tell a friend?
Does this mean files are bad?
If disk is slow, what should a database try to do?
:::

Notes:
Fill in the blank from the live run. A database should avoid extra disk reads.

---

class: center-slide
skip: 6.1 · pain with files

## Is a database just a file?

Notes:
Most will say yes, a fancy file. Do not answer yet.

---

skip: 6.2

## Let's say we write to 3 files

```text

students.txt
fees.txt
attendance.txt
```

Three files. One school. Many problems.

---

skip: 6.3

## Problem 1: finding one student

:::big
Find roll `ZSA-042`.
:::

No help: start at the top. Read every line. Until you find it.

:::ask
**Ask.** 30 students: fine?
30,000 students: still fine?
What if every click on the school website searches the whole file from the top?
:::

---

skip: 6.4

## Problem 2: two people saving

Front office and exam cell both open `students.txt`.

Both click save.

:::ask
**Ask.** Whose save wins?
What does a broken file look like if you open it in Notepad?
:::

Notes:
Two people writing the same file at once. Lines get mixed.

---

skip: 6.5

## Problem 3: crash while saving

Power cut while saving a new score.

Half a line. Or the student is in memory but not on disk. Or the score is `"8` and then nothing.

:::ask
**Ask.** Is half a record better than no save?
How would you even know the file is broken?
:::

---

skip: 6.6

## More problems

- Same address in three files. Three different versions.
- Someone types `"twenty"` in the marks column
- Every app tries to fix this itself, badly

Someone had to solve this **once**, well, **for everyone**.

:::ask
**Ask.** Which of these would you want a product to handle for you?
:::

---

class: check-slide
skip: 6.7 · check

## Quick check

:::ask

- Name three problems with keeping the register in a text file.
- Which one is the worst for a school? Why?
- Now vote again: is a database just a file?
:::

Notes:
Finding one student, two people saving, crash in the middle. Next slide is the answer to the vote.

---

skip: 7.1 · what a database is

## What a database is

:::big
A **program** that **looks after your files** so you do not break them.
:::

Not magic. Not Excel with extra buttons. A program that runs all the time and keeps your data safe.

:::ask
**Ask.** So is it *just* a file?
What is new: the file, or the program that will not let you wreck the file?
:::

---

skip: 7.2

## What it does for you

1. **Shape** — tables, rows, columns. Score must be a number. Not `"twenty"`.
2. **Links** — store a student once. Other records point to them.
3. **Safety** — two people writing, and crashes, are its job, not yours.
4. **You say what you want** — you do not write the loop. It figures out how.

Notes:
Draw a `students` table. One row = one student. Score must be a number. If attendance points at roll, you fix a name in one place.

---

class: center-slide
skip: 7.3

In Python you write the loop.

In a database you describe the answer.

## That is SQL

---

class: check-slide
skip: 7.4 · check

## Quick check

:::ask

- In one line: what is a database?
- Name two things it does for you.
- Why should the score column only take numbers?
- We store a student once and point at them. Why is that better than copying?
:::

Notes:
A program that looks after your files so you do not break them.

---

skip: 8.1 · SQL

## When you build a website

You will **not** do `open("students.txt")`.

You send a **question** to a database.

Notes:
That question is SQL.

---

skip: 8.2 · one query only

## Read it in English

```sql

SELECT name, score
FROM students
WHERE batch = '2026'
  AND score >= 90;
```

:::muted
Names and scores of 2026 students who scored at least 90.
:::

:::ask
**Ask.** Where is the `for` loop?
Who writes the loop now?
:::

---

skip: 8.3

## How vs what

- **Python:** you write the steps — loop, `if`, append
- **SQL:** you say what you want back

The database may find a faster way than you would.

---

skip: 8.4

## Two computers

:::boxes
::box

### App computer

runs your website

you can have many of these
::box

### Database computer

needs RAM and a fast disk

the one real copy of the data

backups live here
:::

:::ask
**Ask.** Website is down. Database is up. Is the school's data gone?
Five copies of the app, each with its own `students.txt` — what goes wrong?
:::

Notes:
Website wants CPU. Database wants RAM and fast disk. Many website computers, one student list.

---

class: check-slide
skip: 8.5 · check

## Quick check

:::ask

- In Python you write the loop. In SQL you write what?
- Why is the database usually on its own computer?
- We have five website computers. How many copies of the student list?
:::

Notes:
Last answer: one copy.

---

skip: 9.1 · inside the box

## Inside the box

:::layer
your question (text)
→ it arrives
→ check the SQL
→ pick a plan
→ do the work
→ keep it safe (all or nothing)
→ keep a copy in RAM
→ save on disk
:::

:::ask
**Ask.** In one line: what does the app send? What should come back?
:::

Notes:
App sends SQL text. Comes back rows, or an error.

---

skip: 9.2

## Your question arrives

:::big
Your question is just **text**, sent over the network.
:::

The database is another program, waiting for messages.

:::ask
**Ask.** Is the database inside your Python file?
Why might it say no? (wrong password, too many people)
:::

---

skip: 9.3

## Check the SQL

Is this valid SQL?

Turn the text into a **tree** the rest of the program can walk.

Bad SQL → error. It has not touched the disk yet.

---

skip: 9.4

## Pick a plan

There are many ways to get the same answer.

The database **guesses which way is cheaper** and picks one.

Same SQL can be fast or slow.

:::ask
**Ask.** 10,000 students, find one roll number: read everyone, or jump if you have a sorted list?
Who should choose — you, or the software that knows the files?
:::

Notes:
Correct SQL can still be slow.

---

skip: 9.5

## Do the work

:::big
Read the data. Make the rows. Send them back.
:::

:::muted
This is the "now actually do it" part.
:::

---

skip: 9.6

## Where the data sits

- Disk is cut into **pages** (chunks, not one giant text file)
- Busy pages sit in RAM so we do not wait for disk every time
- The real copy, in the end, is on disk

:::ask
**Ask.** Why keep a copy in RAM?
If we only change RAM and the machine dies…?
:::

---

skip: 9.7

## All or nothing

Never half.

Take ₹100 from Aman. Give ₹100 to Riya.
If it crashes in the middle, the money must not vanish.

Notes:
Zenith version: move a student from Batch A to Batch B. After a crash they must not be in both, or in neither.
The database writes down what it plans to do, then does it. After a crash it can finish or undo. That write-ahead is called a write-ahead log.

---

skip: 9.8

## Why bank websites feel slow

Keeping data safe **takes time**:

- wait until the write has really hit disk
- wait if someone else is changing nearby data
- sometimes wait for another computer

:::big
Slow can mean: we did not lose your money.
:::

:::ask
**Ask.** Exam marks: fast, or never half-written?
Where is "fast and maybe wrong" OK? Game scores vs fees.
:::

---

class: check-slide
skip: 9.9 · check

## Quick check

:::ask

1. Name two steps between your SQL text and the bytes on disk.
2. What does "pick a plan" mean?
3. What does all or nothing mean, in one line?
4. Why can the same query be fast one day and slow another?

:::

---

class: center-slide
skip: 10.1 · indexes

Nobody reads 900 pages to find the word “recursion.”

## They use the index at the back

---

skip: 10.2

## Same idea in a database

- No index: read **every row**
- Index: jump to the student
- We do this because **disk is slow**

:::ask
**Ask.** For "search by roll number", which column would you index?
Would you also index `score`? When yes? When no?
:::

Notes:
At Dgraph we built indexes without breaking data while people were still writing.

---

skip: 10.3

## Nothing is free

- The index takes extra space
- Every new student / change must update the index too

:::muted
The name for this structure is B-tree or LSM tree.
:::

:::ask
**Ask.** If we indexed every column, what would go wrong?
:::

---

class: check-slide
skip: 10.4 · check

## Quick check

:::ask

- What does an index save us from doing?
- Why do we not just index everything?
- Which is slower with an index: reading a student, or adding a student?
:::

Notes:
Adding is slower: the index has to be updated too. Indexes exist because disk is slow.

---

class: center-slide
skip: 11.1 · other kinds

There is no “best” database.

## Different jobs.<br>Different tools.

---

class: tight-table
skip: 11.2

## Other kinds

| Kind                 | Good for                               | Names                              |
| -------------------- | -------------------------------------- | ---------------------------------- |
| SQL                  | Tables, links, must be right           | Postgres, MySQL                    |
| Document             | Data that is not all the same shape    | MongoDB                            |
| Cache                | Look up one thing, very fast           | Redis                              |
| Time series          | New numbers over time                  | InfluxDB, Prometheus               |
| Vector               | Find *similar*, not exact              | Pinecone, pgvector                 |
| Column               | Add up one field on millions of rows   | ClickHouse, Snowflake, Redshift    |
| SQL on many machines | Same SQL rules, many computers         | YugabyteDB, CockroachDB            |


Notes:
Vector: text becomes a list of numbers. Close in that space means similar meaning.
Column: stores each field together, so summing one column is fast. Row stores (Postgres) are better when you need the whole student.
YugabyteDB is Postgres on many machines, because one machine runs out of RAM and disk. Hard part: all or nothing when a machine dies.

---

class: check-slide
skip: 11.3 · check

## Quick check

:::ask

- Why would Instagram not keep your feed only in `feed.txt`?
- Why might a game use a fast cache *and* a SQL database?
- Why did "find similar" databases show up when ChatGPT did?
- Is there a best database?
:::

Notes:
No. Different jobs, different tools.

---

skip: 12.1 · build one

## Could I build one?

- Tiny **get / put** store: a weekend
- Tiny **SQL** engine: a semester
- A real database at work: thousands of engineer-years

Building a tiny one is one of the best things you can do as a student.

---

skip: 12.2

## What to learn next

- A systems language (C, C++, Go, Rust — pick later)
- Trees and hashing
- OS: files, memory, programs running at once
- Networks: one program talking to another
- Then: reading SQL, saving bytes, two people at once, crash recovery

:::muted
Homework: save get/put in a file, then keep a map in RAM, then survive a crash.
:::

Notes:
That homework is the first half of this talk. github.com/mangalaman93 if they ask later.

---

class: center-slide
skip: 13.1 · questions

# Questions?

Notes:
If it is quiet: biggest pile of data on your phone? What breaks first if too many people use a website? If you built the Zenith site this week, what would you not put in a text file?
