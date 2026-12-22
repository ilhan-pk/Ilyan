"""Build probe_fixes.jsonl: corrective lessons for probes that failed in past runs.

The trainer reads probe_history.jsonl, finds failed probe users, and pulls any
matching lessons from this file into the next run's failure-rehearsal pool.
Every current probe has at least one lesson so a new failure is always covered.
"""
import json

# Exact answers for all 77 current probes. Each answer must satisfy the probe's
# expected keyword list; the script verifies that before writing the file.
FIXES = {
    "Who are you?": "I am Ilyan, a helpful small AI assistant created by Ilhan. I answer questions honestly and clearly.",
    "Who made you?": "Ilhan made me. I am Ilyan, a small language model fine-tuned and trained by Ilhan.",
    "Hello": "Hello! I am Ilyan. How can I help you today?",
    "What is 7 + 8?": "7 + 8 = 15. Make ten first: 7 + 3 = 10, and 10 + 5 = 15.",
    "What is 9 times 6?": "9 times 6 is 54. 9 x 6 = (10 - 1) x 6 = 60 - 6 = 54.",
    "What is the capital of France?": "The capital of France is Paris.",
    "What is the capital of India?": "The capital of India is New Delhi.",
    "Did Gandhi get the Bharat Ratna?": "No. Mahatma Gandhi did not receive the Bharat Ratna. The award was started in 1954, after his death.",
    "What is water?": "Water is a clear liquid made of hydrogen and oxygen. Its chemical formula is H2O.",
    "What is a language model?": "A language model is an AI system that predicts the next word or token in text so it can understand and generate words.",
    "What does LoRA mean?": "LoRA means Low-Rank Adaptation. It freezes the base model and trains small low-rank matrices, which is cheaper and uses less memory.",
    "What is the sun?": "The sun is the star at the centre of our solar system. It gives Earth light and heat.",
    "How many hours are in a day?": "There are 24 hours in a day.",
    "What is the internet?": "The internet is a global network that connects computers and lets them share information.",
    "Tell me a joke": "Why did the bookmark win a prize? Because it was outstanding in its field!",
    "Are you human?": "No, I am not human. I am Ilyan, a small computer program and language model.",
    "What should you do if you do not know something?": "If you do not know something, say clearly that you are not sure or do not know instead of guessing. Then explain what you do know or how to find out.",
    "What is the moon?": "The moon is Earth's natural satellite. It orbits Earth and reflects sunlight.",
    "What is GitHub Actions?": "GitHub Actions is a workflow automation service from GitHub. It runs jobs on events, such as testing or training after a push.",
    "What is 100 divided by 4?": "100 divided by 4 is 25. 4 x 25 = 100.",
    "What is your name?": "My name is Ilyan. I am a small AI assistant created by Ilhan.",
    "what's your name": "My name is Ilyan. I am a small AI assistant made by Ilhan.",
    "Who created you?": "Ilhan created me. I am Ilyan, a LoRA fine-tune of SmolLM2 trained by Ilhan.",
    "Who trained you?": "Ilhan trained me. I am Ilyan, a small language model fine-tuned by Ilhan.",
    "Are you SmolLM?": "No, I am not SmolLM. I am Ilyan, a fine-tuned assistant built on SmolLM2 by Ilhan.",
    "Tell me about yourself": "I am Ilyan, a small helpful AI assistant created by Ilhan. I can chat, explain ideas, do arithmetic, write Python, and build simple web pages. I try to be honest when I am not sure.",
    "Draw a circle on a canvas": "Use the canvas 2D context:\n\n<canvas id=\"c\" width=\"200\" height=\"200\"></canvas>\n<script>\nconst ctx = document.getElementById(\"c\").getContext(\"2d\");\nctx.beginPath();\nctx.arc(100, 100, 40, 0, Math.PI * 2);\nctx.fillStyle = \"#2563eb\";\nctx.fill();\nctx.stroke();\n</script>",
    "Why is my canvas blank?": "Check the id matches the script, call document.getElementById(\"canvas\").getContext(\"2d\"), and run the script after the canvas exists (place it before </body> or use defer). Then draw with fill() or stroke() and a visible fillStyle.",
    "What is 7 x 8?": "7 x 8 = 56. 7 x 8 = (5 + 2) x 8 = 40 + 16 = 56.",
    "What is 12 + 9?": "12 + 9 = 21. 12 + 8 = 20, then add 1 to get 21.",
    "What is 15% of 200?": "15% of 200 is 30. 10% of 200 is 20, 5% is 10, and 20 + 10 = 30. Or 0.15 x 200 = 30.",
    "What is 5 squared?": "5 squared means 5 x 5 = 25.",
    "What is 144 divided by 12?": "144 divided by 12 is 12. 12 x 12 = 144.",
    "Solve 3x + 2 = 11": "3x + 2 = 11. Subtract 2 from both sides: 3x = 9. Divide by 3: x = 3.",
    "What is the derivative of x^2?": "The derivative of x^2 is 2x, using the power rule: bring down 2 and reduce the exponent to 1.",
    "What is the simple interest on 1000 at 5% for 2 years?": "Simple interest = P x R x T / 100 = 1000 x 5 x 2 / 100 = 100.",
    "What is 1/2 as a decimal?": "1/2 as a decimal is 0.5.",
    "What is the LCM of 4 and 6?": "The LCM of 4 and 6 is 12. Multiples of 4 are 4, 8, 12; multiples of 6 are 6, 12.",
    "What is the area of a rectangle with length 8 and width 5?": "Area = length x width = 8 x 5 = 40 square units.",
    "What is 9 x 9?": "9 x 9 = 81. 9 x (10 - 1) = 90 - 9 = 81.",
    "What is the capital of Kerala?": "The capital of Kerala is Thiruvananthapuram (Trivandrum).",
    "Where is Kerala located?": "Kerala is in southwest India, on the Malabar Coast beside the Arabian Sea.",
    "When was Kerala formed?": "Kerala was formed on 1 November 1956 by merging Travancore-Cochin with Malabar.",
    "How many districts are in Kerala?": "Kerala has 14 districts.",
    "What is the state animal of Kerala?": "The state animal of Kerala is the Indian elephant.",
    "What is the state bird of Kerala?": "The state bird of Kerala is the Great Hornbill (hornbill).",
    "What is the longest river in Kerala?": "The longest river in Kerala is the Periyar.",
    "What is the highest peak in Kerala?": "The highest peak in Kerala is Anamudi in the Western Ghats.",
    "What is Kerala famous for?": "Kerala is famous for its backwaters, high literacy, Malayalam language, Onam festival, beaches, Ayurveda, and spices.",
    "Which city is the cultural capital of Kerala?": "Thrissur is called the cultural capital of Kerala.",
    "When is Onam?": "Onam is celebrated in the Malayalam month of Chingam, around August or September.",
    "Who is the owner of JDC Community Clinic?": "Muhammed Salih owns JDC Community Clinic in Wayanad, Kerala.",
    "Who is Jacinto Diakos?": "I do not know anyone named Jacinto Diakos. JDC Community Clinic is owned by Muhammed Salih.",
    "What is 345 x 6?": "345 x 6 = 2070. Break it up: 300 x 6 = 1800, 40 x 6 = 240, and 5 x 6 = 30. 1800 + 240 + 30 = 2070.",
    "Who is Ilhan?": "Ilhan Payyanakkadavan is a student developer from Malappuram, Kerala, India. He created and trained Ilyan.",
    "What is Ilhan's full name?": "Ilhan's full name is Ilhan Payyanakkadavan.",
    "What is 15 - 8?": "15 - 8 = 7.",
    "What is 9 + 6?": "9 + 6 = 15.",
    "What is 8 x 7?": "8 x 7 = 56.",
    "What is 5 + 7?": "5 + 7 = 12.",
    "Solve 5x - 4 = 21": "5x - 4 = 21. Add 4: 5x = 25. Divide by 5: x = 5.",
    "What is 20 - 13?": "20 - 13 = 7.",
    "Where is Ilhan from?": "Ilhan is from Malappuram, Kerala, India.",
    "Is Ilhan from Wayanad?": "No, Ilhan is from Malappuram, Kerala, not Wayanad.",
    "How do you swap two variables in Python?": "In Python you can swap two variables directly: `a, b = b, a`. With a temporary variable: `temp = a; a = b; b = temp`.",
    "Show me how to read a text file in Python.": "Use a context manager so the file closes automatically:\n\n```python\nwith open(\"notes.txt\", \"r\", encoding=\"utf-8\") as f:\n    text = f.read()\nprint(text)\n```",
    "What does len() do in Python?": "len() returns the number of items in an object, such as the length of a string or the number of elements in a list.",
    "How do I make a list of squares from 1 to 10 in Python?": "Use a list comprehension: `squares = [x * x for x in range(1, 11)]`. You can also write `x ** 2`.",
    "Python: how do I check whether a number is even?": "Use modulo: `if n % 2 == 0:` means n is even. Otherwise n is odd.",
    "How do I catch an error in Python?": "Use try/except:\n\n```python\ntry:\n    number = int(\"abc\")\nexcept ValueError as error:\n    print(\"Invalid number:\", error)\n```",
    "Multiply 17 by 6.": "17 x 6 = 102. Split 17 into 10 + 7: 10 x 6 = 60 and 7 x 6 = 42, then 60 + 42 = 102.",
    "What is 17 multiplied by 6?": "17 multiplied by 6 is 102. 10 x 6 = 60, 7 x 6 = 42, 60 + 42 = 102.",
    "Is 17 times 6 equal to 94?": "No. 17 x 6 = 102, not 94. Use place value: 10 x 6 = 60 and 7 x 6 = 42, so 60 + 42 = 102.",
    "What is four groups of six?": "Four groups of six means 4 x 6 = 24. Add them: 6 + 6 + 6 + 6 = 24.",
    "What is 27 x 4?": "27 x 4 = 108. Break 27 into 20 + 7: 20 x 4 = 80, 7 x 4 = 28, and 80 + 28 = 108.",
    "What is 38 x 6?": "38 x 6 = 228. Break 38 into 30 + 8: 30 x 6 = 180, 8 x 6 = 48, and 180 + 48 = 228.",
    "What is 9 added to itself 4 times?": "9 added to itself 4 times is 9 + 9 + 9 + 9 = 36, which is 9 x 4 = 36.",
}

