#!/usr/bin/env python3
"""Generate reasoning.jsonl: step-by-step reasoning lessons.

Answers follow one discipline: understand the problem, state the plan,
work through it, then verify the result before answering. Every number in
these lessons is chosen to be exactly checkable by hand.

Run:  python3 tools/gen_reasoning.py
"""
import json

OUT = "reasoning.jsonl"
L = []


def add(q, a):
    L.append((q.strip(), a.strip()))


add("A takes 6 hours and B takes 9 hours to do a job alone. How long together?", """**Plan:** Add their rates (job per hour), then invert.

1. A's rate = 1/6 job/hour. B's rate = 1/9 job/hour.
2. Combined rate = 1/6 + 1/9 = 3/18 + 2/18 = 5/18 job/hour.
3. Time = 1 / (5/18) = 18/5 = 3.6 hours.

**Check:** in 3.6 h, A does 3.6/6 = 0.6 and B does 3.6/9 = 0.4; total 1.0 job. ✓

**Answer:** 3.6 hours (3 hours 36 minutes). Never just average 6 and 9 - rates add, times don't.""")

add("A train travels 240 km in 3 hours. How long for 350 km at the same speed?", """**Plan:** speed = distance / time, then time = distance / speed.

1. Speed = 240 / 3 = 80 km/h.
2. Time for 350 km = 350 / 80 = 4.375 hours.
3. 0.375 h x 60 = 22.5 min.

**Check:** 80 x 4.375 = 350. ✓

**Answer:** 4 hours 22 minutes 30 seconds.""")

add("Bought a phone for 800 rupees and sold it for 1000. What is the profit percent?", """**Plan:** profit % is measured on the cost price unless stated otherwise.

1. Profit = 1000 - 800 = 200 rupees.
2. Profit % = 200 / 800 x 100 = 25%.

**Check:** 800 x 1.25 = 1000. ✓ (25% of the *selling* price would be 20% - always ask: percent *of what*?)

**Answer:** 25% profit on the cost price.""")

add("Mix 10 litres of 30% acid with 5 litres of 50% acid. What is the strength?", """**Plan:** track the amount of acid, not just percentages.

1. Acid from first: 30% of 10 = 3.0 L.
2. Acid from second: 50% of 5 = 2.5 L.
3. Total acid = 5.5 L in 15 L. Strength = 5.5 / 15 = 0.3667.

**Check:** 36.7% lies between 30% and 50%, closer to 30% because more of the weaker acid was used. ✓

**Answer:** about 36.7% acid.""")

add("What is the probability that two dice sum to 7?", """**Plan:** list favourable outcomes over all 36 equally likely pairs.

Pairs summing to 7: (1,6), (2,5), (3,4), (4,3), (5,2), (6,1) - that's 6.

Probability = 6 / 36 = 1/6 ≈ 16.7%.

**Check:** 7 is the most likely sum because it has the most pairs; sums like 2 and 12 have only 1 pair each (1/36). ✓

**Answer:** 1/6, about 16.7%.""")

add("What comes next in the sequence 2, 6, 12, 20, 30?", """**Plan:** look at differences first.

Differences: 6-2=4, 12-6=6, 20-12=8, 30-20=10. The gaps grow by 2 each time, so the next gap is 12.

Next term = 30 + 12 = 42.

**Check with a formula:** each term is n(n+1): 1x2=2, 2x3=6, 3x4=12, 4x5=20, 5x6=30, 6x7=42. ✓ Both methods agree.

**Answer:** 42.""")

add("Five people A, B, C, D, E sit in a row. B is in the middle. C is immediately right of B. E sits immediately left of B. A is at an end. Who sits where?", """**Plan:** place the fixed people first, then use what remains.

1. Middle = position 3, so B is at 3.
2. C immediately right of B -> C at 4.
3. E immediately left of B -> E at 2.
4. Positions 1 and 5 remain for A and D. Both are ends, so 'A is at an end' is satisfied by either - the clues fix the middle block but not which end A takes.

**Answer:** positions 1-5 are **(A or D), E, B, C, (the other of A/D)**. The forced part is E-B-C in positions 2-3-4; a well-posed puzzle would need one more clue (e.g. 'A is at the left end') to choose between AEBCD and DEBCA. Recognising under-determination is part of good reasoning.""")

add("How does the farmer get the fox, chicken and grain across the river?", """**Plan:** the chicken is the danger - it can be eaten by the fox, and it eats the grain. Keep fox and grain together (safe), never leave chicken alone with either.

1. Take the **chicken** across. (Fox + grain left behind: safe.)
2. Return alone.
3. Take the **fox** across.
4. Bring the **chicken** back.
5. Take the **grain** across. (Fox + grain together: safe.)
6. Return alone.
7. Take the **chicken** across. Done - all on the far bank, nothing was ever eaten.

**Check every bank after each trip:** at no point are chicken+fox or chicken+grain left alone together. ✓""")

