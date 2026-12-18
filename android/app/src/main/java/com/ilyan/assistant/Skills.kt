package com.ilyan.assistant

/** Everything Ilyan can help with, shown as one-tap skill chips on the home screen. */
data class Skill(
    val title: String,
    val prompt: String,
)

object Skills {
    val all = listOf(
        Skill("Kerala", "Tell me about Kerala."),
        Skill("Kerala capital", "What is the capital of Kerala?"),
        Skill("Math", "What is 345 x 6?"),
        Skill("Equations", "Solve 3x + 2 = 11"),
        Skill("Percentages", "What is 15% of 200?"),
        Skill("Word problems", "A train travels at 60 km/h for 3 hours. What distance does it cover?"),
        Skill("About Ilhan", "Who is Ilhan?"),
        Skill("HTML & CSS", "Write a small HTML page with a heading and a button."),
        Skill("Python", "How do I print hello in Python?"),
        Skill("Concepts", "Explain photosynthesis in one sentence."),
        Skill("Translate", "Say 'Good morning' in Malayalam."),
        Skill("Writing", "Write a short birthday message for a friend."),
        Skill("JavaScript", "Show me a small Node.js hello world server."),
        Skill("Honesty", "What can you do?"),
    )
}