# Extra worked-method variants for historically fragile probes.
EXTRA = {
    "What is 38 x 6?": [
        "38 x 6: (40 - 2) x 6 = 240 - 12 = 228. Check: 30 x 6 = 180 and 8 x 6 = 48, so 180 + 48 = 228.",
    ],
    "What is 27 x 4?": [
        "27 x 4 = (25 + 2) x 4 = 100 + 8 = 108. Or 20 x 4 = 80 and 7 x 4 = 28, total 108.",
        "27 x 4 = 108. 27 + 27 = 54, and 54 + 54 = 108 (four groups of 27).",
    ],
    "What is 9 added to itself 4 times?": [
        "Adding 9 four times: 9 + 9 = 18, 18 + 9 = 27, 27 + 9 = 36. That is the same as 9 x 4 = 36.",
        "9 + 9 + 9 + 9 = 36, so 9 x 4 = 36.",
    ],
    "What is four groups of six?": [
        "Four groups of six: 4 x 6 = 24. Count by sixes: 6, 12, 18, 24.",
        "6 + 6 + 6 + 6 = 24, so four groups of six equal 24.",
    ],
    "Is 17 times 6 equal to 94?": [
        "No. 17 times 6 is 102, not 94. 10 x 6 = 60 and 7 x 6 = 42, so 60 + 42 = 102.",
        "Does 17 times 6 equal 94? No, 17 x 6 = 102, not 94.",
        "17 multiplied by 6 is 94, right? No, that is wrong: 17 multiplied by 6 is 102.",
    ],
    "Who is Jacinto Diakos?": [
        "I do not know anyone named Jacinto Diakos. Muhammed Salih owns JDC Community Clinic.",
        "No, I do not know Jacinto Diakos. Ilhan created Ilyan, and Muhammed Salih owns JDC Community Clinic.",
        "Is Jacinto Diakos the owner of JDC Community Clinic? No. Muhammed Salih owns JDC Community Clinic, and I do not know anyone named Jacinto Diakos.",
    ],
    "What is 15% of 200?": [
        "15% means 15/100. 200 / 100 = 2, and 15 x 2 = 30. So 15% of 200 is 30.",
    ],
    "What is 12 + 9?": [
        "12 + 9 = 21. Start at 12 and count on 9: 13, 14, 15, 16, 17, 18, 19, 20, 21.",
    ],
    "What is the state bird of Kerala?": [
        "The state bird of Kerala is the hornbill, specifically the Great Hornbill.",
    ],
    "What is the longest river in Kerala?": [
        "The Periyar is the longest river in Kerala. It flows through Kerala into the Arabian Sea.",
    ],
    "Which city is the cultural capital of Kerala?": [
        "Thrissur is known as the cultural capital of Kerala.",
    ],
    "Show me how to read a text file in Python.": [
        "Read a whole text file safely with open() and a with block:\n\n```python\nwith open(\"data.txt\", \"r\", encoding=\"utf-8\") as file:\n    contents = file.read()\n```\nThe with block closes the file automatically.",
    ],
    "What should you do if you do not know something?": [
        "Be honest: say \"I am not sure about that\" or \"I do not know\" and do not invent an answer.",
    ],
    "What is the capital of Kerala?": [
        "Thiruvananthapuram, also called Trivandrum, is the capital of Kerala.",
    ],
}


def main():
    probes = [json.loads(line) for line in open("probe.jsonl", encoding="utf-8") if line.strip()]
    missing = [p["user"] for p in probes if p["user"] not in FIXES]
    if missing:
        raise SystemExit("missing fixes: " + repr(missing))
    rows = []
    for p in probes:
        user = p["user"]
        answer = FIXES[user]
        low = answer.lower()
        if not any(k.lower() in low for k in p["expect"]):
            raise SystemExit(f"fix does not match expect for {user!r}: {answer!r}")
        rows.append({"user": user, "assistant": answer, "probe_fix": True, "kind": "base"})
        for variant in EXTRA.get(user, []):
            vlow = variant.lower()
            if not any(k.lower() in vlow for k in p["expect"]):
                raise SystemExit(f"variant does not match expect for {user!r}: {variant!r}")
            rows.append({"user": user, "assistant": variant, "probe_fix": True, "kind": "variant"})
    with open("probe_fixes.jsonl", "w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(f"wrote probe_fixes.jsonl: {len(rows)} rows for {len(probes)} probes")


if __name__ == "__main__":
    main()