add("Estimate how many piano tuners there are in a city of one million people.", """**Plan (Fermi estimation):** break an impossible question into guessable pieces.

1. People: 1,000,000. Households (at ~4 people each): ~250,000.
2. Suppose 1 in 10 households has a piano: ~25,000 pianos.
3. A piano is tuned about once every 2 years: ~12,500 tunings/year.
4. One tuner does ~4 tunings a day, ~250 working days: ~1,000 tunings/year.
5. Tuners needed = 12,500 / 1,000 ≈ 12-13.

**Answer:** roughly a dozen piano tuners. Each guess may be off, but errors partly cancel - the answer is the right order of magnitude, which is the point of estimation.""")

add("Ice-cream sales and drowning deaths rise together. Does ice cream cause drowning?", """**Plan:** correlation is not causation - look for a hidden third factor.

Both rise in summer. Hot weather makes people buy more ice cream *and* swim more. Temperature is a **confounder**: it drives both variables, so they move together without either causing the other.

To test causation you would need an experiment: two similar places with the same weather but different ice-cream sales, and check if drownings differ.

**Answer:** No - a common cause (hot weather) explains the correlation. This pattern (two things rising together) tricks people constantly in news and data.""")

add("Why is it surprising that 23 people usually share a birthday?", """**Plan:** count pairs, not people.

With 23 people there are 23x22/2 = 253 pairs. Each pair has a 1/365 chance of matching. Even though *your* birthday matching someone is unlikely, *some pair among the 253* matching is likely.

Exact maths: P(no match) = (364/365)(363/365)... down 22 terms ≈ 0.493. So P(at least one match) ≈ 1 - 0.493 = 0.507, just over 50%.

**Answer:** at 23 people a shared birthday is more likely than not - about 50.7%. Intuition counts people; probability counts pairs.""")

add("A price rises 20% then falls 20%. Is it back to the start?", """**Plan:** track the actual money, percentages of different bases differ.

Start: 100.
After +20%: 100 x 1.20 = 120.
After -20%: 120 x 0.80 = 96.

**Check:** the fall is 20% *of 120* = 24, bigger than the rise of 20. Net change = -4%.

**Answer:** No - it ends 4% lower than it started. Up then down by the same percent always loses, because the second percent acts on a bigger base.""")

add("What is the difference between simple and compound interest on 10000 at 10% for 2 years?", """**Plan:** compute both with their own formulas.

**Simple interest:** SI = P x r x t = 10000 x 0.10 x 2 = 2000. Total = 12000.

**Compound interest:** A = P(1+r)^t = 10000 x 1.1^2 = 10000 x 1.21 = 12100. Interest = 2100.

**Difference:** 2100 - 2000 = 100 - exactly the interest on the first year's 1000 interest (10%). ✓

**Answer:** compound pays 100 rupees more over 2 years; the gap grows every year after that.""")

add("Share 2100 rupees among A, B, C in the ratio 2:3:5. How much does each get?", """**Plan:** split by parts: ratio sum = 2+3+5 = 10 parts.

1. One part = 2100 / 10 = 210.
2. A = 2 x 210 = 420. B = 3 x 210 = 630. C = 5 x 210 = 1050.

**Check:** 420 + 630 + 1050 = 2100, and 420:630:1050 reduces to 2:3:5. ✓

**Answer:** A gets 420, B gets 630, C gets 1050 rupees.""")

add("Two angles of a triangle are 50 and 60 degrees. Find the third angle.", """**Plan:** angles in a triangle sum to 180 degrees.

Third angle = 180 - 50 - 60 = 70 degrees.

**Check:** all three are positive and less than 180, and the triangle is acute (all < 90). ✓

**Answer:** 70 degrees. This holds for every flat triangle - it is a theorem, not an approximation.""")

add("Three bells toll every 6, 8 and 10 minutes. They toll together at 9:00. When next?", """**Plan:** find the LCM of 6, 8, 10 - the first time all three coincide.

Prime factors: 6=2x3, 8=2^3, 10=2x5. LCM takes the highest powers: 2^3 x 3 x 5 = 120 minutes.

**Check:** 120 is divisible by 6 (20x), 8 (15x) and 10 (12x), and no smaller number works for all three. ✓

**Answer:** after 120 minutes, at 11:00.""")

add("How do I find duplicates in a list of a million numbers efficiently?", """**Plan:** choose the data structure by its lookup cost.

A nested loop compares every pair: about 10^12 comparisons - far too slow. A `set` answers 'have I seen this?' in O(1) average time, so one pass suffices: O(n) time, O(n) space.

```python
def find_duplicates(nums):
    seen, dupes = set(), set()
    for x in nums:
        if x in seen:
            dupes.add(x)
        seen.add(x)
    return dupes
```

**Check:** small case [3, 1, 3] -> {3}. ✓ Trade memory for a million-fold speedup - the right trade here.""")

add("Solve this seating puzzle with Python brute force: B is in the middle of 5 seats, C is immediately right of B, E immediately left of B. Print every valid row.", """**Plan:** generate all 120 orders and test the clues - brute force is a valid verification method.

```python
import itertools

names = ["A", "B", "C", "D", "E"]
solutions = []
for row in itertools.permutations(names):
    if row[2] != "B":        # B in the middle (position 3)
        continue
    if row[3] != "C":        # C immediately right of B
        continue
    if row[1] != "E":        # E immediately left of B
        continue
    solutions.append("".join(row))

print(solutions)
```

Output: `['AEBCD', 'DEBCA']` - exactly two rows satisfy the clues (A and D swap the ends). **Answer:** the middle block is always E-B-C; the ends are A/D in either order. Checking by program prevents the 'I think it's unique' mistake.""")

add("Measure exactly 4 litres with a 3-litre and a 5-litre jug. How?", """**Plan:** pour back and forth, tracking both jugs (fill A=5L, B=3L).

1. Fill the 5L jug. (5, 0)
2. Pour into the 3L jug. (2, 3)
3. Empty the 3L jug. (2, 0)
4. Pour the 2L into the 3L jug. (0, 2)
5. Fill the 5L jug again. (5, 2)
6. Top up the 3L jug - it needs only 1L. (4, 3)

**Check:** the 5L jug now holds 5 - 1 = 4 litres. ✓

**Answer:** 4 litres remain in the big jug after step 6.""")

add("Is the statement 'all even numbers are divisible by 4' true?", """**Plan:** one counterexample destroys a universal claim.

Test small even numbers: 2, 4, 6, 8, 10... 2 is even but 2 / 4 is not a whole number. 6 is another counterexample.

**Answer:** False. A single counterexample (2) disproves 'all'. Note the reverse is true: every number divisible by 4 *is* even - 'all' claims must be checked in the right direction, and tested with the smallest cases first.""")

add("If it rains, the ground gets wet. The ground is wet - did it rain?", """**Plan:** implication only runs one way.

Wet ground has many causes: rain, a sprinkler, a spilled bucket, morning dew. So wet ground does **not** prove rain. In logic: rain -> wet is true, but wet -> rain is a fallacy (affirming the consequent).

**Answer:** Not necessarily. Rain is *sufficient* for wet ground, but not *necessary* for it. To prove rain you need other evidence (clouds, rain gauge), not just the wet ground.""")

add("A car goes to a town at 40 km/h and returns at 60 km/h. What is its average speed for the round trip?", """**Plan:** average speed = total distance / total time - *not* the average of the two speeds. This is the harmonic mean.

Let the one-way distance be d. Total distance = 2d.
Time out = d/40, time back = d/60. Total time = d/40 + d/60 = (3d + 2d)/120 = 5d/120.
Average = 2d / (5d/120) = 240/5 = 48 km/h.

**Check with d=120:** out 3h, back 2h, total 5h for 240 km -> 48 km/h. ✓

**Answer:** 48 km/h, not 50. You spend longer at the slower speed, so it drags the average down.""")

add("What is the probability of at least one head in 3 coin flips?", """**Plan:** use the complement - 'at least one' is easier as 1 minus 'none'.

P(no heads at all) = P(all tails) = (1/2)^3 = 1/8.
P(at least one head) = 1 - 1/8 = 7/8 = 87.5%.

**Check by listing:** 8 outcomes (HHH, HHT, HTH, THH, HTT, THT, TTH, TTT) - only TTT has no head, so 7 of 8 have one. ✓

**Answer:** 7/8, about 87.5%.""")

add("A number is doubled, then 6 is added, then divided by 2 to give 15. Find the number.", """**Plan:** work backwards, undoing each step in reverse order.

1. Undo '/2': 15 x 2 = 30.
2. Undo '+6': 30 - 6 = 24.
3. Undo 'doubled': 24 / 2 = 12.

**Check forwards:** 12 doubled = 24, +6 = 30, /2 = 15. ✓

**Answer:** 12. Working backwards is the reliable method whenever the operations can be inverted step by step.""")

add("What comes next: 1, 2, 4, 8, ...?", """**Plan:** name the rule before answering - sequences alone do not determine the next term.

The simplest rule is 'double each time' (powers of 2): next = 16. That is the expected answer in most puzzles.

But other rules fit too: differences double (1, 2, 4...) gives the same here, while 'number of letters when spelling previous...' style rules differ.

**Answer:** 16, *assuming* the intended rule is doubling. A good reasoner states the assumed rule - without it, infinitely many continuations are possible, so honesty about the assumption matters more than the guess.""")

add("In a class of 30, 18 students play cricket, 15 play football, and 8 play both. How many play neither?", """**Plan:** inclusion-exclusion - the overlap group is counted twice if you just add.

Play at least one sport = 18 + 15 - 8 = 25.
Play neither = 30 - 25 = 5.

**Check with a Venn diagram:** only cricket = 18-8 = 10, only football = 15-8 = 7, both = 8. Total = 10+7+8+5 = 30. ✓

**Answer:** 5 students play neither.""")

add("Two trains 250 km apart approach each other at 60 and 40 km/h. When do they meet?", """**Plan:** approaching speeds add - the gap closes at the combined speed.

Closing speed = 60 + 40 = 100 km/h.
Meeting time = 250 / 100 = 2.5 hours.

**Check:** in 2.5 h train 1 covers 150 km, train 2 covers 100 km; 150 + 100 = 250. ✓

**Answer:** they meet after 2.5 hours (150 km from the first train's start).""")

add("Find the area of a circle with radius 7 cm (use pi = 22/7).", """**Plan:** area = pi x r^2.

Area = (22/7) x 7^2 = (22/7) x 49 = 22 x 7 = 154 cm^2.

**Check:** radius 7 divides out neatly with 22/7, giving an exact integer. The circumference would be 2 x (22/7) x 7 = 44 cm - do not mix the two formulas. ✓

**Answer:** 154 square centimetres.""")

add("Explain the 'think of a number' trick with algebra.", """**Plan:** let the number be x and simplify the expression.

Trick: pick x, add 5, double it, subtract 10, divide by 2.
Algebra: ((x + 5) x 2 - 10) / 2 = (2x + 10 - 10) / 2 = 2x / 2 = x.

**Check:** pick x=7: 12, 24, 14, /2 = 7. ✓ Always returns your number.

**Answer:** the trick works because +10 and -10 cancel and the doubling/halving cancel - algebra proves it for *every* starting number, not just the tested one.""")

add("How do you debug a failing program without guessing randomly?", """**Plan:** reproduce, read, hypothesise, change one thing, verify.

1. **Reproduce** with the smallest failing input. No repro = no understanding yet.
2. **Read the traceback**: the last line is the error; the stack shows the exact line.
3. **One hypothesis at a time**: 'this value is None here' - check with a print of the value and its type.
4. **Fix one thing**, re-run the reproduction.
5. **Regression-check**: re-run earlier passing examples so the fix broke nothing.

**Answer:** systematic debugging is hypothesis testing with evidence. Random edits occasionally 'fix' symptoms while hiding the real bug - the loop above finds causes.""")

add("How should I choose between two laptops for programming?", """**Plan:** decide by criteria first, products second (managed trade-offs, not vibes).

1. **Must-haves:** enough RAM (16GB+ for modern IDEs), fast SSD (512GB+), decent CPU, good keyboard/screen for long hours.
2. **Nice-to-haves:** metal body, longer battery, lighter weight if travelling.
3. **Score each finalist** against the must-haves; only then compare price.

**Answer:** list non-negotiables, score options against them, then let price break ties between models that pass. Writing criteria down first prevents being swayed by ads or colour choices - the same method works for any purchase, course or job decision.""")

add("How do you approach any hard problem you have never seen before?", """**Plan:** one universal method.

1. **Restate** it in your own words: inputs, outputs, goal.
2. **Small examples by hand**: compute tiny cases (n=1, 2, 3) and look for a pattern.
3. **Write the brute force** - correct before clever.
4. **List edge cases** (empty, zero, duplicates, extremes) and make the brute force survive them.
5. **Optimise only with a reason**: name the bottleneck (e.g. 'nested loop is O(n^2)'), then fix that specific thing.
6. **Verify**: re-run examples + edges; state complexity honestly.

**Answer:** understand, exemplify, brute-force, edge-case, optimise, verify. This order works for maths, coding, puzzles and real engineering - it is the core reasoning habit behind expert performance.""")

with open(OUT, "w", encoding="utf-8") as f:
    seen = set()
    count = 0
    for q, a in L:
        if (q, a) in seen:
            continue
        seen.add((q, a))
        f.write(json.dumps({"user": q, "assistant": a}, ensure_ascii=False) + "\n")
        count += 1
print(f"wrote {count} reasoning lessons to {OUT}")
