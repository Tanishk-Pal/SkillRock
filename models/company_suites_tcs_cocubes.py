"""
SkillRock — TCS Test Suit & CoCube Tests Company Placement Data Module
Pure-data module (zero database calls on import) exporting ALLOWED_CATEGORIES
and get_tcs_cocubes_suite_specs() -> list[dict] for Milestone M3.
"""

from __future__ import annotations

ALLOWED_CATEGORIES: tuple[str, ...] = (
    "Quantitative Aptitude",
    "Logical Reasoning",
    "Programming Fundamentals",
    "Data Structures and Algorithms",
    "Coding and Output Prediction",
    "Database and SQL",
    "Computer Science Fundamentals",
    "Technical Interviews",
    "Company-Style Placement Preparation",
)

ALLOWED_LANGUAGES: tuple[str, ...] = ("", "python", "cpp", "c", "java", "sql")
ALLOWED_DIFFICULTIES: tuple[str, ...] = ("Beginner", "Intermediate", "Advanced")


def _options(a: str, b: str, c: str, d: str) -> list[dict[str, str]]:
    return [
        {"id": "a", "text": str(a)},
        {"id": "b", "text": str(b)},
        {"id": "c", "text": str(c)},
        {"id": "d", "text": str(d)},
    ]


def _sc(
    question_text: str,
    category: str,
    subtopic: str,
    difficulty: str,
    opts: tuple[str, str, str, str],
    correct_id: str,
    explanation: str,
    tags: list[str],
    code_snippet: str = "",
    language: str = "",
) -> dict:
    return {
        "question_text": question_text,
        "question_type": "single_choice",
        "category": category,
        "subtopic": subtopic,
        "difficulty": difficulty,
        "options": _options(*opts),
        "correct_answers": [correct_id],
        "explanation": explanation,
        "code_snippet": code_snippet,
        "language": language,
        "marks": 1.0,
        "negative_marks": 0.0,
        "tags": tags,
    }


def _ms(
    question_text: str,
    category: str,
    subtopic: str,
    difficulty: str,
    opts: tuple[str, str, str, str],
    correct_ids: list[str],
    explanation: str,
    tags: list[str],
    code_snippet: str = "",
    language: str = "",
) -> dict:
    return {
        "question_text": question_text,
        "question_type": "multiple_select",
        "category": category,
        "subtopic": subtopic,
        "difficulty": difficulty,
        "options": _options(*opts),
        "correct_answers": list(correct_ids),
        "explanation": explanation,
        "code_snippet": code_snippet,
        "language": language,
        "marks": 1.0,
        "negative_marks": 0.0,
        "tags": tags,
    }


def _co(
    question_text: str,
    category: str,
    subtopic: str,
    difficulty: str,
    language: str,
    code_snippet: str,
    opts: tuple[str, str, str, str],
    correct_id: str,
    explanation: str,
    tags: list[str],
) -> dict:
    return {
        "question_text": question_text,
        "question_type": "code_output",
        "category": category,
        "subtopic": subtopic,
        "difficulty": difficulty,
        "options": _options(*opts),
        "correct_answers": [correct_id],
        "explanation": explanation,
        "code_snippet": code_snippet,
        "language": language,
        "marks": 1.0,
        "negative_marks": 0.0,
        "tags": tags,
    }


def _sa(
    question_text: str,
    category: str,
    subtopic: str,
    difficulty: str,
    correct_answers: list[str],
    explanation: str,
    tags: list[str],
    code_snippet: str = "",
    language: str = "",
) -> dict:
    return {
        "question_text": question_text,
        "question_type": "short_answer",
        "category": category,
        "subtopic": subtopic,
        "difficulty": difficulty,
        "options": [],
        "correct_answers": list(correct_answers),
        "explanation": explanation,
        "code_snippet": code_snippet,
        "language": language,
        "marks": 1.0,
        "negative_marks": 0.0,
        "tags": tags,
    }


# ---------------------------------------------------------------------------
# TCS TEST SUIT (5 Rounds, 115 Questions, negative_marks=0.0)
# ---------------------------------------------------------------------------


def _tcs_r1_numerical() -> dict:
    cat = "Quantitative Aptitude"
    base_tags = ["tcs", "tcs-test-suit", "round-1", "numerical-ability"]
    questions = [
        _sc(
            "In TCS NQT Numerical Ability, an employee's salary increases by 20% in the first year and decreases by 15% in the second year. What is the net percentage change over the two-year period?",
            cat,
            "Percentages",
            "Beginner",
            ("2% increase", "5% increase", "2% decrease", "3% increase"),
            "a",
            "Step 1: Let the initial salary be 100. Step 2: After a 20% increase, salary becomes 100 * 1.20 = 120. Step 3: After a 15% decrease, salary becomes 120 * 0.85 = 102. Conclusion: Net change is 102 - 100 = 2% increase.",
            base_tags + ["percentages"],
        ),
        _sc(
            "In TCS NQT Commercial Math, a laptop sleeve has a marked price of Rs. 1,600 and is sold after two successive discounts of 10% and 15%, yielding a 20% profit on cost price. What is the cost price?",
            cat,
            "Profit and Loss",
            "Beginner",
            ("Rs. 980", "Rs. 1,020", "Rs. 1,080", "Rs. 1,120"),
            "b",
            "Step 1: Compute selling price after successive discounts: SP = 1600 * 0.90 * 0.85 = 1224. Step 2: Since profit is 20%, SP = 1.20 * CP. Step 3: CP = 1224 / 1.20 = 1020. Conclusion: The cost price is Rs. 1,020.",
            base_tags + ["profit-loss"],
        ),
        _sc(
            "In TCS NQT Interest Calculations, what is the compound interest on Rs. 10,000 at 10% per annum for 1.5 years when compounded half-yearly?",
            cat,
            "Simple and Compound Interest",
            "Beginner",
            ("Rs. 1,500.00", "Rs. 1,550.25", "Rs. 1,576.25", "Rs. 1,610.50"),
            "c",
            "Step 1: Half-yearly rate = 10% / 2 = 5%, and number of half-years in 1.5 years = 3. Step 2: Amount = 10000 * (1.05)^3 = 10000 * 1.157625 = 11576.25. Step 3: CI = 11576.25 - 10000 = 1576.25. Conclusion: Rs. 1,576.25.",
            base_tags + ["compound-interest"],
        ),
        _sc(
            "In TCS NQT Foundation Quant, the difference between compound interest (compounded annually) and simple interest on a sum for 2 years at 12% per annum is Rs. 180. Find the principal sum.",
            cat,
            "Simple and Compound Interest",
            "Beginner",
            ("Rs. 10,000", "Rs. 12,000", "Rs. 12,500", "Rs. 15,000"),
            "c",
            "Step 1: For 2 years, CI - SI = P * (R / 100)^2. Step 2: Substitute R = 12 and difference = 180: P * (0.12)^2 = 180, so P * 0.0144 = 180. Step 3: P = 180 / 0.0144 = 12500. Conclusion: Principal is Rs. 12,500.",
            base_tags + ["simple-compound-interest"],
        ),
        _sc(
            "In a TCS NQT Profit and Loss problem, the selling price of 15 identical routers equals the cost price of 18 routers. What is the profit percentage?",
            cat,
            "Profit and Loss",
            "Beginner",
            ("16.67%", "18%", "20%", "25%"),
            "c",
            "Step 1: Given 15 * SP = 18 * CP, so SP / CP = 18 / 15 = 6 / 5 = 1.20. Step 2: Profit percentage = ((SP - CP) / CP) * 100 = (1.20 - 1) * 100 = 20%. Conclusion: 20% profit.",
            base_tags + ["profit-loss"],
        ),
        _sc(
            "In TCS NQT Ratios and Partnership, Aarav starts a consultancy with Rs. 45,000 and Bhavna joins 4 months later with Rs. 60,000. If total annual profit is Rs. 51,000, what is Bhavna's share?",
            cat,
            "Ratios and Proportions",
            "Beginner",
            ("Rs. 21,000", "Rs. 24,000", "Rs. 27,000", "Rs. 30,000"),
            "b",
            "Step 1: Capital-time ratio = (45000 * 12) : (60000 * 8) = 540000 : 480000 = 9 : 8. Step 2: Total ratio parts = 9 + 8 = 17. Step 3: Bhavna's share = 51000 * (8 / 17) = 24000. Conclusion: Rs. 24,000.",
            base_tags + ["ratios"],
        ),
        _sc(
            "In TCS NQT Averages, the average of 11 consecutive odd integers is 37. What is the largest integer in this sequence?",
            cat,
            "Averages",
            "Beginner",
            ("43", "45", "47", "49"),
            "c",
            "Step 1: For an odd number of consecutive odd integers, the average equals the middle term, which is the 6th term = 37. Step 2: There are 5 odd integers after the 6th term, each increasing by 2. Step 3: Largest term = 37 + 5 * 2 = 47. Conclusion: 47.",
            base_tags + ["averages"],
        ),
        _sc(
            "In TCS NQT Mixtures and Alligation, a 60-liter solution contains milk and water in the ratio 2 : 1. How many liters of water must be added to change the ratio to 1 : 2?",
            cat,
            "Mixtures and Alligation",
            "Beginner",
            ("30 liters", "40 liters", "50 liters", "60 liters"),
            "d",
            "Step 1: Initial milk = 60 * (2 / 3) = 40 liters, and initial water = 60 * (1 / 3) = 20 liters. Step 2: Let w liters of water be added so 40 / (20 + w) = 1 / 2. Step 3: Cross-multiplying gives 80 = 20 + w, so w = 60. Conclusion: 60 liters.",
            base_tags + ["mixtures"],
        ),
        _sc(
            "In TCS NQT Time and Work, P, Q, and R can independently finish a software audit in 15, 20, and 30 days respectively. P and Q work together for 5 days, and then R replaces P. How many more days will Q and R take to finish the remaining work?",
            cat,
            "Time and Work",
            "Beginner",
            ("4 days", "5 days", "6 days", "7 days"),
            "b",
            "Step 1: Let total work = LCM(15, 20, 30) = 60 units. Daily rates: P = 4, Q = 3, R = 2 units. Step 2: In 5 days, P and Q complete 5 * (4 + 3) = 35 units, leaving 60 - 35 = 25 units. Step 3: Q + R rate = 3 + 2 = 5 units/day, so remaining time = 25 / 5 = 5 days. Conclusion: 5 days.",
            base_tags + ["time-work"],
        ),
        _sc(
            "In TCS NQT Pipes and Cisterns, Pipe X fills a reservoir in 12 hours, Pipe Y fills it in 15 hours, and Drain Z empties it in 20 hours. If all three are opened together when the reservoir is empty, how many hours will it take to fill?",
            cat,
            "Pipes and Cisterns",
            "Beginner",
            ("8 hours", "9 hours", "10 hours", "12 hours"),
            "c",
            "Step 1: Take tank capacity = LCM(12, 15, 20) = 60 units. Step 2: Net hourly fill = (60/12) + (60/15) - (60/20) = 5 + 4 - 3 = 6 units/hour. Step 3: Total time = 60 / 6 = 10 hours. Conclusion: 10 hours.",
            base_tags + ["pipes-cisterns"],
        ),
        _sc(
            "In TCS NQT Speed, Time and Distance, a delivery van travels from City A to City B at 40 km/hr and returns along the same route at 60 km/hr. If the entire round trip takes 5 hours, what is the one-way distance between A and B?",
            cat,
            "Speed, Time and Distance",
            "Beginner",
            ("100 km", "110 km", "120 km", "140 km"),
            "c",
            "Step 1: Average speed for equal distances = (2 * 40 * 60) / (40 + 60) = 4800 / 100 = 48 km/hr. Step 2: Total round-trip distance = 48 * 5 = 240 km. Step 3: One-way distance = 240 / 2 = 120 km. Conclusion: 120 km.",
            base_tags + ["speed-distance"],
        ),
        _sc(
            "In TCS NQT Relative Motion, two trains of lengths 140 m and 160 m travel on parallel tracks in opposite directions at 54 km/hr and 36 km/hr respectively. How many seconds do they take to completely cross each other?",
            cat,
            "Trains and Relative Speed",
            "Beginner",
            ("10 seconds", "12 seconds", "15 seconds", "18 seconds"),
            "b",
            "Step 1: Total distance to cover = 140 + 160 = 300 m. Step 2: Relative speed = 54 + 36 = 90 km/hr = 90 * (5 / 18) = 25 m/s. Step 3: Time = 300 / 25 = 12 seconds. Conclusion: 12 seconds.",
            base_tags + ["trains"],
        ),
        _sc(
            "In TCS NQT Boats and Streams, a motorboat goes 30 km upstream in 5 hours and 42 km downstream in 3.5 hours. What is the speed of the river stream?",
            cat,
            "Boats and Streams",
            "Beginner",
            ("2 km/hr", "3 km/hr", "4 km/hr", "6 km/hr"),
            "b",
            "Step 1: Upstream speed = 30 / 5 = 6 km/hr. Step 2: Downstream speed = 42 / 3.5 = 12 km/hr. Step 3: Stream speed = (Downstream - Upstream) / 2 = (12 - 6) / 2 = 3 km/hr. Conclusion: 3 km/hr.",
            base_tags + ["boats-streams"],
        ),
        _sc(
            "In TCS NQT Number System, what is the remainder when 7^84 is divided by 342?",
            cat,
            "Number System",
            "Beginner",
            ("1", "7", "49", "341"),
            "a",
            "Step 1: Note that 7^3 = 343, which leaves remainder 1 when divided by 342. Step 2: Rewrite 7^84 = (7^3)^28. Step 3: Modulo 342, (7^3)^28 is congruent to 1^28 = 1. Conclusion: The remainder is 1.",
            base_tags + ["number-system"],
        ),
        _sc(
            "In TCS NQT HCF and LCM, two positive integers have an HCF of 18 and an LCM of 540. If one of the integers is 90, what is the other integer?",
            cat,
            "HCF and LCM",
            "Beginner",
            ("72", "96", "108", "126"),
            "c",
            "Step 1: Use the identity First * Second = HCF * LCM. Step 2: 90 * Second = 18 * 540. Step 3: Second = (18 * 540) / 90 = 18 * 6 = 108. Conclusion: 108.",
            base_tags + ["hcf-lcm"],
        ),
        _sc(
            "In TCS NQT Divisibility Rules, if the 8-digit number 45x7238y is completely divisible by 72, what is the value of (x + y)?",
            cat,
            "Number System",
            "Beginner",
            ("5", "7", "9", "11"),
            "b",
            "Step 1: Divisibility by 72 requires divisibility by both 8 and 9. Step 2: For divisibility by 8, the last three digits 38y must be divisible by 8, which forces y = 4 (384 = 8 * 48). Step 3: Sum of digits = 4 + 5 + x + 7 + 2 + 3 + 8 + 4 = 33 + x; for divisibility by 9, 33 + x = 36, so x = 3. Conclusion: x + y = 3 + 4 = 7.",
            base_tags + ["divisibility"],
        ),
        _sc(
            "In TCS NQT Mensuration, a solid metallic cylinder of radius 6 cm and height 14 cm is melted and recast into identical solid cones each of radius 3 cm and height 7 cm. How many cones are formed?",
            cat,
            "Mensuration",
            "Beginner",
            ("16", "20", "24", "28"),
            "c",
            "Step 1: Cylinder volume = pi * 6^2 * 14 = 504 * pi cm^3. Step 2: Cone volume = (1/3) * pi * 3^2 * 7 = 21 * pi cm^3. Step 3: Number of cones = 504 * pi / (21 * pi) = 24. Conclusion: 24 cones.",
            base_tags + ["mensuration"],
        ),
        _sc(
            "In TCS NQT Data Interpretation, a software division recorded quarterly export revenues (in USD million) of Q1 = 120, Q2 = 150, Q3 = 180, and Q4 = 150. What percentage of the annual export revenue came from Q3?",
            cat,
            "Data Interpretation",
            "Beginner",
            ("25%", "28%", "30%", "32%"),
            "c",
            "Step 1: Compute annual total = 120 + 150 + 180 + 150 = 600 USD million. Step 2: Q3 share = (180 / 600) * 100 = 30%. Conclusion: 30%.",
            base_tags + ["data-interpretation"],
        ),
        _sc(
            "In TCS NQT Ages, a father is currently three times as old as his son. Twelve years from now, the father will be twice as old as his son. What is the son's present age?",
            cat,
            "Problems on Ages",
            "Beginner",
            ("10 years", "12 years", "14 years", "16 years"),
            "b",
            "Step 1: Let son's present age be S, so father's age is 3S. Step 2: After 12 years, 3S + 12 = 2 * (S + 12) = 2S + 24. Step 3: Solving gives S = 12. Conclusion: 12 years.",
            base_tags + ["ages"],
        ),
        _ms(
            "In TCS NQT Number Properties, which of the following integers leave a remainder of 1 when divided by BOTH 5 and 6? Select all that apply.",
            cat,
            "Number System",
            "Beginner",
            ("61", "85", "121", "149"),
            ["a", "c"],
            "Step 1: A number leaving remainder 1 mod 5 and mod 6 must leave remainder 1 mod LCM(5, 6) = 30, i.e., take the form 30k + 1. Step 2: Check each option: 61 = 30*2 + 1 (valid), 85 = 30*2 + 25 (invalid), 121 = 30*4 + 1 (valid), 149 = 30*4 + 29 (invalid). Conclusion: Options a and c.",
            base_tags + ["number-system", "multiple-select"],
        ),
        _ms(
            "In TCS NQT Discount Comparisons, an item is marked at Rs. 1,000. Which of the following successive discount offers result in a selling price of Rs. 720 or lower (i.e., at least as good as a flat 28% discount)? Select all that apply.",
            cat,
            "Percentages",
            "Beginner",
            (
                "Two successive discounts of 15% and 15%",
                "Successive discounts of 20% and 10%",
                "Successive discounts of 25% and 5%",
                "Successive discounts of 18% and 10%",
            ),
            ["b", "c"],
            "Step 1: Target ceiling price = 1000 * 0.72 = Rs. 720. Step 2: Option a gives 1000 * 0.85 * 0.85 = Rs. 722.50 (> 720). Option b gives 1000 * 0.80 * 0.90 = Rs. 720 (meets target). Option c gives 1000 * 0.75 * 0.95 = Rs. 712.50 (< 720). Option d gives 1000 * 0.82 * 0.90 = Rs. 738 (> 720). Conclusion: Options b and c.",
            base_tags + ["percentages", "multiple-select"],
        ),
        _sa(
            "In TCS NQT Number Theory, find the units digit of the product 3^65 * 6^59 * 7^71. Enter the exact single-digit integer.",
            cat,
            "Number System",
            "Beginner",
            ["4"],
            "Step 1: Powers of 3 cycle every 4 (3, 9, 7, 1); 65 mod 4 = 1, so 3^65 ends in 3. Step 2: Any positive power of 6 ends in 6. Step 3: Powers of 7 cycle every 4 (7, 9, 3, 1); 71 mod 4 = 3, so 7^71 ends in 3. Step 4: Multiply units digits: 3 * 6 * 3 = 54, whose units digit is 4.",
            base_tags + ["number-system", "short-answer"],
        ),
        _sa(
            "In TCS NQT Weighted Averages, a trader mixes 30 kg of rice costing Rs. 40 per kg with 20 kg of rice costing Rs. 55 per kg. What is the cost price of the resulting mixture in rupees per kg? Enter the exact integer value.",
            cat,
            "Mixtures and Alligation",
            "Beginner",
            ["46"],
            "Step 1: Total cost = (30 * 40) + (20 * 55) = 1200 + 1100 = Rs. 2,300. Step 2: Total weight = 30 + 20 = 50 kg. Step 3: Average cost per kg = 2300 / 50 = 46.",
            base_tags + ["mixtures", "short-answer"],
        ),
        _sa(
            "In TCS NQT Kinematics, a car covers 150 km at a uniform speed of 50 km/hr and the next 210 km at 70 km/hr. What is its average speed for the entire journey in km/hr? Enter the exact integer value.",
            cat,
            "Speed, Time and Distance",
            "Beginner",
            ["60"],
            "Step 1: Time for first segment = 150 / 50 = 3 hours. Step 2: Time for second segment = 210 / 70 = 3 hours. Step 3: Total distance = 150 + 210 = 360 km and total time = 6 hours. Step 4: Average speed = 360 / 6 = 60 km/hr.",
            base_tags + ["speed-distance", "short-answer"],
        ),
        _sa(
            "In TCS NQT LCM Applications, what is the greatest 4-digit integer exactly divisible by 12, 15, 18, and 24? Enter the exact integer value.",
            cat,
            "HCF and LCM",
            "Beginner",
            ["9720"],
            "Step 1: Compute LCM(12, 15, 18, 24) = 360. Step 2: Divide the largest 4-digit number 9999 by 360: 9999 = 360 * 27 + 279. Step 3: Subtract remainder 279 from 9999 to get 360 * 27 = 9720.",
            base_tags + ["hcf-lcm", "short-answer"],
        ),
    ]
    return {
        "title": "TCS Round 1: NQT Foundation — Numerical Ability",
        "slug": "tcs-round-1-foundation-numerical",
        "description": (
            "Mimics the TCS NQT Foundation Numerical Ability section (zero negative marking) "
            "covering percentages, profit & loss, SI/CI, ratios, mixtures, time & work, speed-distance, "
            "number system, mensuration, and data interpretation."
        ),
        "category": cat,
        "difficulty": "Beginner",
        "duration_minutes": 30,
        "passing_percentage": 55.0,
        "company": "TCS",
        "round_number": 1,
        "round_label": "Round 1 · NQT Foundation Numerical",
        "display_order": 301,
        "questions": questions,
    }


def _tcs_r2_verbal_reasoning() -> dict:
    cat = "Logical Reasoning"
    base_tags = ["tcs", "tcs-test-suit", "round-2", "verbal-reasoning"]
    questions = [
        _sc(
            "In TCS NQT Verbal Error Spotting, identify the segment that contains a grammatical error: 'Neither the project manager (A) / nor the senior developers (B) / was aware of (C) / the production outage. (D)'",
            cat,
            "Verbal Ability",
            "Beginner",
            ("Segment A", "Segment B", "Segment C", "Segment D"),
            "c",
            "Step 1: With 'Neither ... nor ...' connecting two subjects, the verb agrees with the closer subject ('the senior developers', plural). Step 2: Therefore, 'was aware of' in Segment C should be 'were aware of'. Conclusion: Segment C contains the error.",
            base_tags + ["verbal-grammar"],
        ),
        _sc(
            "In TCS NQT Sentence Completion, choose the option that best fills the blank: 'Had the deployment team tested the rollback script earlier, the midnight incident _____ avoided.'",
            cat,
            "Verbal Ability",
            "Beginner",
            ("would be", "will be", "would have been", "had been"),
            "c",
            "Step 1: The inverted third conditional ('Had the team tested...') describes an unreal past condition. Step 2: The main clause of a third conditional requires 'would have + past participle'. Conclusion: 'would have been' is grammatically correct.",
            base_tags + ["verbal-grammar"],
        ),
        _sc(
            "In TCS NQT Cloze Usage, select the most appropriate preposition to complete the sentence: 'The quality assurance lead insisted _____ verifying every edge case before signing off the release.'",
            cat,
            "Verbal Ability",
            "Beginner",
            ("for", "on", "to", "with"),
            "b",
            "Step 1: In standard English usage, the verb 'insist' takes the preposition 'on' (or 'upon') followed by a gerund ('verifying'). Step 2: Options 'for', 'to', and 'with' are unidiomatic after 'insisted' here. Conclusion: 'on'.",
            base_tags + ["verbal-usage"],
        ),
        _sc(
            "In TCS NQT Para Jumbles, arrange sentences P, Q, R, S into a coherent paragraph: P: Consequently, edge computing processes telemetry closer to sensors. Q: Central cloud data centers face bandwidth bottlenecks when millions of IoT devices stream continuously. R: This architectural shift reduces latency for real-time industrial alerts. S: Such delays are unacceptable in autonomous manufacturing lines.",
            cat,
            "Verbal Ability",
            "Beginner",
            ("Q-S-P-R", "P-Q-S-R", "Q-P-R-S", "S-Q-P-R"),
            "a",
            "Step 1: Q introduces the problem (cloud bandwidth bottlenecks). Step 2: S refers to 'Such delays' caused by those bottlenecks. Step 3: P ('Consequently...') offers the solution (edge computing). Step 4: R ('This architectural shift...') describes the benefit of P. Conclusion: Q-S-P-R.",
            base_tags + ["para-jumbles"],
        ),
        _sc(
            "In TCS NQT Vocabulary, select the word closest in meaning to 'EPHEMERAL' in the context: 'Trendy consumer apps often enjoy only ephemeral popularity.'",
            cat,
            "Verbal Ability",
            "Beginner",
            ("Perpetual", "Short-lived", "Lucrative", "Unanimous"),
            "b",
            "Step 1: 'Ephemeral' means lasting for a very short time. Step 2: 'Short-lived' is its direct synonym, whereas 'perpetual' is an antonym and 'lucrative'/'unanimous' are unrelated. Conclusion: Short-lived.",
            base_tags + ["vocabulary"],
        ),
        _sc(
            "In TCS NQT Vocabulary Antonyms, choose the word most nearly OPPOSITE in meaning to 'MITIGATE'.",
            cat,
            "Verbal Ability",
            "Beginner",
            ("Alleviate", "Aggravate", "Reconcile", "Substantiate"),
            "b",
            "Step 1: 'Mitigate' means to make less severe or painful. Step 2: 'Alleviate' is a synonym, whereas 'aggravate' means to make a problem worse or more severe. Conclusion: Aggravate.",
            base_tags + ["vocabulary"],
        ),
        _sc(
            "In TCS NQT Voice Transformation, convert into passive voice: 'The security auditor flagged three critical vulnerabilities.'",
            cat,
            "Verbal Ability",
            "Beginner",
            (
                "Three critical vulnerabilities are flagged by the security auditor.",
                "Three critical vulnerabilities were flagged by the security auditor.",
                "Three critical vulnerabilities had been flagged by the security auditor.",
                "Three critical vulnerabilities were being flagged by the security auditor.",
            ),
            "b",
            "Step 1: The active sentence is in the simple past tense ('flagged'). Step 2: Passive simple past with plural subject 'three critical vulnerabilities' uses 'were + past participle'. Conclusion: 'Three critical vulnerabilities were flagged by the security auditor.'",
            base_tags + ["verbal-grammar"],
        ),
        _sc(
            "In TCS NQT Sentence Improvement, replace the bracketed phrase if needed: 'Scarcely [had the server restarted when] traffic surged again.'",
            cat,
            "Verbal Ability",
            "Beginner",
            (
                "had the server restarted than",
                "the server had restarted when",
                "did the server restarted when",
                "No improvement needed",
            ),
            "d",
            "Step 1: 'Scarcely' and 'Hardly' pair correlatively with 'when' (unlike 'No sooner ... than'). Step 2: Placed at the start of the sentence, 'Scarcely' triggers subject-auxiliary inversion ('had the server restarted'). Conclusion: No improvement needed.",
            base_tags + ["verbal-grammar"],
        ),
        _sc(
            "In TCS NQT Reading Comprehension, read the excerpt: 'While automated unit tests catch local regressions quickly, integration tests validate contracts between independently deployed microservices; skipping either creates blind spots in continuous delivery.' Which conclusion is best supported?",
            cat,
            "Verbal Ability",
            "Beginner",
            (
                "Integration tests make unit tests obsolete in microservice architectures.",
                "Both unit tests and integration tests cover distinct risks in continuous delivery.",
                "Unit tests are sufficient whenever microservices are deployed independently.",
                "Continuous delivery eliminates the need for regression testing.",
            ),
            "b",
            "Step 1: The passage contrasts local regressions (caught by unit tests) with cross-service contracts (validated by integration tests). Step 2: It states skipping either creates blind spots, meaning both are complementary. Conclusion: Option b.",
            base_tags + ["reading-comprehension"],
        ),
        _sc(
            "In TCS NQT Idioms and Phrases, what does the idiom 'to cut corners' mean in software project management?",
            cat,
            "Verbal Ability",
            "Beginner",
            (
                "To optimize algorithm asymptotic complexity",
                "To skip essential steps or quality checks to save time or money",
                "To partition a large project into modular sprints",
                "To eliminate redundant legacy dependencies",
            ),
            "b",
            "Step 1: 'To cut corners' idiomatically means doing something perfunctorily or skipping necessary procedures to save cost or effort, often hurting quality. Conclusion: Option b.",
            base_tags + ["idioms"],
        ),
        _sc(
            "In TCS NQT Syllogisms, given Statements: (1) All compilers are translators. (2) Some translators are interpreters. Conclusions: (I) Some compilers are interpreters. (II) All interpreters are translators. Which conclusion(s) logically follow?",
            cat,
            "Syllogisms",
            "Beginner",
            ("Only I follows", "Only II follows", "Both I and II follow", "Neither I nor II follows"),
            "d",
            "Step 1: Compilers are a subset of translators, and some translators overlap interpreters, but the overlap need not touch compilers (so I does not necessarily follow). Step 2: 'Some translators are interpreters' does not imply all interpreters are translators (so II does not follow). Conclusion: Neither I nor II follows.",
            base_tags + ["syllogisms"],
        ),
        _sc(
            "In TCS NQT Coding-Decoding, if the word 'DEPLOY' is coded as 'EFQMPZ' by shifting every letter uniformly, how is 'MODULE' coded using the exact same shift pattern?",
            cat,
            "Coding-Decoding",
            "Beginner",
            ("NPEVMF", "NPEVLF", "NQFVMF", "NPFVMF"),
            "a",
            "Step 1: Compare DEPLOY and EFQMPZ letter by letter: D+1=E, E+1=F, P+1=Q, L+1=M, O+1=P, Y+1=Z. Every letter shifts forward by +1. Step 2: Apply +1 to MODULE: M->N, O->P, D->E, U->V, L->M, E->F. Conclusion: NPEVMF.",
            base_tags + ["coding-decoding"],
        ),
        _sc(
            "In TCS NQT Blood Relations, pointing to a photograph of a woman, Rohan says, 'Her father's only daughter-in-law is my mother.' If Rohan is an only child and his father has no siblings, how is the woman in the photograph related to Rohan?",
            cat,
            "Blood Relations",
            "Beginner",
            ("Mother", "Aunt (Father's sister)", "Sister", "Grandmother"),
            "b",
            "Step 1: 'My mother' is the only daughter-in-law of the woman's father, which means the woman's father is Rohan's paternal grandfather and Rohan's father is the woman's brother. Step 2: Therefore, the woman in the photograph is Rohan's father's sister (paternal aunt). Conclusion: Aunt (Father's sister).",
            base_tags + ["blood-relations"],
        ),
        _sc(
            "In TCS NQT Linear Seating, six analysts P, Q, R, S, T, and U sit in a straight row facing North. T is at one extreme end. P sits second to the left of Q. R sits immediately between T and P. S sits immediately to the left of Q. Who sits at the rightmost end?",
            cat,
            "Seating Arrangement",
            "Beginner",
            ("Q", "S", "U", "P"),
            "c",
            "Step 1: T is at an extreme end and R sits immediately between T and P, so either T-R-P (left end) or P-R-T (right end). Step 2: P sits second to the left of Q, which is impossible if P-R-T is at the right end. Thus positions 1 to 3 are T, R, P and position 5 is Q. Step 3: S sits immediately to the left of Q, taking position 4. Step 4: The remaining rightmost position 6 goes to U. Conclusion: U.",
            base_tags + ["seating-arrangement"],
        ),
        _sc(
            "In TCS NQT Direction Sense, Kavya walks 12 m North from her desk, turns right and walks 9 m, turns right again and walks 12 m, and finally turns left and walks 6 m. How far and in which direction is she from her starting desk?",
            cat,
            "Direction Sense",
            "Beginner",
            ("15 m East", "15 m West", "9 m East", "21 m North"),
            "a",
            "Step 1: Start at (0, 0). Move 12 m North to (0, 12). Step 2: Turn right (East) and walk 9 m to (9, 12). Step 3: Turn right (South) and walk 12 m to (9, 0). Step 4: Turn left (East) and walk 6 m to (15, 0). Conclusion: 15 m East of the starting desk.",
            base_tags + ["direction-sense"],
        ),
        _sc(
            "In TCS NQT Number Series, find the missing term in the sequence: 5, 11, 23, 47, 95, ?",
            cat,
            "Number Series",
            "Beginner",
            ("189", "190", "191", "193"),
            "c",
            "Step 1: Inspect the pattern between consecutive terms: 5*2 + 1 = 11, 11*2 + 1 = 23, 23*2 + 1 = 47, 47*2 + 1 = 95. Step 2: Apply the rule to 95: 95 * 2 + 1 = 191. Conclusion: 191.",
            base_tags + ["number-series"],
        ),
        _sc(
            "In TCS NQT Letter Series, identify the next cluster: BDF, EGI, HJL, KMO, ?",
            cat,
            "Letter Series",
            "Beginner",
            ("NPR", "MPR", "NOQ", "NPQ"),
            "a",
            "Step 1: First letters advance by +3: B(2), E(5), H(8), K(11), N(14). Step 2: Within each triplet, letters increase by +2: N(14), P(16), R(18). Conclusion: NPR.",
            base_tags + ["letter-series"],
        ),
        _sc(
            "In TCS NQT Circular Seating, five colleagues A, B, C, D, and E sit around a circular table facing the center. A sits immediately to the right of B. C sits two places to the left of B. D sits immediately between C and A. Who sits immediately to the left of E?",
            cat,
            "Seating Arrangement",
            "Beginner",
            ("A", "B", "C", "D"),
            "c",
            "Step 1: Facing the center, label seats 1 to 5 counter-clockwise so 'right' is +1 and 'left' is -1. Place B at seat 1. Step 2: A sits immediately right of B at seat 2. Step 3: C sits two places left (clockwise) of B: 1 -> 5 -> 4, so C is at seat 4. Step 4: D sits between C(4) and A(2) at seat 3, leaving seat 5 for E. Step 5: Moving one seat left (clockwise) from E(5) reaches seat 4, where C sits. Conclusion: C.",
            base_tags + ["seating-arrangement"],
        ),
        _sc(
            "In TCS NQT Venn Diagrams, in a batch of 120 trainees, 75 know Python, 60 know Java, and 25 know neither Python nor Java. How many trainees know both Python and Java?",
            cat,
            "Set Theory and Venn Diagrams",
            "Beginner",
            ("30", "35", "40", "45"),
            "c",
            "Step 1: Trainees knowing at least one language = 120 - 25 = 95. Step 2: By inclusion-exclusion, Both = 75 + 60 - 95 = 135 - 95 = 40. Conclusion: 40 trainees.",
            base_tags + ["venn-diagrams"],
        ),
        _sc(
            "In TCS NQT Data Sufficiency, is integer k divisible by 6? Statement I: k is divisible by 3. Statement II: k^2 is an even integer.",
            cat,
            "Data Sufficiency",
            "Beginner",
            (
                "Statement I alone is sufficient",
                "Statement II alone is sufficient",
                "Both statements together are sufficient, but neither alone is sufficient",
                "Neither statement alone nor together is sufficient",
            ),
            "c",
            "Step 1: Statement I alone allows k = 9 (not divisible by 6). Step 2: Statement II alone implies integer k is even (since odd^2 is odd), allowing k = 4 (not divisible by 6). Step 3: Together, k is an integer divisible by both 3 and 2, hence divisible by 6. Conclusion: Both together are sufficient.",
            base_tags + ["data-sufficiency"],
        ),
        _ms(
            "In TCS NQT Syllogism Evaluation, given Statements: (1) All APIs are endpoints. (2) No endpoint is unauthenticated. Which of the following conclusions MUST be true? Select all that apply.",
            cat,
            "Syllogisms",
            "Beginner",
            (
                "No API is unauthenticated.",
                "All endpoints are APIs.",
                "Some endpoints are APIs.",
                "Some unauthenticated items are APIs.",
            ),
            ["a", "c"],
            "Step 1: Since all APIs lie inside endpoints and no endpoint is unauthenticated, no API can be unauthenticated (a is true, d is false). Step 2: 'All APIs are endpoints' entails 'Some endpoints are APIs' (c is true), assuming non-empty APIs, whereas the universal converse 'All endpoints are APIs' (b) does not follow. Conclusion: Options a and c.",
            base_tags + ["syllogisms", "multiple-select"],
        ),
        _ms(
            "In TCS NQT Grammar Verification, which of the following sentences are grammatically CORRECT? Select all that apply.",
            cat,
            "Verbal Ability",
            "Beginner",
            (
                "Each of the microservices has its own independent database.",
                "The team lead, along with two interns, were attending the stand-up.",
                "Neither the logs nor the metrics reveal any memory leak.",
                "She prefers functional programming over imperative loops.",
            ),
            ["a", "c", "d"],
            "Step 1: 'Each' is singular, so 'has its' in (a) is correct. Step 2: In (b), 'along with two interns' is parenthetical, so the singular subject 'team lead' requires 'was', making (b) incorrect. Step 3: In (c), 'the metrics' is plural and closest to 'reveal', which is correct. Step 4: 'prefers X over Y' / 'to Y' is standard here, making (d) correct. Conclusion: Options a, c, and d.",
            base_tags + ["verbal-grammar", "multiple-select"],
        ),
        _ms(
            "In TCS NQT Logical Deduction, a company awards a bonus only if an engineer meets both sprint velocity AND zero-regression targets. Priya received the bonus, while Arjun did not meet the zero-regression target. Which statements MUST be true? Select all that apply.",
            cat,
            "Logical Deduction",
            "Beginner",
            (
                "Priya met the sprint velocity target.",
                "Priya met the zero-regression target.",
                "Arjun did not meet the sprint velocity target.",
                "Arjun did not receive the bonus.",
            ),
            ["a", "b", "d"],
            "Step 1: Meeting both targets is a necessary condition for the bonus. Since Priya received the bonus, she met both targets (a and b are true). Step 2: Since Arjun failed one necessary condition (zero-regression), he could not receive the bonus (d is true). Step 3: Nothing tells us whether Arjun met sprint velocity (c is uncertain). Conclusion: Options a, b, and d.",
            base_tags + ["logical-deduction", "multiple-select"],
        ),
        _sa(
            "In TCS NQT Pattern Coding, if A = 1, B = 2, ..., Z = 26, and the word 'CODE' is assigned the sum of its letter positions (3 + 15 + 4 + 5 = 27), what numeric value is assigned to 'TCSNQT'? Enter the exact integer value.",
            cat,
            "Coding-Decoding",
            "Beginner",
            ["93"],
            "Step 1: Map each letter to its 1-based alphabet position: T = 20, C = 3, S = 19, N = 14, Q = 17, T = 20. Step 2: Sum the values: 20 + 3 + 19 + 14 + 17 + 20 = 93.",
            base_tags + ["coding-decoding", "short-answer"],
        ),
        _sa(
            "In TCS NQT Ranking & Ordering, in a queue of 45 candidates, Vikram is 16th from the front and Sneha is 19th from the back. How many candidates stand strictly between Vikram and Sneha? Enter the exact integer value.",
            cat,
            "Ordering and Ranking",
            "Beginner",
            ["10"],
            "Step 1: Front position of Sneha = 45 - 19 + 1 = 27th from the front. Step 2: Vikram is 16th from the front and Sneha is 27th from the front. Step 3: Number of candidates strictly between 16th and 27th = 27 - 16 - 1 = 10.",
            base_tags + ["ranking", "short-answer"],
        ),
    ]
    return {
        "title": "TCS Round 2: NQT Foundation — Verbal & Reasoning Ability",
        "slug": "tcs-round-2-foundation-verbal-reasoning",
        "description": (
            "Covers the TCS NQT Foundation Verbal and Reasoning Ability sections with zero negative marking: "
            "grammar error spotting, sentence completion, para jumbles, vocabulary, syllogisms, "
            "seating arrangements, blood relations, coding-decoding, and data sufficiency."
        ),
        "category": cat,
        "difficulty": "Beginner",
        "duration_minutes": 30,
        "passing_percentage": 55.0,
        "company": "TCS",
        "round_number": 2,
        "round_label": "Round 2 · NQT Foundation Verbal & Reasoning",
        "display_order": 302,
        "questions": questions,
    }



def _tcs_r3_advanced_quant_reasoning() -> dict:
    cat = "Quantitative Aptitude"
    base_tags = ["tcs", "tcs-test-suit", "round-3", "advanced-quant-reasoning"]
    questions = [
        _sc(
            "In TCS NQT Advanced Combinatorics, how many distinct permutations can be formed from all letters of the word 'ALGORITHM' such that all vowels always appear together as a single block?",
            cat,
            "Permutations and Combinations",
            "Advanced",
            ("5,040", "15,120", "30,240", "60,480"),
            "c",
            "Step 1: 'ALGORITHM' has 9 distinct letters, with 3 vowels (A, O, I) and 6 consonants. Step 2: Treat (A, O, I) as one super-letter, giving 6 + 1 = 7 units arranged in 7! = 5,040 ways. Step 3: Internally, the 3 vowels can be arranged in 3! = 6 ways. Step 4: Total arrangements = 5,040 * 6 = 30,240. Conclusion: 30,240.",
            base_tags + ["permutations-combinations"],
        ),
        _sc(
            "In TCS NQT Advanced Selection, from 6 backend engineers and 4 frontend engineers, a 5-member task force must be formed containing at least 3 backend engineers. How many distinct teams are possible?",
            cat,
            "Permutations and Combinations",
            "Advanced",
            ("120", "168", "186", "210"),
            "c",
            "Step 1: Case (3 BE, 2 FE): C(6, 3) * C(4, 2) = 20 * 6 = 120. Step 2: Case (4 BE, 1 FE): C(6, 4) * C(4, 1) = 15 * 4 = 60. Step 3: Case (5 BE, 0 FE): C(6, 5) * C(4, 0) = 6 * 1 = 6. Step 4: Sum = 120 + 60 + 6 = 186. Conclusion: 186.",
            base_tags + ["permutations-combinations"],
        ),
        _sc(
            "In TCS NQT Advanced Probability, two fair six-sided dice are rolled simultaneously. What is the probability that the sum of the two faces is a prime number strictly greater than 5?",
            cat,
            "Probability",
            "Advanced",
            ("1/6", "2/9", "5/18", "7/36"),
            "b",
            "Step 1: Total outcomes = 6 * 6 = 36. Step 2: Prime sums strictly greater than 5 (up to 12) are 7 and 11. Step 3: Sum 7 occurs in 6 ways ((1,6) through (6,1)), and sum 11 occurs in 2 ways ((5,6), (6,5)), totaling 8 favorable outcomes. Step 4: Probability = 8 / 36 = 2 / 9. Conclusion: 2/9.",
            base_tags + ["probability"],
        ),
        _sc(
            "In TCS NQT Reliability Probability, a primary microservice handles a request successfully with probability 0.8, and an independent fallback microservice succeeds with probability 0.7. What is the probability that at least one service handles the request successfully?",
            cat,
            "Probability",
            "Advanced",
            ("0.56", "0.86", "0.94", "0.96"),
            "c",
            "Step 1: Probability that primary fails = 1 - 0.8 = 0.2. Step 2: Probability that fallback fails = 1 - 0.7 = 0.3. Step 3: By independence, both fail with probability 0.2 * 0.3 = 0.06. Step 4: At least one succeeds = 1 - 0.06 = 0.94. Conclusion: 0.94.",
            base_tags + ["probability"],
        ),
        _sc(
            "In TCS NQT Logarithms, given log10(2) = 0.3010 and log10(3) = 0.4771, how many digits are present in the decimal expansion of 18^20?",
            cat,
            "Logarithms",
            "Advanced",
            ("24", "25", "26", "27"),
            "c",
            "Step 1: Compute log10(18) = log10(2 * 3^2) = 0.3010 + 2 * 0.4771 = 1.2552. Step 2: log10(18^20) = 20 * 1.2552 = 25.104. Step 3: Number of digits = floor(25.104) + 1 = 26. Conclusion: 26.",
            base_tags + ["logarithms"],
        ),
        _sc(
            "In TCS NQT Progressions, the sum of the first n terms of an arithmetic progression is given by S(n) = 3n^2 + 5n. What is the 15th term of this progression?",
            cat,
            "Progressions and Series",
            "Advanced",
            ("86", "90", "92", "98"),
            "c",
            "Step 1: The nth term equals S(n) - S(n - 1). Step 2: S(15) = 3 * 225 + 75 = 750. Step 3: S(14) = 3 * 196 + 70 = 658. Step 4: a15 = 750 - 658 = 92. Conclusion: 92.",
            base_tags + ["progressions"],
        ),
        _sc(
            "In TCS NQT Infinite Series, the sum of an infinite geometric progression is 24, and the sum of the squares of its terms is 192. What is the common ratio r (with |r| < 1)?",
            cat,
            "Progressions and Series",
            "Advanced",
            ("1/4", "1/3", "1/2", "2/3"),
            "c",
            "Step 1: Let first term be a. Then a / (1 - r) = 24, so a = 24(1 - r). Step 2: Squares form an infinite GP with first term a^2 and ratio r^2, giving a^2 / (1 - r^2) = 192. Step 3: Substitute a = 24(1 - r): 576(1 - r)^2 / ((1 - r)(1 + r)) = 192, which simplifies to 3(1 - r) = 1 + r. Step 4: 3 - 3r = 1 + r gives 4r = 2, so r = 1/2. Conclusion: 1/2.",
            base_tags + ["progressions"],
        ),
        _sc(
            "In TCS NQT Multi-Variable Scheduling, five candidates A, B, C, D, and E attend interviews on Monday through Friday (one per day) across five cities: Pune, Chennai, Bengaluru, Hyderabad, and Kolkata. C interviews on Wednesday in Bengaluru. A is in Pune and interviews immediately before C. The Chennai interview takes place on Monday. D is in Kolkata on Friday. E is never assigned to Hyderabad. On which day and in which city does B interview?",
            cat,
            "Analytical Puzzles",
            "Advanced",
            (
                "Monday in Chennai",
                "Tuesday in Pune",
                "Thursday in Hyderabad",
                "Thursday in Chennai",
            ),
            "c",
            "Step 1: Fixed slots: Mon = Chennai, Wed = C (Bengaluru), Fri = D (Kolkata). Step 2: A is in Pune immediately before C, so Tue = A (Pune). Step 3: Only Thursday (Hyderabad) and Monday (Chennai) remain for B and E. Since E is not in Hyderabad, Mon = E (Chennai) and Thu = B (Hyderabad). Conclusion: Thursday in Hyderabad.",
            base_tags + ["puzzles"],
        ),
        _sc(
            "In TCS NQT Two-Row Seating Puzzles, eight engineers sit in two parallel rows of 4 facing each other. Row 1 (P, Q, R, S) faces North with seat 1 at the left end and seat 4 at the right end. Row 2 (A, B, C, D) sits directly opposite seats 1 to 4 facing South. P sits at seat 1 opposite A. R sits second to the right of P and faces B. Q sits between P and R. D sits immediately to the left of B. Who sits directly opposite Q?",
            cat,
            "Seating Arrangement",
            "Advanced",
            ("A", "B", "C", "D"),
            "c",
            "Step 1: Row 1 (North): P is at seat 1, R is two seats right at seat 3, Q is between them at seat 2, leaving S at seat 4. Step 2: Row 2 (South): A faces P(1) at seat 1, and B faces R(3) at seat 3. Step 3: Because Row 2 faces South, 'left' from B's perspective is towards seat 4, so D sits at seat 4 facing S. Step 4: Seat 2 in Row 2 goes to C, who faces Q(2). Conclusion: C.",
            base_tags + ["seating-arrangement"],
        ),
        _sc(
            "In TCS NQT Higher-Order Series, find the next number in the sequence: 3, 10, 29, 66, 127, ?",
            cat,
            "Number Series",
            "Advanced",
            ("196", "212", "218", "225"),
            "c",
            "Step 1: Compare each term with cubes: 1^3 + 2 = 3, 2^3 + 2 = 10, 3^3 + 2 = 29, 4^3 + 2 = 66, 5^3 + 2 = 127. Step 2: Next term uses n = 6: 6^3 + 2 = 216 + 2 = 218. Conclusion: 218.",
            base_tags + ["number-series"],
        ),
        _sc(
            "In TCS NQT Advanced Data Sufficiency, what is the unique two-digit positive integer N? Statement I: The sum of the two digits of N is 9. Statement II: Reversing the digits of N produces a number 27 greater than N.",
            cat,
            "Data Sufficiency",
            "Advanced",
            (
                "Statement I alone is sufficient",
                "Statement II alone is sufficient",
                "Both statements together are sufficient, while neither alone is sufficient",
                "Neither statement alone nor together is sufficient",
            ),
            "c",
            "Step 1: Let N = 10x + y. Statement I gives x + y = 9, which allows multiple numbers (18, 27, 36, ...). Step 2: Statement II gives (10y + x) - (10x + y) = 27, so y - x = 3, which also allows multiple numbers (14, 25, 36, ...). Step 3: Solving x + y = 9 and y - x = 3 simultaneously yields y = 6, x = 3, uniquely giving N = 36. Conclusion: Both together are sufficient.",
            base_tags + ["data-sufficiency"],
        ),
        _sc(
            "In TCS NQT Clocks Reasoning, how many times in a full 24-hour day (from 00:00 to 23:59) do the hour and minute hands of an analog clock form an exact 90-degree angle?",
            cat,
            "Clocks and Calendars",
            "Advanced",
            ("22", "24", "44", "48"),
            "c",
            "Step 1: In every 12-hour cycle, the hands form a 90-degree angle 22 times (two fewer than 24 because the 3 o'clock and 9 o'clock right angles are shared across adjacent intervals). Step 2: Across 24 hours (two 12-hour cycles), total right angles = 22 * 2 = 44. Conclusion: 44.",
            base_tags + ["clocks"],
        ),
        _sc(
            "In TCS NQT Project Resource Planning, a contractor assigns 30 engineers to finish a migration in 40 days. After 25 days, only 50% of the migration is complete. How many additional engineers must be added to finish the remaining work exactly on schedule?",
            cat,
            "Time and Work",
            "Advanced",
            ("15", "20", "25", "50"),
            "b",
            "Step 1: Work completed in 25 days = 30 * 25 = 750 engineer-days, which equals 50% of total work. Step 2: Remaining 50% of work also requires 750 engineer-days over 40 - 25 = 15 remaining days. Step 3: Total engineers needed = 750 / 15 = 50. Step 4: Additional engineers = 50 - 30 = 20. Conclusion: 20.",
            base_tags + ["time-work"],
        ),
        _ms(
            "In TCS NQT Algebraic Inequalities, for every real number x strictly greater than 1 (x > 1), which of the following inequalities MUST hold? Select all that apply.",
            cat,
            "Algebra and Inequalities",
            "Advanced",
            (
                "log2(x) > log4(x)",
                "x^2 > x",
                "sqrt(x) > x",
                "2^x > x^2",
            ),
            ["a", "b"],
            "Step 1: For x > 1, log2(x) > 0 and log4(x) = 0.5 * log2(x), so log2(x) > log4(x) is always true (a). Step 2: x(x - 1) > 0 holds for all x > 1, so x^2 > x is always true (b). Step 3: sqrt(x) < x for x > 1, so (c) is false. Step 4: At x = 2, 2^2 = 2^2 = 4 (not strictly greater), and at x = 3, 8 < 9, so (d) is false. Conclusion: Options a and b.",
            base_tags + ["algebra", "multiple-select"],
        ),
        _ms(
            "In TCS NQT Set & Combinatorial Equivalence, let set S = {1, 2, 3, 4, 5}. Which of the following counts equal exactly 10? Select all that apply.",
            cat,
            "Permutations and Combinations",
            "Advanced",
            (
                "Number of 2-element subsets of S",
                "Number of 3-element subsets of S",
                "Number of 2-digit numbers with distinct digits formed from S",
                "Number of non-empty subsets of S",
            ),
            ["a", "b"],
            "Step 1: 2-element subsets = C(5, 2) = 10 (a is true). Step 2: 3-element subsets = C(5, 3) = 10 (b is true). Step 3: 2-digit numbers with distinct digits = 5 * 4 = 20 (c is false). Step 4: Non-empty subsets = 2^5 - 1 = 31 (d is false). Conclusion: Options a and b.",
            base_tags + ["combinatorics", "multiple-select"],
        ),
        _ms(
            "In TCS NQT Deductive Grid Logic, three engineers X, Y, and Z specialize in exactly one distinct domain each among {AI, Cloud, Security}. X does not work in AI, and Y works in Cloud. Which statements MUST be true? Select all that apply.",
            cat,
            "Analytical Puzzles",
            "Advanced",
            (
                "X works in Security.",
                "Z works in AI.",
                "Z works in Security.",
                "X works in Cloud.",
            ),
            ["a", "b"],
            "Step 1: Y is assigned to Cloud, so neither X nor Z can be in Cloud (eliminates d). Step 2: X cannot be in AI or Cloud, forcing X into Security (a is true). Step 3: The remaining domain AI must go to Z (b is true, c is false). Conclusion: Options a and b.",
            base_tags + ["logical-deduction", "multiple-select"],
        ),
        _sa(
            "In TCS NQT Surjection Counting, in how many ways can 5 distinct compute jobs be distributed among 3 distinct servers so that every server receives at least 1 job? Enter the exact integer value.",
            cat,
            "Permutations and Combinations",
            "Advanced",
            ["150"],
            "Step 1: By inclusion-exclusion for onto functions from 5 elements to 3 servers: 3^5 - C(3, 1)*2^5 + C(3, 2)*1^5. Step 2: Compute 243 - 3 * 32 + 3 * 1 = 243 - 96 + 3 = 150.",
            base_tags + ["combinatorics", "short-answer"],
        ),
        _sa(
            "In TCS NQT Logarithmic Equations, solve for the real value of x satisfying log3(x + 4) + log3(x - 4) = 2. Enter the exact integer value.",
            cat,
            "Logarithms",
            "Advanced",
            ["5"],
            "Step 1: Domain requires x - 4 > 0, i.e., x > 4. Step 2: Combine logs: log3((x + 4)(x - 4)) = 2, so x^2 - 16 = 3^2 = 9. Step 3: x^2 = 25 gives x = 5 (since x = -5 violates x > 4).",
            base_tags + ["logarithms", "short-answer"],
        ),
        _sa(
            "In TCS NQT Multi-Color Probability, a box contains 4 red, 5 blue, and 6 green tokens. Three tokens are drawn simultaneously at random. What is the probability that all three tokens have different colors? Enter the simplified fraction p/q (for example, 3/7).",
            cat,
            "Probability",
            "Advanced",
            ["24/91"],
            "Step 1: Total ways to draw 3 tokens from 15 = C(15, 3) = (15 * 14 * 13) / 6 = 455. Step 2: Ways to draw 1 red, 1 blue, and 1 green = 4 * 5 * 6 = 120. Step 3: Probability = 120 / 455 = 24 / 91 after dividing numerator and denominator by 5.",
            base_tags + ["probability", "short-answer"],
        ),
        _sa(
            "In TCS NQT Polynomial Series, find the next term in the sequence: 2, 12, 36, 80, 150, ?. Enter the exact integer value.",
            cat,
            "Number Series",
            "Advanced",
            ["252"],
            "Step 1: Identify the formula T(n) = n^2 + n^3: T(1)=1+1=2, T(2)=4+8=12, T(3)=9+27=36, T(4)=16+64=80, T(5)=25+125=150. Step 2: Compute T(6) = 6^2 + 6^3 = 36 + 216 = 252.",
            base_tags + ["number-series", "short-answer"],
        ),
    ]
    return {
        "title": "TCS Round 3: NQT Advanced — Quantitative & Logical Puzzles",
        "slug": "tcs-round-3-advanced-quant-reasoning",
        "description": (
            "Reflects the TCS NQT Advanced Quantitative and Reasoning section (zero negative marking) "
            "tested for Digital and Prime roles: combinatorics, probability, logarithms, progressions, "
            "multi-variable scheduling, two-row seating, and data sufficiency."
        ),
        "category": cat,
        "difficulty": "Advanced",
        "duration_minutes": 30,
        "passing_percentage": 50.0,
        "company": "TCS",
        "round_number": 3,
        "round_label": "Round 3 · NQT Advanced Quant & Puzzles",
        "display_order": 303,
        "questions": questions,
    }


def _tcs_r4_programming_logic() -> dict:
    cat = "Coding and Output Prediction"
    base_tags = ["tcs", "tcs-test-suit", "round-4", "programming-logic"]
    questions = [
        _sc(
            "In TCS NQT C Programming Logic, what does the static keyword guarantee when applied to a local variable inside a C function?",
            cat,
            "C Storage Classes",
            "Intermediate",
            (
                "The variable is stored in CPU registers for faster loop access",
                "The variable retains its value across multiple calls to that function",
                "The variable becomes visible to all other source files via external linkage",
                "The variable cannot be modified after initialization",
            ),
            "b",
            "Step 1: A local static variable has block scope (visible only inside the function) but static storage duration (allocated once for the program's lifetime). Step 2: Consequently, it is initialized once and preserves its value across successive function invocations. Conclusion: Option b.",
            base_tags + ["c-storage-classes"],
        ),
        _sc(
            "In TCS NQT C Memory Semantics, why does sizeof(arr) inside a helper function f(int arr[]) return the size of a pointer instead of the full array size?",
            cat,
            "C Pointers and Arrays",
            "Intermediate",
            (
                "Because C compresses array elements into 4-bit nibbles when passing arguments",
                "Because an array parameter in a function declaration decays to a pointer to its first element",
                "Because sizeof only operates at runtime on heap-allocated arrays",
                "Because int arr[] is treated as a void pointer by the C17 standard",
            ),
            "b",
            "Step 1: In C, function parameters declared as int arr[] are adjusted by the compiler to int *arr (array-to-pointer decay). Step 2: Therefore, sizeof(arr) evaluates sizeof(int *), typically 4 or 8 bytes depending on architecture, rather than the caller's full array byte length. Conclusion: Option b.",
            base_tags + ["c-pointers"],
        ),
        _sc(
            "In TCS NQT Java OOPs, what happens when a subclass defines an instance method with the exact same name and parameter signature as a non-final, non-static public method in its superclass?",
            cat,
            "Java OOPs",
            "Intermediate",
            (
                "Compile-time error due to duplicate method signature",
                "Method overloading resolved solely by reference type at compile time",
                "Method overriding resolved by runtime object type via dynamic dispatch",
                "Automatic hiding where the superclass method always executes",
            ),
            "c",
            "Step 1: Matching name and parameter list in a subclass for an accessible non-static, non-final method constitutes method overriding. Step 2: Java dispatches overridden instance methods dynamically based on the actual runtime object type. Conclusion: Option c.",
            base_tags + ["java-oops"],
        ),
        _sc(
            "In TCS NQT C++ Semantics, how does a C++ reference parameter (int &x) differ from a pointer parameter (int *p)?",
            cat,
            "C++ References",
            "Intermediate",
            (
                "A reference can be reassigned later to alias a different variable",
                "A reference must be bound to a valid object upon initialization and cannot be null in standard C++",
                "A pointer cannot modify the caller's original variable",
                "A reference always consumes 16 bytes more stack space than a pointer",
            ),
            "b",
            "Step 1: Unlike pointers, a C++ lvalue reference cannot be null in well-formed code, must bind at initialization, and cannot be rebound to another object afterwards. Conclusion: Option b.",
            base_tags + ["cpp-references"],
        ),
        _sc(
            "In TCS NQT Bitwise Logic, for any positive integer n, what condition does the expression (n & (n - 1)) == 0 test?",
            cat,
            "Bitwise Operators",
            "Intermediate",
            (
                "Whether n is an even composite number",
                "Whether n is an exact power of 2",
                "Whether n has an odd number of set bits",
                "Whether n is divisible by 4",
            ),
            "b",
            "Step 1: Subtracting 1 from n flips the rightmost set bit to 0 and all trailing 0s to 1s. Step 2: Taking n & (n - 1) clears the lowest set bit. For positive n, the result is 0 if and only if n had exactly one set bit, meaning n is a power of 2. Conclusion: Option b.",
            base_tags + ["bitwise"],
        ),
        _sc(
            "In TCS NQT C Control Flow, if a switch statement in C omits the break keyword at the end of a matching case block, what occurs at runtime?",
            cat,
            "C Control Flow",
            "Intermediate",
            (
                "The program exits immediately with status code 1",
                "Control falls through sequentially into subsequent case blocks until a break or closing brace",
                "The compiler inserts an implicit break at every case label",
                "Only the default block executes instead of the matching case",
            ),
            "b",
            "Step 1: In C/C++/Java switch statements, case labels act as jump targets without automatic termination. Step 2: Omitting break causes execution to fall through into the following cases until a break or the end of the switch block is reached. Conclusion: Option b.",
            base_tags + ["control-flow"],
        ),
        _sc(
            "In TCS NQT Recursion Analysis, what causes a StackOverflowError or segmentation fault in a recursive function that lacks a reachable base case?",
            cat,
            "Recursion",
            "Intermediate",
            (
                "Exhaustion of the call stack due to unbounded nested activation frames",
                "Automatic conversion of integers into floating-point NaN values",
                "Exhaustion of static global data segment memory before main starts",
                "Premature garbage collection of local primitive variables",
            ),
            "a",
            "Step 1: Each recursive call pushes a new stack frame containing return address and local variables onto the call stack. Step 2: Without a reachable base case, frames accumulate until the fixed-size call stack overflows. Conclusion: Option a.",
            base_tags + ["recursion"],
        ),
        _ms(
            "In TCS NQT C++ Object-Oriented Design, which statements are TRUE about C++ virtual functions and polymorphism? Select all that apply.",
            cat,
            "C++ OOPs",
            "Intermediate",
            (
                "Calling a virtual function through a base-class pointer dispatches to the derived override at runtime.",
                "A class containing a pure virtual function (= 0) cannot be instantiated directly.",
                "Static member functions in C++ can be declared virtual.",
                "Declaring a base-class destructor virtual ensures derived destructors run when deleting via a base pointer.",
            ),
            ["a", "b", "d"],
            "Step 1: Virtual dispatch via base pointers/references resolves dynamically (a is true). Step 2: Pure virtual functions make a class abstract, preventing direct instantiation (b is true). Step 3: Static member functions have no 'this' pointer and cannot be virtual (c is false). Step 4: A virtual base destructor prevents partial destruction leaks (d is true). Conclusion: Options a, b, and d.",
            base_tags + ["cpp-oops", "multiple-select"],
        ),
        _ms(
            "In TCS NQT Java String and Memory Behavior, which statements about Java Strings are TRUE? Select all that apply.",
            cat,
            "Java Fundamentals",
            "Intermediate",
            (
                "String objects in Java are immutable once created.",
                "The == operator on two String references compares object identity, whereas .equals() compares character contents.",
                "new String(\"tcs\") always returns the exact same reference as the string literal \"tcs\".",
                "StringBuilder is mutable and avoids creating intermediate String objects in loops.",
            ),
            ["a", "b", "d"],
            "Step 1: java.lang.String is immutable (a is true). Step 2: == checks reference equality while .equals() checks value equality (b is true). Step 3: new String(...) explicitly allocates a distinct heap object outside the pool reference (c is false). Step 4: StringBuilder mutates an internal buffer in place (d is true). Conclusion: Options a, b, and d.",
            base_tags + ["java", "multiple-select"],
        ),
        _ms(
            "In TCS NQT C Preprocessor & Storage, which statements about C compilation and pointers are CORRECT? Select all that apply.",
            cat,
            "C Fundamentals",
            "Intermediate",
            (
                "Macro expansion with #define happens during preprocessing before type checking.",
                "Incrementing an int* pointer on a 64-bit machine advances its address by sizeof(int) bytes, not 1 byte.",
                "A global static variable in file1.c can be accessed from file2.c using extern.",
                "Dereferencing a NULL pointer produces undefined behavior.",
            ),
            ["a", "b", "d"],
            "Step 1: #define directives are textual substitutions performed by the preprocessor (a is true). Step 2: Pointer arithmetic scales by sizeof(pointed type) (b is true). Step 3: File-scope static gives internal linkage, blocking extern access from other translation units (c is false). Step 4: Dereferencing NULL is undefined behavior in C (d is true). Conclusion: Options a, b, and d.",
            base_tags + ["c-fundamentals", "multiple-select"],
        ),
        _co(
            "In TCS NQT C Static Storage Trace (Round 4), what exact output does this C program print?",
            cat,
            "C Storage Classes",
            "Intermediate",
            "c",
            (
                "#include <stdio.h>\n"
                "int step(int v) {\n"
                "    static int acc = 2;\n"
                "    acc += v;\n"
                "    return acc;\n"
                "}\n"
                "int main(void) {\n"
                "    int a = step(3);\n"
                "    int b = step(4);\n"
                "    int c = step(1);\n"
                "    printf(\"%d %d %d\\n\", a, b, c);\n"
                "    return 0;\n"
                "}"
            ),
            ("3 4 1", "5 6 3", "5 9 10", "2 5 9"),
            "c",
            "Step 1: static int acc = 2 initializes once. Step 2: First call step(3): acc = 2 + 3 = 5, returns 5. Step 3: Second call step(4): acc = 5 + 4 = 9, returns 9. Step 4: Third call step(1): acc = 9 + 1 = 10, returns 10. Conclusion: Prints 5 9 10.",
            base_tags + ["c", "code-output"],
        ),
        _co(
            "In TCS NQT C Pointer Arithmetic (Round 4), what exact output does this C array-pointer program print?",
            cat,
            "C Pointers and Arrays",
            "Intermediate",
            "c",
            (
                "#include <stdio.h>\n"
                "int main(void) {\n"
                "    int arr[] = {10, 20, 30, 40, 50};\n"
                "    int *p = arr + 1;\n"
                "    p[2] += 5;\n"
                "    printf(\"%d %d\\n\", *(p - 1), arr[3]);\n"
                "    return 0;\n"
                "}"
            ),
            ("10 45", "20 35", "10 35", "20 45"),
            "a",
            "Step 1: p points to arr[1] (value 20). Step 2: p[2] accesses *(p + 2) which is arr[3] (initially 40), adding 5 so arr[3] becomes 45. Step 3: *(p - 1) accesses arr[0] = 10. Conclusion: Prints 10 45.",
            base_tags + ["c", "c-pointers", "code-output"],
        ),
        _co(
            "In TCS NQT C Recursion Trace (Round 4), what exact output does this recursive function produce?",
            cat,
            "Recursion",
            "Intermediate",
            "c",
            (
                "#include <stdio.h>\n"
                "void trace(int n) {\n"
                "    if (n <= 0) return;\n"
                "    trace(n - 2);\n"
                "    printf(\"%d \", n);\n"
                "}\n"
                "int main(void) {\n"
                "    trace(7);\n"
                "    return 0;\n"
                "}"
            ),
            ("7 5 3 1", "1 3 5 7", "2 4 6", "7 5 3"),
            "b",
            "Step 1: trace(7) calls trace(5) -> trace(3) -> trace(1) -> trace(-1), which returns immediately. Step 2: Unwinding prints after the recursive call in LIFO order: 1, then 3, then 5, then 7. Conclusion: Prints 1 3 5 7.",
            base_tags + ["c", "recursion", "code-output"],
        ),
        _co(
            "In TCS NQT C Bitwise Operators (Round 4), what exact output does this C bitwise manipulation snippet print?",
            cat,
            "Bitwise Operators",
            "Intermediate",
            "c",
            (
                "#include <stdio.h>\n"
                "int main(void) {\n"
                "    unsigned int x = 13;\n"
                "    unsigned int y = 6;\n"
                "    unsigned int z = (x ^ y) << 1;\n"
                "    printf(\"%u %u\\n\", x & y, z);\n"
                "    return 0;\n"
                "}"
            ),
            ("4 22", "5 22", "4 11", "15 22"),
            "a",
            "Step 1: In binary, x = 13 (1101) and y = 6 (0110). Step 2: x & y = 0100 = 4. Step 3: x ^ y = 1011 = 11; shifting left by 1 gives 11 << 1 = 22. Conclusion: Prints 4 22.",
            base_tags + ["c", "bitwise", "code-output"],
        ),
        _co(
            "In TCS NQT C Struct & Loop Logic (Round 4), what exact output does this C loop-with-continue program print?",
            cat,
            "C Control Flow",
            "Intermediate",
            "c",
            (
                "#include <stdio.h>\n"
                "int main(void) {\n"
                "    int sum = 0;\n"
                "    for (int i = 1; i <= 6; i++) {\n"
                "        if (i % 2 == 0) continue;\n"
                "        if (i == 5) break;\n"
                "        sum += i * 2;\n"
                "    }\n"
                "    printf(\"%d\\n\", sum);\n"
                "    return 0;\n"
                "}"
            ),
            ("8", "18", "12", "24"),
            "a",
            "Step 1: i=1: odd, !=5 -> sum += 2 (sum=2). Step 2: i=2: even -> continue. Step 3: i=3: odd, !=5 -> sum += 6 (sum=8). Step 4: i=4: even -> continue. Step 5: i=5: odd, ==5 -> break immediately. Conclusion: Prints 8.",
            base_tags + ["c", "control-flow", "code-output"],
        ),
        _co(
            "In TCS NQT C 2D Array Traversal (Round 4), what exact output does this C matrix-diagonal snippet print?",
            cat,
            "C Pointers and Arrays",
            "Intermediate",
            "c",
            (
                "#include <stdio.h>\n"
                "int main(void) {\n"
                "    int mat[3][3] = {{2, 4, 6}, {1, 3, 5}, {7, 8, 9}};\n"
                "    int total = 0;\n"
                "    for (int i = 0; i < 3; i++) {\n"
                "        total += mat[i][2 - i];\n"
                "    }\n"
                "    printf(\"%d\\n\", total);\n"
                "    return 0;\n"
                "}"
            ),
            ("14", "16", "18", "20"),
            "b",
            "Step 1: i=0 adds mat[0][2] = 6. Step 2: i=1 adds mat[1][1] = 3. Step 3: i=2 adds mat[2][0] = 7. Step 4: Total = 6 + 3 + 7 = 16. Conclusion: Prints 16.",
            base_tags + ["c", "arrays", "code-output"],
        ),
        _co(
            "In TCS NQT C++ Virtual Dispatch (Round 4), what exact output does this C++ inheritance program print?",
            cat,
            "C++ OOPs",
            "Intermediate",
            "cpp",
            (
                "#include <iostream>\n"
                "class Base {\n"
                "public:\n"
                "    virtual int compute(int x) { return x + 5; }\n"
                "    int helper(int x) { return x * 2; }\n"
                "};\n"
                "class Derived : public Base {\n"
                "public:\n"
                "    int compute(int x) override { return x * 3; }\n"
                "    int helper(int x) { return x + 10; }\n"
                "};\n"
                "int main() {\n"
                "    Derived d;\n"
                "    Base* ptr = &d;\n"
                "    std::cout << ptr->compute(4) << \" \" << ptr->helper(4) << std::endl;\n"
                "    return 0;\n"
                "}"
            ),
            ("9 8", "12 8", "12 14", "9 14"),
            "b",
            "Step 1: compute() is virtual, so ptr->compute(4) calls Derived::compute(4) = 4 * 3 = 12. Step 2: helper() is non-virtual, so ptr->helper(4) binds statically to Base::helper(4) = 4 * 2 = 8. Conclusion: Prints 12 8.",
            base_tags + ["cpp", "cpp-oops", "code-output"],
        ),
        _co(
            "In TCS NQT C++ Reference & Scope (Round 4), what exact output does this C++ swap-and-accumulate snippet print?",
            cat,
            "C++ References",
            "Intermediate",
            "cpp",
            (
                "#include <iostream>\n"
                "void update(int &a, int b) {\n"
                "    a += b;\n"
                "    b += 10;\n"
                "}\n"
                "int main() {\n"
                "    int x = 7, y = 5;\n"
                "    update(x, y);\n"
                "    std::cout << x << \" \" << y << std::endl;\n"
                "    return 0;\n"
                "}"
            ),
            ("7 5", "12 15", "12 5", "7 15"),
            "c",
            "Step 1: Parameter a is passed by reference to x, while b is passed by value as a copy of y. Step 2: a += b modifies x from 7 to 12. Step 3: b += 10 modifies only the local copy b, leaving y = 5 unchanged. Conclusion: Prints 12 5.",
            base_tags + ["cpp", "cpp-references", "code-output"],
        ),
        _co(
            "In TCS NQT C++ Constructor Order (Round 4), what exact output does this C++ constructor-destructor sequence print?",
            cat,
            "C++ OOPs",
            "Intermediate",
            "cpp",
            (
                "#include <iostream>\n"
                "class Alpha {\n"
                "public:\n"
                "    Alpha() { std::cout << \"A\"; }\n"
                "    ~Alpha() { std::cout << \"a\"; }\n"
                "};\n"
                "class Beta : public Alpha {\n"
                "public:\n"
                "    Beta() { std::cout << \"B\"; }\n"
                "    ~Beta() { std::cout << \"b\"; }\n"
                "};\n"
                "int main() {\n"
                "    Beta obj;\n"
                "    return 0;\n"
                "}"
            ),
            ("ABab", "ABba", "BAba", "BAab"),
            "b",
            "Step 1: Construction runs base class first then derived class: Alpha() prints 'A', Beta() prints 'B'. Step 2: Destruction at end of main runs in reverse order (derived then base): ~Beta() prints 'b', ~Alpha() prints 'a'. Conclusion: Prints ABba.",
            base_tags + ["cpp", "cpp-oops", "code-output"],
        ),
        _co(
            "In TCS NQT Java String Equality (Round 4), what exact output does this Java String pool comparison program print?",
            cat,
            "Java Fundamentals",
            "Intermediate",
            "java",
            (
                "public class Main {\n"
                "    public static void main(String[] args) {\n"
                "        String s1 = \"TCS\";\n"
                "        String s2 = new String(\"TCS\");\n"
                "        String s3 = \"TCS\";\n"
                "        System.out.println((s1 == s3) + \" \" + (s1 == s2) + \" \" + s1.equals(s2));\n"
                "    }\n"
                "}"
            ),
            ("true true true", "true false true", "false false true", "true false false"),
            "b",
            "Step 1: s1 and s3 point to the same interned literal in the String pool, so s1 == s3 is true. Step 2: s2 allocates a new heap object, so s1 == s2 is false. Step 3: s1.equals(s2) compares characters, returning true. Conclusion: Prints true false true.",
            base_tags + ["java", "code-output"],
        ),
        _co(
            "In TCS NQT Java Polymorphism (Round 4), what exact output does this Java inheritance and method-overriding snippet print?",
            cat,
            "Java OOPs",
            "Intermediate",
            "java",
            (
                "class Parent {\n"
                "    int val = 10;\n"
                "    int getVal() { return val; }\n"
                "}\n"
                "class Child extends Parent {\n"
                "    int val = 25;\n"
                "    @Override\n"
                "    int getVal() { return val; }\n"
                "}\n"
                "public class Main {\n"
                "    public static void main(String[] args) {\n"
                "        Parent p = new Child();\n"
                "        System.out.println(p.val + \" \" + p.getVal());\n"
                "    }\n"
                "}"
            ),
            ("10 10", "25 25", "10 25", "25 10"),
            "c",
            "Step 1: In Java, instance fields are NOT polymorphic and resolve by declared reference type (Parent), so p.val is 10. Step 2: Instance methods are dynamically dispatched by runtime type (Child), so p.getVal() returns Child's val = 25. Conclusion: Prints 10 25.",
            base_tags + ["java", "java-oops", "code-output"],
        ),
        _co(
            "In TCS NQT Java Exception Control Flow (Round 4), what exact output does this Java try-catch-finally program print?",
            cat,
            "Java Exceptions",
            "Intermediate",
            "java",
            (
                "public class Main {\n"
                "    static int test() {\n"
                "        int res = 1;\n"
                "        try {\n"
                "            res += 10 / 0;\n"
                "        } catch (ArithmeticException e) {\n"
                "            res += 5;\n"
                "            return res;\n"
                "        } finally {\n"
                "            res += 100;\n"
                "        }\n"
                "        return res;\n"
                "    }\n"
                "    public static void main(String[] args) {\n"
                "        System.out.println(test());\n"
                "    }\n"
                "}"
            ),
            ("6", "106", "101", "1"),
            "a",
            "Step 1: 10 / 0 throws ArithmeticException before updating res (res remains 1). Step 2: catch increments res to 6 and prepares return value 6. Step 3: finally executes and increments local res to 106, but because finally has no return statement, the saved return value 6 is returned. Conclusion: Prints 6.",
            base_tags + ["java", "exceptions", "code-output"],
        ),
        _sa(
            "In TCS NQT C Pointer Sizeof Calculation, given int data[6] = {1, 2, 3, 4, 5, 6}; on a platform where sizeof(int) is 4 bytes, what integer value does sizeof(data) / sizeof(data[0]) evaluate to? Enter the exact integer value.",
            cat,
            "C Pointers and Arrays",
            "Intermediate",
            ["6"],
            "Step 1: sizeof(data) computes total array bytes = 6 * 4 = 24 bytes. Step 2: sizeof(data[0]) equals sizeof(int) = 4 bytes. Step 3: 24 / 4 = 6, giving the number of array elements.",
            base_tags + ["c-pointers", "short-answer"],
        ),
        _sa(
            "In TCS NQT Bitwise Tracing, evaluate the C expression (9 & 12) + (5 | 3). Enter the exact integer value.",
            cat,
            "Bitwise Operators",
            "Intermediate",
            ["15"],
            "Step 1: 9 in binary is 1001 and 12 is 1100, so 9 & 12 = 1000 = 8. Step 2: 5 in binary is 101 and 3 is 011, so 5 | 3 = 111 = 7. Step 3: Sum = 8 + 7 = 15.",
            base_tags + ["bitwise", "short-answer"],
        ),
        _sa(
            "In TCS NQT Loop Iteration Count, how many times does the inner body execute in the nested loop: for (int i = 1; i <= 4; i++) for (int j = i; j <= 4; j++) count++;? Enter the exact integer value.",
            cat,
            "C Control Flow",
            "Intermediate",
            ["10"],
            "Step 1: When i=1, j runs 1..4 (4 times). Step 2: i=2 runs 3 times; i=3 runs 2 times; i=4 runs 1 time. Step 3: Total iterations = 4 + 3 + 2 + 1 = 10.",
            base_tags + ["control-flow", "short-answer"],
        ),
    ]
    return {
        "title": "TCS Round 4: Programming Logic & Code Output (C/C++/Java)",
        "slug": "tcs-round-4-programming-logic-output",
        "description": (
            "Tests core TCS NQT Programming Logic with zero negative marking across C pointers, "
            "static storage classes, recursion, bitwise operators, C++ virtual dispatch & references, "
            "and Java OOPs, strings, and exception handling."
        ),
        "category": cat,
        "difficulty": "Intermediate",
        "duration_minutes": 35,
        "passing_percentage": 55.0,
        "company": "TCS",
        "round_number": 4,
        "round_label": "Round 4 · Programming Logic & Output",
        "display_order": 304,
        "questions": questions,
    }


def _tcs_r5_digital_prime() -> dict:
    round_cat = "Data Structures and Algorithms"
    base_tags = ["tcs", "tcs-test-suit", "round-5", "digital-prime"]
    questions = [
        _sc(
            "In TCS Digital & Prime DSA Interviews, which algorithm detects a cycle in a singly linked list using O(1) auxiliary space?",
            "Data Structures and Algorithms",
            "Linked Lists",
            "Advanced",
            (
                "HashSet visited-node tracking",
                "Floyd's Tortoise and Hare (slow/fast two-pointer) algorithm",
                "Recursive depth-first reversal with stack frames",
                "Merge sort on node addresses",
            ),
            "b",
            "Step 1: Floyd's cycle-finding algorithm advances a slow pointer by 1 step and a fast pointer by 2 steps. Step 2: If a cycle exists, fast catches slow inside the cycle using only two pointer variables, i.e., O(1) extra space (unlike HashSet or recursion which take O(n)). Conclusion: Option b.",
            base_tags + ["linked-lists"],
        ),
        _sc(
            "In TCS Digital & Prime Graph Theory, what is the tightest worst-case time complexity of Kahn's topological sort algorithm on a directed acyclic graph with V vertices and E edges using an adjacency list?",
            "Data Structures and Algorithms",
            "Graph Algorithms",
            "Advanced",
            ("O(V^2)", "O(V + E)", "O(V log E)", "O(V * E)"),
            "b",
            "Step 1: Computing in-degrees visits every edge once in O(V + E). Step 2: Each vertex is enqueued and dequeued at most once (O(V)), and each outgoing edge is relaxed once (O(E)). Step 3: Total time is O(V + E). Conclusion: O(V + E).",
            base_tags + ["graphs"],
        ),
        _sc(
            "In TCS Prime Dynamic Programming, what is the optimal time complexity to compute the Longest Increasing Subsequence (LIS) of an array of length n using patience sorting with binary search?",
            "Data Structures and Algorithms",
            "Dynamic Programming",
            "Advanced",
            ("O(n)", "O(n log n)", "O(n^2)", "O(2^n)"),
            "b",
            "Step 1: Maintain a tails array of smallest ending elements for increasing subsequences of each length. Step 2: For each of the n elements, perform a binary search on tails in O(log n) time. Step 3: Total runtime = O(n log n). Conclusion: O(n log n).",
            base_tags + ["dynamic-programming"],
        ),
        _sc(
            "In TCS Digital SQL Interviews, how do RANK() and DENSE_RANK() behave differently when two rows tie for first place?",
            "Database and SQL",
            "SQL Window Functions",
            "Advanced",
            (
                "RANK() assigns 1, 1, 2 whereas DENSE_RANK() assigns 1, 1, 3",
                "RANK() assigns 1, 1, 3 whereas DENSE_RANK() assigns 1, 1, 2",
                "DENSE_RANK() omits tied rows from the result set",
                "RANK() requires GROUP BY whereas DENSE_RANK() cannot use ORDER BY",
            ),
            "b",
            "Step 1: Both assign identical rank 1 to tied top rows. Step 2: RANK() skips the next rank number (next row gets 3), whereas DENSE_RANK() produces consecutive integers without gaps (next row gets 2). Conclusion: Option b.",
            base_tags + ["sql"],
        ),
        _sc(
            "In TCS Digital Operating Systems, which four Coffman conditions must hold SIMULTANEOUSLY for a resource deadlock to occur?",
            "Computer Science Fundamentals",
            "Operating Systems",
            "Advanced",
            (
                "Mutual exclusion, hold and wait, preemption, circular wait",
                "Mutual exclusion, hold and wait, no preemption, circular wait",
                "Starvation, hold and wait, no preemption, paging",
                "Mutual exclusion, spooling, no preemption, circular wait",
            ),
            "b",
            "Step 1: Coffman's four necessary conditions for deadlock are Mutual Exclusion, Hold and Wait, No Preemption, and Circular Wait. Step 2: Allowing preemption breaks the third condition and prevents deadlock. Conclusion: Option b.",
            base_tags + ["operating-systems"],
        ),
        _sc(
            "In TCS Digital Operating Systems Memory Management, a system has 3 physical page frames (initially empty) and receives the page reference string 1, 2, 3, 4, 1, 2, 5, 1, 2, 3, 4, 5. How many page faults occur under FIFO page replacement?",
            "Computer Science Fundamentals",
            "Operating Systems",
            "Advanced",
            ("7", "8", "9", "10"),
            "c",
            "Step 1: Trace frames step-by-step (F = fault): 1[1](F), 2[1,2](F), 3[1,2,3](F), 4[4,2,3](F), 1[4,1,3](F), 2[4,1,2](F), 5[5,1,2](F), 1(hit), 2(hit), 3[5,3,2](F), 4[5,3,4](F), 5(hit). Step 2: Count faults: 1,2,3,4,1,2,5,3,4 = 9 faults. Conclusion: 9.",
            base_tags + ["operating-systems"],
        ),
        _sc(
            "In TCS Digital Computer Networks, how many usable host IPv4 addresses exist in a subnet with CIDR mask /27?",
            "Computer Science Fundamentals",
            "Computer Networks",
            "Advanced",
            ("14", "30", "32", "62"),
            "b",
            "Step 1: A /27 mask leaves 32 - 27 = 5 host bits. Step 2: Total addresses = 2^5 = 32. Step 3: Subtracting the network address and broadcast address leaves 32 - 2 = 30 usable host addresses. Conclusion: 30.",
            base_tags + ["computer-networks"],
        ),
        _sc(
            "In TCS Prime System Fundamentals, what problem does TCP slow start combined with congestion avoidance primarily prevent?",
            "Computer Science Fundamentals",
            "Computer Networks",
            "Advanced",
            (
                "DNS cache poisoning across authoritative resolvers",
                "Network router buffer overflow and congestion collapse from sudden burst traffic",
                "MAC address collisions on half-duplex Ethernet hubs",
                "TLS handshake certificate expiration",
            ),
            "b",
            "Step 1: TCP slow start probes available bottleneck bandwidth exponentially from a small initial congestion window (cwnd) before switching to linear growth above ssthresh. Step 2: This avoids overwhelming intermediate router queues on connection startup. Conclusion: Option b.",
            base_tags + ["computer-networks"],
        ),
        _ms(
            "In TCS Prime Algorithm Interviews, which of the following statements about Greedy Algorithms and Dynamic Programming are TRUE? Select all that apply.",
            "Data Structures and Algorithms",
            "Greedy and Dynamic Programming",
            "Advanced",
            (
                "0/1 Knapsack cannot be solved optimally in general by a greedy value-to-weight ratio rule, whereas Fractional Knapsack can.",
                "Dijkstra's shortest path algorithm fails in general when edges have negative weights.",
                "Dynamic programming requires both optimal substructure and overlapping subproblems to improve over naive recursion.",
                "Greedy algorithms always guarantee a globally optimal solution for every optimization problem.",
            ),
            ["a", "b", "c"],
            "Step 1: Fractional Knapsack has the greedy choice property while 0/1 Knapsack requires DP (a is true). Step 2: Dijkstra assumes non-negative edge weights because settled vertices cannot be reopened (b is true). Step 3: Overlapping subproblems + optimal substructure justify memoization/tabulation (c is true). Step 4: Greedy fails on many problems like 0/1 Knapsack or Coin Change with arbitrary denominations (d is false). Conclusion: Options a, b, and c.",
            base_tags + ["dp-greedy", "multiple-select"],
        ),
        _ms(
            "In TCS Digital SQL & Indexing, which statements about relational SQL queries and B+ tree indexes are CORRECT? Select all that apply.",
            "Database and SQL",
            "SQL and Indexing",
            "Advanced",
            (
                "WHERE filters individual rows before GROUP BY aggregation, whereas HAVING filters groups after aggregation.",
                "LEFT JOIN preserves all rows from the left table even when no matching row exists in the right table.",
                "COUNT(*) and COUNT(nullable_column) always return the exact same integer when NULL values exist in that column.",
                "A composite B+ tree index on (dept, salary) can accelerate a query filtering solely on dept.",
            ),
            ["a", "b", "d"],
            "Step 1: SQL execution evaluates WHERE before GROUP BY and HAVING after GROUP BY (a is true). Step 2: LEFT JOIN emits unmatched left rows with NULLs for right columns (b is true). Step 3: COUNT(*) counts all rows including NULLs while COUNT(col) skips NULLs (c is false). Step 4: Leftmost prefix rule allows (dept, salary) to serve predicates on dept alone (d is true). Conclusion: Options a, b, and d.",
            base_tags + ["sql", "multiple-select"],
        ),
        _ms(
            "In TCS Digital OS Scheduling & Paging, which statements about CPU scheduling and virtual memory are TRUE? Select all that apply.",
            "Computer Science Fundamentals",
            "Operating Systems",
            "Advanced",
            (
                "Shortest Job First (SJF) minimizes average waiting time for a given set of processes arriving simultaneously.",
                "Belady's anomaly (more frames causing more page faults) can occur under FIFO page replacement.",
                "Belady's anomaly can occur under LRU page replacement.",
                "Round Robin scheduling prevents indefinite starvation by giving each ready process a bounded time quantum.",
            ),
            ["a", "b", "d"],
            "Step 1: SJF is provably optimal for average waiting time when all jobs arrive at t=0 (a is true). Step 2: FIFO is not a stack algorithm and suffers from Belady's anomaly (b is true). Step 3: LRU is a stack algorithm and never suffers from Belady's anomaly (c is false). Step 4: Round Robin rotates ready processes every quantum, preventing starvation (d is true). Conclusion: Options a, b, and d.",
            base_tags + ["operating-systems", "multiple-select"],
        ),
        _ms(
            "In TCS Prime Networking & OSI Model, which protocols operate primarily at the Application Layer (Layer 7) of the OSI model? Select all that apply.",
            "Computer Science Fundamentals",
            "Computer Networks",
            "Advanced",
            ("HTTP", "DNS", "ARP", "SMTP"),
            ["a", "b", "d"],
            "Step 1: HTTP (web transfer), DNS (name resolution), and SMTP (email transfer) are application-layer protocols (a, b, d). Step 2: ARP (Address Resolution Protocol) maps IP to MAC addresses at the Data Link / Network boundary (Layer 2/3), not Layer 7 (c is false). Conclusion: Options a, b, and d.",
            base_tags + ["computer-networks", "multiple-select"],
        ),
        _co(
            "In TCS Prime DSA Tracing (Round 5), what exact output does this Python sliding-window maximum-sum subarray trace print?",
            "Coding and Output Prediction",
            "Sliding Window and Arrays",
            "Advanced",
            "python",
            (
                "nums = [4, -1, 2, 1, -5, 4, 3]\n"
                "best = cur = nums[0]\n"
                "for x in nums[1:]:\n"
                "    cur = max(x, cur + x)\n"
                "    best = max(best, cur)\n"
                "print(best)"
            ),
            ("6", "7", "8", "9"),
            "c",
            "Step 1: Kadane's algorithm starts with cur = 4 and best = 4. Step 2: x = -1 -> cur = 3, best = 4; x = 2 -> cur = 5, best = 5; x = 1 -> cur = 6, best = 6; x = -5 -> cur = 1, best = 6; x = 4 -> cur = 5, best = 6; x = 3 -> cur = 8, best = 8. Conclusion: Prints 8.",
            base_tags + ["python", "dsa", "code-output"],
        ),
        _co(
            "In TCS Prime Tree Traversal (Round 5), what exact output does this Python BST recursive traversal print?",
            "Coding and Output Prediction",
            "Trees and BST",
            "Advanced",
            "python",
            (
                "class Node:\n"
                "    def __init__(self, v, l=None, r=None):\n"
                "        self.v, self.l, self.r = v, l, r\n\n"
                "root = Node(10, Node(5, Node(2), Node(7)), Node(15, None, Node(20)))\n"
                "out = []\n"
                "def walk(n):\n"
                "    if not n:\n"
                "        return\n"
                "    walk(n.r)\n"
                "    out.append(str(n.v))\n"
                "    walk(n.l)\n"
                "walk(root)\n"
                "print(' '.join(out[:4]))"
            ),
            ("2 5 7 10", "20 15 10 7", "10 5 2 7", "10 15 20 5"),
            "b",
            "Step 1: walk() visits right subtree, then root, then left subtree (reverse in-order), producing descending keys: 20, 15, 10, 7, 5, 2. Step 2: out[:4] slices the first four elements. Conclusion: Prints 20 15 10 7.",
            base_tags + ["python", "trees", "code-output"],
        ),
        _co(
            "In TCS Prime C++ DP Trace (Round 5), what exact output does this C++ 0/1 coin-count dynamic programming snippet print?",
            "Coding and Output Prediction",
            "Dynamic Programming",
            "Advanced",
            "cpp",
            (
                "#include <iostream>\n"
                "#include <vector>\n"
                "#include <algorithm>\n"
                "int main() {\n"
                "    std::vector<int> coins = {1, 3, 4};\n"
                "    int target = 6;\n"
                "    std::vector<int> dp(target + 1, 999);\n"
                "    dp[0] = 0;\n"
                "    for (int i = 1; i <= target; ++i) {\n"
                "        for (int c : coins) {\n"
                "            if (i >= c) dp[i] = std::min(dp[i], dp[i - c] + 1);\n"
                "        }\n"
                "    }\n"
                "    std::cout << dp[target] << std::endl;\n"
                "    return 0;\n"
                "}"
            ),
            ("1", "2", "3", "4"),
            "b",
            "Step 1: dp[0]=0, dp[1]=1 (1), dp[2]=2 (1+1), dp[3]=1 (3), dp[4]=1 (4), dp[5]=2 (4+1). Step 2: For i=6, min(dp[5]+1, dp[3]+1, dp[2]+1) = min(3, 2, 3) = 2 (using coins 3 + 3). Conclusion: Prints 2.",
            base_tags + ["cpp", "dynamic-programming", "code-output"],
        ),
        _co(
            "In TCS Digital SQL Query Output (Round 5), what exact value does this SQLite self-contained query output?",
            "Database and SQL",
            "SQL Queries",
            "Advanced",
            "sql",
            (
                "CREATE TABLE emp (id INT, dept TEXT, salary INT);\n"
                "INSERT INTO emp VALUES (1, 'Eng', 90), (2, 'Eng', 90), (3, 'Eng', 75), (4, 'HR', 60);\n"
                "SELECT COUNT(*) FROM (\n"
                "    SELECT salary, DENSE_RANK() OVER (ORDER BY salary DESC) AS drk\n"
                "    FROM emp\n"
                "    WHERE dept = 'Eng'\n"
                ") t WHERE drk = 2;"
            ),
            ("0", "1", "2", "3"),
            "b",
            "Step 1: Filter dept = 'Eng' leaving salaries 90, 90, 75. Step 2: DENSE_RANK() assigns 1 to both 90s and 2 to 75 (no gap after ties). Step 3: One row has drk = 2, so COUNT(*) returns 1. Conclusion: 1.",
            base_tags + ["sql", "code-output"],
        ),
        _co(
            "In TCS Digital SQL Aggregation Trace (Round 5), what exact value does this SQLite HAVING and DISTINCT query return?",
            "Database and SQL",
            "SQL Queries",
            "Advanced",
            "sql",
            (
                "CREATE TABLE orders (oid INT, cid INT, amt INT);\n"
                "INSERT INTO orders VALUES (1, 10, 200), (2, 10, 300), (3, 20, 150), (4, 30, 400), (5, 30, 250);\n"
                "SELECT SUM(total_amt) FROM (\n"
                "    SELECT cid, SUM(amt) AS total_amt\n"
                "    FROM orders\n"
                "    GROUP BY cid\n"
                "    HAVING SUM(amt) >= 500\n"
                ") sub;"
            ),
            ("650", "1150", "1300", "500"),
            "b",
            "Step 1: Group totals by cid: cid 10 -> 500, cid 20 -> 150, cid 30 -> 650. Step 2: HAVING SUM(amt) >= 500 keeps cid 10 (500) and cid 30 (650). Step 3: Outer SUM(total_amt) = 500 + 650 = 1150. Conclusion: 1150.",
            base_tags + ["sql", "code-output"],
        ),
        _sa(
            "In TCS Prime Tree Height Analysis, what is the minimum possible number of nodes in an AVL (height-balanced binary) tree of height 4 (where a single-node tree has height 0)? Enter the exact integer value.",
            "Data Structures and Algorithms",
            "Trees and BST",
            "Advanced",
            ["12"],
            "Step 1: Let N(h) be the minimum nodes in an AVL tree of height h, with N(0) = 1, N(1) = 2, and N(h) = 1 + N(h - 1) + N(h - 2). Step 2: N(2) = 1 + 2 + 1 = 4. Step 3: N(3) = 1 + 4 + 2 = 7. Step 4: N(4) = 1 + 7 + 4 = 12.",
            base_tags + ["trees", "short-answer"],
        ),
        _sa(
            "In TCS Digital OS Scheduling, three processes P1, P2, P3 arrive at t = 0 with CPU burst times 9, 3, and 6 ms respectively. What is the average waiting time (in ms) under non-preemptive Shortest Job First (SJF) scheduling? Enter the exact integer value.",
            "Computer Science Fundamentals",
            "Operating Systems",
            "Advanced",
            ["4"],
            "Step 1: SJF runs shortest bursts first: P2 (3 ms), then P3 (6 ms), then P1 (9 ms). Step 2: Waiting times: P2 = 0 ms, P3 = 3 ms, P1 = 3 + 6 = 9 ms. Step 3: Average waiting time = (0 + 3 + 9) / 3 = 12 / 3 = 4 ms.",
            base_tags + ["operating-systems", "short-answer"],
        ),
        _sa(
            "In TCS Prime Complexity Analysis, using the Master Theorem for T(n) = 4T(n/2) + n^2, express the tight asymptotic bound in Big-O notation (for example, O(n log n) or O(n^2 log n)).",
            "Data Structures and Algorithms",
            "Asymptotic Analysis",
            "Advanced",
            ["O(n^2 log n)", "O(n^2 log(n))", "Theta(n^2 log n)"],
            "Step 1: Here a = 4, b = 2, so n^(log_b a) = n^(log_2 4) = n^2. Step 2: Since f(n) = n^2 matches n^(log_b a), Master Theorem Case 2 applies. Step 3: Multiply by log n to obtain O(n^2 log n).",
            base_tags + ["complexity", "short-answer"],
        ),
    ]
    return {
        "title": "TCS Round 5: Digital & Prime — Advanced Coding DSA & Tech Interview",
        "slug": "tcs-round-5-digital-prime-interview",
        "description": (
            "Targets TCS Digital and TCS Prime technical interviews (zero negative marking): "
            "linked lists, trees, graphs, dynamic programming, greedy algorithms, SQL window & aggregate queries, "
            "OS scheduling/deadlocks/paging, and TCP/IP subnetting."
        ),
        "category": round_cat,
        "difficulty": "Advanced",
        "duration_minutes": 40,
        "passing_percentage": 50.0,
        "company": "TCS",
        "round_number": 5,
        "round_label": "Round 5 · Digital & Prime Tech Interview",
        "display_order": 305,
        "questions": questions,
    }


# ---------------------------------------------------------------------------
# COCUBE TESTS (5 Modules, 110 Questions, negative_marks=0.0)
# ---------------------------------------------------------------------------


def _cocubes_m1_quant_di() -> dict:
    cat = "Quantitative Aptitude"
    base_tags = ["cocubes", "cocube-tests", "module-1", "quantitative-aptitude"]
    questions = [
        _sc(
            "In CoCubes Quantitative Aptitude, a candidate scores 32% in an exam and fails by 28 marks, while another candidate scores 46% and obtains 28 marks above the passing score. What are the maximum marks of the exam?",
            cat,
            "Percentages",
            "Beginner",
            ("350", "400", "450", "500"),
            "b",
            "Step 1: Let maximum marks be M. Passing marks = 0.32M + 28 = 0.46M - 28. Step 2: Rearranging gives 0.14M = 56. Step 3: M = 56 / 0.14 = 400. Conclusion: 400 marks.",
            base_tags + ["percentages"],
        ),
        _sc(
            "In CoCubes Commercial Arithmetic, a retailer marks an article 40% above cost price and then offers a 25% discount on the marked price. What is the overall profit percentage?",
            cat,
            "Profit and Loss",
            "Beginner",
            ("5% profit", "10% profit", "15% profit", "5% loss"),
            "a",
            "Step 1: Assume cost price CP = 100. Step 2: Marked price MP = 100 * 1.40 = 140. Step 3: Selling price SP = 140 * (1 - 0.25) = 140 * 0.75 = 105. Step 4: Profit = 105 - 100 = 5%. Conclusion: 5% profit.",
            base_tags + ["profit-loss"],
        ),
        _sc(
            "In CoCubes Simple Interest, a sum of money doubles itself in 8 years at simple interest. In how many years will the same sum become 5 times itself at the same annual rate?",
            cat,
            "Simple and Compound Interest",
            "Beginner",
            ("24 years", "32 years", "36 years", "40 years"),
            "b",
            "Step 1: Doubling adds 100% of principal as interest in 8 years (rate = 12.5% per year). Step 2: Becoming 5 times itself requires adding 400% of principal as interest. Step 3: Time = 4 * 8 = 32 years. Conclusion: 32 years.",
            base_tags + ["simple-interest"],
        ),
        _sc(
            "In CoCubes Ratios & Proportions, Rs. 9,100 is divided among X, Y, and Z such that 2X = 3Y = 4Z. What is Z's share?",
            cat,
            "Ratios and Proportions",
            "Beginner",
            ("Rs. 1,800", "Rs. 2,100", "Rs. 2,800", "Rs. 4,200"),
            "b",
            "Step 1: Set 2X = 3Y = 4Z = 12k, giving X = 6k, Y = 4k, Z = 3k. Step 2: Sum = 6k + 4k + 3k = 13k = 9100, so k = 700. Step 3: Z's share = 3 * 700 = Rs. 2,100. Conclusion: Rs. 2,100.",
            base_tags + ["ratios"],
        ),
        _sc(
            "In CoCubes Algebra, if x + (1 / x) = 5, what is the value of x^3 + (1 / x^3)?",
            cat,
            "Algebra",
            "Beginner",
            ("110", "115", "125", "140"),
            "a",
            "Step 1: Use the identity x^3 + 1/x^3 = (x + 1/x)^3 - 3(x + 1/x). Step 2: Substitute x + 1/x = 5: 5^3 - 3(5) = 125 - 15 = 110. Conclusion: 110.",
            base_tags + ["algebra"],
        ),
        _sc(
            "In CoCubes Linear Equations, 4 pens and 3 notebooks cost Rs. 110, while 3 pens and 4 notebooks cost Rs. 135. What is the combined cost of 1 pen and 1 notebook?",
            cat,
            "Algebra",
            "Beginner",
            ("Rs. 30", "Rs. 35", "Rs. 40", "Rs. 45"),
            "b",
            "Step 1: Add the two equations: (4p + 3n) + (3p + 4n) = 110 + 135, giving 7p + 7n = 245. Step 2: Divide both sides by 7: p + n = 35. Conclusion: Rs. 35.",
            base_tags + ["algebra"],
        ),
        _sc(
            "In CoCubes LCM Applications, three network beacons blink at intervals of 24 seconds, 36 seconds, and 54 seconds. If all three blink together at 10:00:00 AM, when will they next blink together?",
            cat,
            "HCF and LCM",
            "Beginner",
            ("10:02:24 AM", "10:03:12 AM", "10:03:36 AM", "10:04:12 AM"),
            "c",
            "Step 1: Compute LCM(24, 36, 54). Prime factorizations: 24 = 2^3 * 3, 36 = 2^2 * 3^2, 54 = 2 * 3^3. Step 2: LCM = 2^3 * 3^3 = 8 * 27 = 216 seconds. Step 3: 216 seconds = 3 minutes and 36 seconds, so next simultaneous blink is 10:03:36 AM. Conclusion: 10:03:36 AM.",
            base_tags + ["hcf-lcm"],
        ),
        _sc(
            "In CoCubes Logarithms, evaluate log2(32) + log3(81) - log5(125).",
            cat,
            "Logarithms",
            "Beginner",
            ("4", "5", "6", "7"),
            "c",
            "Step 1: log2(2^5) = 5. Step 2: log3(3^4) = 4. Step 3: log5(5^3) = 3. Step 4: 5 + 4 - 3 = 6. Conclusion: 6.",
            base_tags + ["logarithms"],
        ),
        _sc(
            "In CoCubes Probability, a single card is drawn at random from a standard 52-card deck. What is the probability that it is either a King or a Heart?",
            cat,
            "Probability",
            "Beginner",
            ("1/4", "4/13", "17/52", "15/52"),
            "b",
            "Step 1: There are 4 Kings and 13 Hearts, with 1 card (King of Hearts) counted in both. Step 2: P(King or Heart) = (4 + 13 - 1) / 52 = 16 / 52 = 4 / 13. Conclusion: 4/13.",
            base_tags + ["probability"],
        ),
        _sc(
            "In CoCubes Permutations, how many distinct 4-digit even numbers can be formed using the digits {1, 2, 3, 4, 5} without repetition?",
            cat,
            "Permutations and Combinations",
            "Beginner",
            ("24", "36", "48", "60"),
            "c",
            "Step 1: For the number to be even, the units digit must be 2 or 4 (2 choices). Step 2: The remaining 3 places are filled from the remaining 4 digits in 4 * 3 * 2 = 24 ways. Step 3: Total = 2 * 24 = 48. Conclusion: 48.",
            base_tags + ["permutations-combinations"],
        ),
        _sc(
            "In CoCubes Geometry, using pi = 22/7, if the area of a circle is 154 cm^2, what is its circumference?",
            cat,
            "Geometry and Mensuration",
            "Beginner",
            ("22 cm", "33 cm", "44 cm", "66 cm"),
            "c",
            "Step 1: Area = (22/7) * r^2 = 154, so r^2 = 154 * 7 / 22 = 49, giving r = 7 cm. Step 2: Circumference = 2 * (22/7) * 7 = 44 cm. Conclusion: 44 cm.",
            base_tags + ["geometry"],
        ),
        _sc(
            "In CoCubes Mensuration, a rectangular plot has a perimeter of 68 meters and a diagonal of 26 meters. What is the area of the plot?",
            cat,
            "Geometry and Mensuration",
            "Beginner",
            ("180 m^2", "220 m^2", "240 m^2", "260 m^2"),
            "c",
            "Step 1: 2(L + B) = 68 implies L + B = 34. Step 2: Diagonal gives L^2 + B^2 = 26^2 = 676. Step 3: Expand (L + B)^2 = L^2 + B^2 + 2LB: 34^2 = 1156 = 676 + 2LB, so 2LB = 480 and LB = 240 m^2. Conclusion: 240 m^2.",
            base_tags + ["mensuration"],
        ),
        _sc(
            "In CoCubes Work & Chain Rule, 12 pumps working 6 hours per day can drain a reservoir in 15 days. How many hours per day must 9 pumps work to drain the same reservoir in 12 days?",
            cat,
            "Time and Work",
            "Beginner",
            ("8 hours/day", "9 hours/day", "10 hours/day", "12 hours/day"),
            "c",
            "Step 1: Total pump-hours required = 12 * 6 * 15 = 1,080. Step 2: Set 9 * h * 12 = 1,080, so 108h = 1,080. Step 3: h = 10 hours/day. Conclusion: 10 hours/day.",
            base_tags + ["time-work"],
        ),
        _sc(
            "In CoCubes Speed & Distance, walking at 3/4 of his usual speed, a commuter reaches his office 15 minutes late. What is his usual travel time?",
            cat,
            "Speed, Time and Distance",
            "Beginner",
            ("35 minutes", "45 minutes", "50 minutes", "60 minutes"),
            "b",
            "Step 1: Speed and time are inversely proportional for fixed distance, so new time = (4/3) * T. Step 2: Extra time = (4/3)T - T = (1/3)T = 15 minutes. Step 3: T = 45 minutes. Conclusion: 45 minutes.",
            base_tags + ["speed-distance"],
        ),
        _sc(
            "In CoCubes Data Interpretation, annual campus hires at a firm were 320 in 2021, 400 in 2022, 360 in 2023, and 520 in 2024. What is the percentage growth in hires from 2021 to 2024?",
            cat,
            "Data Interpretation",
            "Beginner",
            ("50.0%", "57.5%", "62.5%", "65.0%"),
            "c",
            "Step 1: Absolute increase from 2021 to 2024 = 520 - 320 = 200. Step 2: Percentage growth = (200 / 320) * 100 = 0.625 * 100 = 62.5%. Conclusion: 62.5%.",
            base_tags + ["data-interpretation"],
        ),
        _sc(
            "In CoCubes Budget DI, an engineer's monthly income of Rs. 60,000 is allocated as Rent 35%, Food 25%, Transport 15%, and Savings 25%. How much more is spent on Rent than on Transport?",
            cat,
            "Data Interpretation",
            "Beginner",
            ("Rs. 9,000", "Rs. 12,000", "Rs. 15,000", "Rs. 21,000"),
            "b",
            "Step 1: Percentage difference = 35% - 15% = 20%. Step 2: 20% of Rs. 60,000 = 0.20 * 60000 = Rs. 12,000. Conclusion: Rs. 12,000.",
            base_tags + ["data-interpretation"],
        ),
        _sc(
            "In CoCubes Production DI, Plant A produced 450, 500, and 550 units in Jan, Feb, and Mar, while Plant B produced 420, 510, and 630 units in the same months. By how many units does Plant B's monthly average exceed Plant A's?",
            cat,
            "Data Interpretation",
            "Beginner",
            ("15 units", "20 units", "25 units", "30 units"),
            "b",
            "Step 1: Plant A average = (450 + 500 + 550) / 3 = 1500 / 3 = 500 units. Step 2: Plant B average = (420 + 510 + 630) / 3 = 1560 / 3 = 520 units. Step 3: Difference = 520 - 500 = 20 units. Conclusion: 20 units.",
            base_tags + ["data-interpretation"],
        ),
        _sc(
            "In CoCubes Pie Chart DI, a college's 720 engineering students are distributed by central angles: CSE = 150 deg, ECE = 90 deg, ME = 72 deg, and Civil = 48 deg. How many students are enrolled in CSE?",
            cat,
            "Data Interpretation",
            "Beginner",
            ("240", "280", "300", "320"),
            "c",
            "Step 1: A full circle is 360 degrees. Step 2: CSE students = (150 / 360) * 720 = 150 * 2 = 300. Conclusion: 300 students.",
            base_tags + ["data-interpretation"],
        ),
        _sc(
            "In CoCubes Growth Comparison DI, a company's annual revenue rose from Rs. 80 Cr in 2022 to Rs. 100 Cr in 2023, and then to Rs. 120 Cr in 2024. How did the percentage growth rate in 2023 compare with 2024?",
            cat,
            "Data Interpretation",
            "Beginner",
            (
                "Both years had the exact same 25% growth rate",
                "2023 growth (25%) was 5 percentage points higher than 2024 growth (20%)",
                "2024 growth (25%) was 5 percentage points higher than 2023 growth (20%)",
                "2023 growth (20%) was equal to 2024 growth (20%)",
            ),
            "b",
            "Step 1: 2023 growth = ((100 - 80) / 80) * 100 = 25%. Step 2: 2024 growth = ((120 - 100) / 100) * 100 = 20%. Step 3: Therefore, 2023 growth was 5 percentage points higher than 2024. Conclusion: Option b.",
            base_tags + ["data-interpretation"],
        ),
        _ms(
            "In CoCubes Quadratic Equations, consider x^2 - 7x + 12 = 0. Which of the following statements are TRUE? Select all that apply.",
            cat,
            "Algebra",
            "Beginner",
            (
                "The sum of the roots is 7.",
                "The product of the roots is 12.",
                "The sum of the squares of the roots is 25.",
                "Both roots are prime numbers.",
            ),
            ["a", "b", "c"],
            "Step 1: Factoring gives (x - 3)(x - 4) = 0, so the roots are 3 and 4. Step 2: Sum = 3 + 4 = 7 (a is true); Product = 3 * 4 = 12 (b is true); Sum of squares = 9 + 16 = 25 (c is true). Step 3: 4 is composite, not prime (d is false). Conclusion: Options a, b, and c.",
            base_tags + ["algebra", "multiple-select"],
        ),
        _ms(
            "In CoCubes Number Divisibility, which of the following integers are divisible by 36 (both 4 and 9)? Select all that apply.",
            cat,
            "Number System",
            "Beginner",
            ("4,536", "7,128", "6,246", "8,312"),
            ["a", "b"],
            "Step 1: Divisibility by 36 requires divisibility by 4 (last two digits divisible by 4) and 9 (digit sum divisible by 9). Step 2: 4,536 -> 36 div by 4, sum 18 div by 9 (valid). Step 3: 7,128 -> 28 div by 4, sum 18 div by 9 (valid). Step 4: 6,246 fails 4 (46 not div by 4); 8,312 fails 9 (sum = 14). Conclusion: Options a and b.",
            base_tags + ["divisibility", "multiple-select"],
        ),
        _sa(
            "In CoCubes Ratio Chains, if a : b = 2 : 3, b : c = 4 : 5, and c = 30, find the value of (a + b + c). Enter the exact integer value.",
            cat,
            "Ratios and Proportions",
            "Beginner",
            ["70"],
            "Step 1: Equalize b across both ratios: a : b = 8 : 12 and b : c = 12 : 15, so a : b : c = 8 : 12 : 15. Step 2: Since c = 30 = 15 * 2, multiplier is 2, giving a = 16 and b = 24. Step 3: a + b + c = 16 + 24 + 30 = 70.",
            base_tags + ["ratios", "short-answer"],
        ),
        _sa(
            "In CoCubes Compound Interest, calculate the compound interest (in rupees) on Rs. 8,000 for 2 years at 15% per annum compounded annually. Enter the exact integer value.",
            cat,
            "Simple and Compound Interest",
            "Beginner",
            ["2580"],
            "Step 1: Amount = 8000 * (1.15)^2 = 8000 * 1.3225 = 10,580. Step 2: Compound Interest = 10,580 - 8,000 = 2,580.",
            base_tags + ["compound-interest", "short-answer"],
        ),
        _sa(
            "In CoCubes Modular Arithmetic, what is the smallest integer greater than 20 that leaves a remainder of 3 when divided by 8, 12, and 16? Enter the exact integer value.",
            cat,
            "HCF and LCM",
            "Beginner",
            ["51"],
            "Step 1: Compute LCM(8, 12, 16) = 48. Step 2: Any number leaving remainder 3 has the form 48k + 3. Step 3: For k = 1, 48(1) + 3 = 51, which is the smallest such integer greater than 20.",
            base_tags + ["hcf-lcm", "short-answer"],
        ),
        _sa(
            "In CoCubes Sample Space Counting, two fair coins and one fair six-sided die are tossed together once. How many distinct outcomes are in the sample space? Enter the exact integer value.",
            cat,
            "Probability",
            "Beginner",
            ["24"],
            "Step 1: By the multiplication principle, Coin 1 has 2 outcomes, Coin 2 has 2 outcomes, and the die has 6 outcomes. Step 2: Total outcomes = 2 * 2 * 6 = 24.",
            base_tags + ["probability", "short-answer"],
        ),
    ]
    return {
        "title": "CoCubes Module 1: Quantitative Aptitude & Data Interpretation",
        "slug": "cocubes-module-1-quantitative-aptitude",
        "description": (
            "Covers the Aon CoCubes Quantitative Aptitude & Data Interpretation module (zero negative marking): "
            "arithmetic, algebra, logarithms, geometry, probability, permutations, and chart/table DI."
        ),
        "category": cat,
        "difficulty": "Beginner",
        "duration_minutes": 30,
        "passing_percentage": 55.0,
        "company": "CoCubes",
        "round_number": 1,
        "round_label": "Module 1 · Quant & Data Interpretation",
        "display_order": 401,
        "questions": questions,
    }


def _cocubes_m2_reasoning_verbal() -> dict:
    cat = "Logical Reasoning"
    base_tags = ["cocubes", "cocube-tests", "module-2", "reasoning-verbal"]
    questions = [
        _sc(
            "In CoCubes Number Series, identify the missing number: 4, 13, 28, 49, 76, ?",
            cat,
            "Number Series",
            "Beginner",
            ("105", "109", "112", "115"),
            "b",
            "Step 1: Compute first differences: 13-4 = 9, 28-13 = 15, 49-28 = 21, 76-49 = 27. Step 2: Differences increase by +6 each step, so next difference = 27 + 6 = 33. Step 3: 76 + 33 = 109. Conclusion: 109.",
            base_tags + ["number-series"],
        ),
        _sc(
            "In CoCubes Verbal Analogies, complete the relationship: 'Compiler : Executable :: Interpreter : ?'",
            cat,
            "Verbal Analogies",
            "Beginner",
            ("Assembly code", "Direct runtime execution", "Static linker", "Header file"),
            "b",
            "Step 1: A compiler translates source code into a standalone executable output. Step 2: An interpreter translates and performs direct runtime execution line by line without emitting a standalone binary. Conclusion: Option b.",
            base_tags + ["analogies"],
        ),
        _sc(
            "In CoCubes Odd One Out, pick the letter cluster that does NOT follow the rule shared by the other three: ACEG, MOQS, DFHJ, PRTU.",
            cat,
            "Odd One Out",
            "Beginner",
            ("ACEG", "MOQS", "DFHJ", "PRTU"),
            "d",
            "Step 1: Check alphabet step differences: A(+2)C(+2)E(+2)G, M(+2)O(+2)Q(+2)S, D(+2)F(+2)H(+2)J. Step 2: In PRTU, P(16)->R(18)->T(20)->U(21) ends with +1 instead of +2. Conclusion: PRTU.",
            base_tags + ["odd-one-out"],
        ),
        _sc(
            "In CoCubes Blood Relations, A is the mother of B. C is the son of A. D is the brother of E. E is the daughter of B. How is D related to A?",
            cat,
            "Blood Relations",
            "Beginner",
            ("Son", "Grandson", "Nephew", "Brother"),
            "b",
            "Step 1: E is the daughter of B, and D is E's brother, so D is B's son. Step 2: A is the mother of B, making A the grandmother of D and D the grandson of A. Conclusion: Grandson.",
            base_tags + ["blood-relations"],
        ),
        _sc(
            "In CoCubes Direction Sense, a drone flies 8 km North, turns left and flies 6 km, then turns left again and flies 8 km. How far is it from the launch pad?",
            cat,
            "Direction Sense",
            "Beginner",
            ("6 km West", "6 km East", "14 km North", "10 km North-West"),
            "a",
            "Step 1: Launch at (0, 0). 8 km North -> (0, 8). Step 2: Turn left (West) 6 km -> (-6, 8). Step 3: Turn left (South) 8 km -> (-6, 0). Conclusion: 6 km West.",
            base_tags + ["direction-sense"],
        ),
        _sc(
            "In CoCubes Seating Logic, five friends L, M, N, O, and P sit on a bench facing North. M is to the immediate left of N. P is at the right end. O sits between N and P. Who sits in the exact middle?",
            cat,
            "Seating Arrangement",
            "Beginner",
            ("L", "M", "N", "O"),
            "c",
            "Step 1: Rightmost seat 5 is P. Step 2: O sits between N and P, giving N(3), O(4), P(5). Step 3: M is immediately left of N(3), so M is at seat 2, leaving seat 1 for L. Order: L, M, N, O, P. Step 4: Middle seat 3 is N. Conclusion: N.",
            base_tags + ["seating-arrangement"],
        ),
        _sc(
            "In CoCubes Spatial Cube Counting, a solid 4 cm x 4 cm x 4 cm wooden cube is painted blue on all six faces and then cut into 64 identical 1 cm x 1 cm x 1 cm smaller cubes. How many smaller cubes have ZERO painted faces?",
            cat,
            "Spatial Reasoning",
            "Beginner",
            ("4", "8", "12", "24"),
            "b",
            "Step 1: Unpainted cubes lie strictly in the interior, forming an (n - 2)^3 sub-cube where n = 4. Step 2: (4 - 2)^3 = 2^3 = 8 cubes. Conclusion: 8.",
            base_tags + ["spatial-reasoning"],
        ),
        _sc(
            "In CoCubes Pattern Coding, if the word 'LOGIC' is coded as 'NQIKE' by shifting each letter uniformly, how is 'CLOUD' coded under the same shift rule?",
            cat,
            "Coding-Decoding",
            "Beginner",
            ("ENQVE", "ENQWF", "EMQWF", "FOQWF"),
            "b",
            "Step 1: Compare LOGIC and NQIKE letter by letter: L+2=N, O+2=Q, G+2=I, I+2=K, C+2=E. Every letter shifts forward by +2. Step 2: Apply +2 to CLOUD: C->E, L->N, O->Q, U->W, D->F. Conclusion: ENQWF.",
            base_tags + ["coding-decoding"],
        ),
        _sc(
            "In CoCubes Subject-Verb Agreement, choose the grammatically correct option to complete: 'A cluster of high-availability nodes _____ deployed across three regions every quarter.'",
            cat,
            "Verbal Usage",
            "Beginner",
            ("are", "is", "were", "have been"),
            "b",
            "Step 1: The head noun of the subject phrase is the singular collective noun 'A cluster' (not 'nodes', which is inside the prepositional phrase 'of high-availability nodes'). Step 2: Combined with the habitual marker 'every quarter', simple present singular 'is' is required. Conclusion: is.",
            base_tags + ["verbal-grammar"],
        ),
        _sc(
            "In CoCubes Tense Consistency, identify the error segment: 'By the time the patch reached production (A) / the monitoring alert has already triggered (B) / three escalation tickets (C) / on the on-call dashboard. (D)'",
            cat,
            "Verbal Usage",
            "Beginner",
            ("Segment A", "Segment B", "Segment C", "Segment D"),
            "b",
            "Step 1: 'By the time the patch reached...' establishes a past reference point ('reached'). Step 2: An action completed prior to a past point requires past perfect ('had already triggered'), not present perfect ('has already triggered'). Conclusion: Segment B.",
            base_tags + ["verbal-grammar"],
        ),
        _sc(
            "In CoCubes Prepositional Usage, fill in the blank: 'This legacy module is incompatible _____ the updated authentication protocol.'",
            cat,
            "Verbal Usage",
            "Beginner",
            ("from", "with", "against", "over"),
            "b",
            "Step 1: The adjective 'incompatible' idiomatically pairs with the preposition 'with' (just like 'compatible with'). Conclusion: with.",
            base_tags + ["verbal-usage"],
        ),
        _sc(
            "In CoCubes Synonym Selection, choose the word closest in meaning to 'PRAGMATIC' in: 'The architect proposed a pragmatic migration plan.'",
            cat,
            "Verbal Usage",
            "Beginner",
            ("Idealistic", "Practical", "Ambiguous", "Extravagant"),
            "b",
            "Step 1: 'Pragmatic' means dealing with things sensibly and realistically based on practical considerations. Step 2: 'Practical' is the direct synonym. Conclusion: Practical.",
            base_tags + ["vocabulary"],
        ),
        _sc(
            "In CoCubes Antonym Selection, choose the word most nearly OPPOSITE in meaning to 'VERBOSE'.",
            cat,
            "Verbal Usage",
            "Beginner",
            ("Wordy", "Concise", "Elaborate", "Redundant"),
            "b",
            "Step 1: 'Verbose' means using more words than needed. Step 2: 'Wordy', 'elaborate', and 'redundant' are near-synonyms, whereas 'concise' means brief and clear. Conclusion: Concise.",
            base_tags + ["vocabulary"],
        ),
        _sc(
            "In CoCubes Sentence Ordering, arrange segments 1-4 to form a clear sentence: (1) to detect anomalous spikes, (2) before users notice latency, (3) modern observability tools, (4) continuously sample request traces.",
            cat,
            "Verbal Usage",
            "Beginner",
            ("3-4-1-2", "3-1-4-2", "4-3-1-2", "1-3-4-2"),
            "a",
            "Step 1: Segment 3 introduces the subject ('modern observability tools'). Step 2: Segment 4 supplies the verb and object ('continuously sample request traces'). Step 3: Segment 1 states the purpose ('to detect anomalous spikes'), and Segment 2 adds the timing clause ('before users notice latency'). Conclusion: 3-4-1-2.",
            base_tags + ["para-jumbles"],
        ),
        _sc(
            "In CoCubes Reading Comprehension, read: 'Caching database queries in memory drastically reduces read latency, yet stale cache entries can surface outdated balances unless invalidation or short TTL policies are enforced.' Which statement is implied?",
            cat,
            "Verbal Usage",
            "Beginner",
            (
                "In-memory caching always guarantees strong data consistency without extra configuration.",
                "Short TTL or explicit invalidation helps mitigate stale reads introduced by caching.",
                "Caching slows down read operations when TTL policies are configured.",
                "Databases should never be queried when an in-memory cache is present.",
            ),
            "b",
            "Step 1: The passage notes caching improves latency but risks stale entries 'unless invalidation or short TTL policies are enforced'. Step 2: Thus TTL/invalidation is used to prevent stale data. Conclusion: Option b.",
            base_tags + ["reading-comprehension"],
        ),
        _ms(
            "In CoCubes Verbal Precision, which of the following sentences are free of dangling modifiers and grammatical errors? Select all that apply.",
            cat,
            "Verbal Usage",
            "Beginner",
            (
                "Having profiled the slow query, the engineer added a composite index.",
                "After reviewing the stack trace, the lead developer fixed the null check.",
                "Walking into the server room, the cooling fans sounded unusually loud.",
                "Because the build passed all checks, the release pipeline proceeded automatically.",
            ),
            ["a", "b", "d"],
            "Step 1: In (a), 'the engineer' is the subject who profiled the query (correct). Step 2: In (b), 'the lead developer' is the subject who reviewed the stack trace (correct). Step 3: In (c), 'the cooling fans' were not walking into the server room, creating a dangling modifier (incorrect). Step 4: In (d), cause and main clause align clearly with proper subject-verb agreement (correct). Conclusion: Options a, b, and d.",
            base_tags + ["verbal-grammar", "multiple-select"],
        ),
        _ms(
            "In CoCubes Logical Consistency, given 'If a server's CPU exceeds 90%, an alert fires. If an alert fires, the autoscaler adds an instance.' Which statements MUST follow logically? Select all that apply.",
            cat,
            "Logical Deduction",
            "Beginner",
            (
                "If a server's CPU exceeds 90%, the autoscaler adds an instance.",
                "If the autoscaler did not add an instance, the server's CPU did not exceed 90%.",
                "If an alert fired, the server's CPU must have exceeded 90%.",
                "If the autoscaler added an instance, an alert must have fired.",
            ),
            ["a", "b"],
            "Step 1: Chaining P -> Q and Q -> R yields P -> R (Option a is true). Step 2: The contrapositive of P -> R is not R -> not P (Option b is true). Step 3: Options c and d commit the converse fallacy (other triggers could fire alerts or scale instances). Conclusion: Options a and b.",
            base_tags + ["logical-deduction", "multiple-select"],
        ),
        _ms(
            "In CoCubes Word Classification, which of the following pairs share an 'Antonym' (opposite meaning) relationship? Select all that apply.",
            cat,
            "Verbal Usage",
            "Beginner",
            (
                "Transient : Permanent",
                "Lucid : Clear",
                "Scarcity : Abundance",
                "Prudent : Reckless",
            ),
            ["a", "c", "d"],
            "Step 1: Transient (temporary) vs Permanent are antonyms (a). Step 2: Lucid and Clear are synonyms (b is false). Step 3: Scarcity vs Abundance are antonyms (c). Step 4: Prudent vs Reckless are antonyms (d). Conclusion: Options a, c, and d.",
            base_tags + ["vocabulary", "multiple-select"],
        ),
        _sa(
            "In CoCubes Painted Cube Geometry, a 4 cm x 4 cm x 4 cm cube painted on all six faces is sliced into 64 unit cubes (1 cm each). How many unit cubes have EXACTLY TWO painted faces? Enter the exact integer value.",
            cat,
            "Spatial Reasoning",
            "Beginner",
            ["24"],
            "Step 1: Cubes with exactly two painted faces lie along the 12 edges excluding the 8 corners. Step 2: Each edge of length n = 4 has (n - 2) = 2 such cubes. Step 3: Total = 12 * 2 = 24.",
            base_tags + ["spatial-reasoning", "short-answer"],
        ),
        _sa(
            "In CoCubes Alphabet Positions, how many letters are strictly between the 8th letter from the left and the 7th letter from the right in the standard 26-letter English alphabet? Enter the exact integer value.",
            cat,
            "Alphabet Reasoning",
            "Beginner",
            ["11"],
            "Step 1: The 8th letter from the left is H (position 8). Step 2: The 7th letter from the right is at left-position 26 - 7 + 1 = 20 (letter T). Step 3: Letters strictly between positions 8 and 20 = 20 - 8 - 1 = 11.",
            base_tags + ["alphabet-reasoning", "short-answer"],
        ),
    ]
    return {
        "title": "CoCubes Module 2: Analytical Reasoning & Verbal Usage",
        "slug": "cocubes-module-2-reasoning-verbal",
        "description": (
            "Targets the Aon CoCubes Analytical Reasoning and English Usage modules (zero negative marking): "
            "series, analogies, blood relations, seating, painted-cube spatial logic, grammar, vocabulary, "
            "and reading comprehension."
        ),
        "category": cat,
        "difficulty": "Beginner",
        "duration_minutes": 25,
        "passing_percentage": 55.0,
        "company": "CoCubes",
        "round_number": 2,
        "round_label": "Module 2 · Reasoning & Verbal Usage",
        "display_order": 402,
        "questions": questions,
    }



def _cocubes_m3_cs_fundamentals() -> dict:
    round_cat = "Computer Science Fundamentals"
    base_tags = ["cocubes", "cocube-tests", "module-3", "computer-fundamentals"]
    questions = [
        _sc(
            "In CoCubes DBMS Fundamentals, what is the primary difference between a Candidate Key and a Super Key in a relational schema?",
            "Database and SQL",
            "Database Keys and Normalization",
            "Intermediate",
            (
                "A Super Key cannot contain NULL values, whereas a Candidate Key may contain NULLs",
                "A Candidate Key is a minimal Super Key with no redundant attributes",
                "A table can have multiple Super Keys but at most one Candidate Key",
                "A Candidate Key must always consist of a single integer column",
            ),
            "b",
            "Step 1: A Super Key is any set of attributes that uniquely identifies tuples in a relation. Step 2: A Candidate Key is a minimal Super Key, meaning removing any attribute destroys uniqueness. Step 3: A table can have multiple Candidate Keys, one of which is chosen as the Primary Key. Conclusion: Option b.",
            base_tags + ["dbms"],
        ),
        _sc(
            "In CoCubes Database Normalization, a relation in 2NF is guaranteed to be in 3NF only when which type of dependency is eliminated?",
            "Database and SQL",
            "Database Keys and Normalization",
            "Intermediate",
            (
                "Partial dependency of non-prime attributes on part of a composite key",
                "Transitive dependency of non-prime attributes on a candidate key via another non-prime attribute",
                "Multi-valued dependency between independent attributes",
                "Join dependency across four or more relations",
            ),
            "b",
            "Step 1: 2NF already eliminates partial dependencies on candidate keys. Step 2: 3NF further requires that no non-prime attribute depends transitively on a candidate key through another non-prime attribute. Conclusion: Option b.",
            base_tags + ["dbms"],
        ),
        _sc(
            "In CoCubes Relational Joins, if Table A has 5 rows and Table B has 4 rows with NO matching join keys between them, how many rows does A CROSS JOIN B return?",
            "Database and SQL",
            "SQL Joins",
            "Intermediate",
            ("0", "5", "9", "20"),
            "d",
            "Step 1: A CROSS JOIN computes the Cartesian product of every row in Table A with every row in Table B regardless of key matching. Step 2: Total rows = 5 * 4 = 20. Conclusion: 20.",
            base_tags + ["sql"],
        ),
        _sc(
            "In CoCubes DBMS Transactions, which ACID property ensures that once a transaction commits, its updates survive subsequent system crashes or power failures?",
            "Database and SQL",
            "ACID Transactions",
            "Intermediate",
            ("Atomicity", "Consistency", "Isolation", "Durability"),
            "d",
            "Step 1: Atomicity ensures all-or-nothing execution. Step 2: Consistency preserves integrity constraints. Step 3: Isolation shields concurrent transactions. Step 4: Durability guarantees committed changes persist permanently via write-ahead logs even after crashes. Conclusion: Durability.",
            base_tags + ["dbms"],
        ),
        _sc(
            "In CoCubes Operating Systems, what distinguishes threads of the same process from separate processes?",
            "Computer Science Fundamentals",
            "Operating Systems",
            "Intermediate",
            (
                "Threads of the same process share code, heap, and open files, whereas each thread keeps its own stack and registers",
                "Each thread inside a process gets a completely isolated virtual address space",
                "Processes share the same call stack while threads have separate heaps",
                "Context switching between two processes is faster because TLB flush is never needed",
            ),
            "a",
            "Step 1: Threads within one process share the process address space (code, data, heap, file descriptors) while maintaining private execution state (PC, registers, stack). Step 2: Separate processes maintain isolated virtual address spaces, making inter-process context switches heavier. Conclusion: Option a.",
            base_tags + ["operating-systems"],
        ),
        _sc(
            "In CoCubes OS Deadlock Avoidance, what is the primary purpose of Banker's Algorithm?",
            "Computer Science Fundamentals",
            "Operating Systems",
            "Intermediate",
            (
                "To detect and kill deadlocked processes after resource starvation occurs",
                "To verify before granting a resource request whether the resulting system state remains safe",
                "To allocate CPU time slices equally across multi-core threads",
                "To compress swapped memory pages on disk",
            ),
            "b",
            "Step 1: Banker's Algorithm models maximum declared resource needs and current allocations. Step 2: Before granting a request, it simulates the allocation and checks for a safe execution sequence; if none exists, the request waits. Conclusion: Option b.",
            base_tags + ["operating-systems"],
        ),
        _sc(
            "In CoCubes Virtual Memory, when a process accesses a virtual page whose valid-invalid bit is marked invalid in the page table (and the page resides on disk), what does the CPU hardware trigger?",
            "Computer Science Fundamentals",
            "Operating Systems",
            "Intermediate",
            ("A segmentation alignment warning", "A page fault trap into the OS kernel", "A TLB hit", "A direct DMA bypass"),
            "b",
            "Step 1: When the MMU inspects the page table entry and sees the present/valid bit is 0, it raises a page fault trap to the OS kernel. Step 2: The OS loads the missing page from backing store into a free frame, updates the page table, and restarts the instruction. Conclusion: Option b.",
            base_tags + ["operating-systems"],
        ),
        _sc(
            "In CoCubes CPU Scheduling, which anomaly occurs when a high-priority task blocks waiting for a lock held by a low-priority task that keeps getting preempted by medium-priority tasks?",
            "Computer Science Fundamentals",
            "Operating Systems",
            "Intermediate",
            ("Thrashing", "Priority inversion", "Belady's anomaly", "Internal fragmentation"),
            "b",
            "Step 1: Here a medium-priority task indirectly delays a high-priority task because the low-priority lock holder cannot run to release the mutex. Step 2: This phenomenon is priority inversion, typically solved via priority inheritance. Conclusion: Priority inversion.",
            base_tags + ["operating-systems"],
        ),
        _sc(
            "In CoCubes Computer Networks, which pair of default well-known TCP ports corresponds to HTTPS and SSH respectively?",
            "Computer Science Fundamentals",
            "Computer Networks",
            "Intermediate",
            ("80 and 21", "443 and 22", "443 and 25", "8080 and 23"),
            "b",
            "Step 1: HTTPS uses TCP port 443 (while plain HTTP uses 80). Step 2: SSH uses TCP port 22 (while FTP control uses 21, Telnet uses 23, and SMTP uses 25). Conclusion: 443 and 22.",
            base_tags + ["computer-networks"],
        ),
        _sc(
            "In CoCubes Networking Protocols, why is UDP preferred over TCP for real-time VoIP audio streaming?",
            "Computer Science Fundamentals",
            "Computer Networks",
            "Intermediate",
            (
                "UDP guarantees in-order packet delivery using three-way handshakes",
                "UDP avoids retransmission stalls and head-of-line blocking, minimizing end-to-end latency",
                "UDP encrypts voice payloads natively at the Transport Layer",
                "UDP automatically doubles router buffer sizes during congestion",
            ),
            "b",
            "Step 1: TCP enforces strict ordering and retransmits lost packets, causing jitter and head-of-line delays in live audio. Step 2: UDP transmits datagrams with minimal header overhead and no retransmission stalls, prioritizing low latency. Conclusion: Option b.",
            base_tags + ["computer-networks"],
        ),
        _sc(
            "In CoCubes OSI Architecture, which layer is responsible for logical IP addressing and packet routing across interconnected networks?",
            "Computer Science Fundamentals",
            "Computer Networks",
            "Intermediate",
            ("Data Link Layer (Layer 2)", "Network Layer (Layer 3)", "Transport Layer (Layer 4)", "Session Layer (Layer 5)"),
            "b",
            "Step 1: Layer 2 handles MAC framing on a local link. Step 2: Layer 3 (Network Layer) handles logical IP addresses and multi-hop packet routing across subnets. Step 3: Layer 4 handles end-to-end ports and reliability. Conclusion: Network Layer (Layer 3).",
            base_tags + ["computer-networks"],
        ),
        _sc(
            "In CoCubes IPv4 Addressing, which IPv4 block is reserved by RFC 1918 for private internal networks?",
            "Computer Science Fundamentals",
            "Computer Networks",
            "Intermediate",
            ("172.32.0.0/16", "192.168.0.0/16", "8.8.8.0/24", "128.0.0.0/8"),
            "b",
            "Step 1: RFC 1918 private IPv4 ranges are 10.0.0.0/8, 172.16.0.0/12 (172.16.0.0 to 172.31.255.255), and 192.168.0.0/16. Step 2: 172.32.0.0 falls outside /12, and 8.8.8.0/128.0.0.0 are public space. Conclusion: 192.168.0.0/16.",
            base_tags + ["computer-networks"],
        ),
        _sc(
            "In CoCubes OS Synchronization, what distinguishes a binary semaphore from a mutex in typical OS kernels?",
            "Computer Science Fundamentals",
            "Operating Systems",
            "Intermediate",
            (
                "A mutex enforces ownership so only the locking thread should unlock it, whereas a semaphore is a signaling mechanism usable across threads",
                "A mutex allows up to N concurrent threads inside a critical section, whereas a binary semaphore allows only 1",
                "Semaphores can only synchronize processes on different physical machines",
                "Mutexes do not block threads when contended",
            ),
            "a",
            "Step 1: Mutexes carry ownership semantics (the thread acquiring the lock releases it) and support priority inheritance. Step 2: Semaphores are generalized counters used for signaling (one thread can post/V while another waits/P). Conclusion: Option a.",
            base_tags + ["operating-systems"],
        ),
        _sc(
            "In CoCubes SQL Integrity, what happens when a column has a UNIQUE constraint (without NOT NULL) in standard SQL / SQLite?",
            "Database and SQL",
            "SQL Constraints",
            "Intermediate",
            (
                "Multiple NULL values are rejected because NULL equals NULL",
                "Multiple NULL values are permitted because NULL represents an unknown value, not equality",
                "The column automatically becomes the table's clustered PRIMARY KEY",
                "Inserting a NULL converts it silently into 0 or empty string",
            ),
            "b",
            "Step 1: Under SQL three-valued logic, NULL = NULL evaluates to UNKNOWN rather than TRUE. Step 2: Therefore, standard SQL and SQLite allow multiple NULL entries in a UNIQUE column unless NOT NULL is also specified. Conclusion: Option b.",
            base_tags + ["dbms", "sql"],
        ),
        _ms(
            "In CoCubes DBMS Normalization & Keys, which statements about relational schemas are TRUE? Select all that apply.",
            "Database and SQL",
            "Database Keys and Normalization",
            "Intermediate",
            (
                "Every relation in Boyce-Codd Normal Form (BCNF) is automatically in 3NF.",
                "A Foreign Key in a child table can reference a Candidate Key (not just the Primary Key) in the parent table.",
                "Every relation in 3NF is guaranteed to be free of all BCNF violations.",
                "Surrogate primary keys have no business meaning and remain stable when natural attributes change.",
            ),
            ["a", "b", "d"],
            "Step 1: BCNF is strictly stronger than 3NF, so every BCNF relation is in 3NF (a is true), while 3NF allows prime-attribute LHS dependencies that violate BCNF (c is false). Step 2: SQL allows FOREIGN KEY REFERENCES on any UNIQUE / Candidate Key (b is true). Step 3: Surrogate keys insulate joins from business-field edits (d is true). Conclusion: Options a, b, and d.",
            base_tags + ["dbms", "multiple-select"],
        ),
        _ms(
            "In CoCubes Operating Systems Memory, which statements about Paging and Segmentation are TRUE? Select all that apply.",
            "Computer Science Fundamentals",
            "Operating Systems",
            "Intermediate",
            (
                "Fixed-size paging eliminates external fragmentation in physical memory frames.",
                "Internal fragmentation can still occur in the last allocated page of a process under paging.",
                "Increasing page size always reduces internal fragmentation.",
                "A Translation Lookaside Buffer (TLB) caches recent virtual-to-physical page translations to speed up address lookup.",
            ),
            ["a", "b", "d"],
            "Step 1: Because all frames are equal size, any free frame fits any page, eliminating external fragmentation (a is true). Step 2: A process rarely fills its final page completely, causing internal fragmentation (b is true), and larger pages worsen internal fragmentation (c is false). Step 3: TLB caches recent page-table entries in fast associative hardware (d is true). Conclusion: Options a, b, and d.",
            base_tags + ["operating-systems", "multiple-select"],
        ),
        _ms(
            "In CoCubes Computer Networks, which statements accurately describe TCP vs UDP and DNS? Select all that apply.",
            "Computer Science Fundamentals",
            "Computer Networks",
            "Intermediate",
            (
                "TCP uses sequence numbers and acknowledgments to guarantee reliable, ordered byte-stream delivery.",
                "DNS typically uses UDP port 53 for standard small queries and falls back to TCP port 53 for large responses or zone transfers.",
                "TCP headers are smaller than UDP headers because TCP omits port numbers.",
                "HTTP/3 runs over QUIC on top of UDP rather than TCP.",
            ),
            ["a", "b", "d"],
            "Step 1: TCP ensures reliability and ordering via sequence numbers/ACKs (a is true). Step 2: DNS uses UDP/53 for quick lookups and TCP/53 for responses exceeding limits or AXFR zone transfers (b is true). Step 3: UDP header is 8 bytes while TCP minimum header is 20 bytes, and both carry source/dest ports (c is false). Step 4: HTTP/3 transports multiplexed streams over QUIC/UDP (d is true). Conclusion: Options a, b, and d.",
            base_tags + ["computer-networks", "multiple-select"],
        ),
        _ms(
            "In CoCubes SQL Operations, which SQL keywords/clauses can trigger sorting or grouping work internally during query execution? Select all that apply.",
            "Database and SQL",
            "SQL Queries",
            "Intermediate",
            ("ORDER BY", "GROUP BY", "DISTINCT", "LIMIT 5 without ORDER BY"),
            ["a", "b", "c"],
            "Step 1: ORDER BY explicitly sorts output rows (a). Step 2: GROUP BY and DISTINCT commonly execute via sort-based or hash-based aggregation/deduplication (b and c). Step 3: A bare LIMIT 5 without ORDER BY stops after scanning 5 rows without sorting (d is false). Conclusion: Options a, b, and c.",
            base_tags + ["sql", "multiple-select"],
        ),
        _ms(
            "In CoCubes Process States, which transitions are valid in a standard 5-state OS process model (New, Ready, Running, Blocked/Waiting, Terminated)? Select all that apply.",
            "Computer Science Fundamentals",
            "Operating Systems",
            "Intermediate",
            (
                "Running -> Ready (when time quantum expires or preempted)",
                "Running -> Blocked/Waiting (when requesting synchronous disk I/O)",
                "Blocked/Waiting -> Running (directly bypassing the Ready queue on I/O completion)",
                "Blocked/Waiting -> Ready (when the awaited I/O or lock becomes available)",
            ),
            ["a", "b", "d"],
            "Step 1: Preemption moves Running to Ready (a is true). Step 2: Blocking on I/O moves Running to Blocked (b is true). Step 3: When I/O completes, the process becomes Ready and awaits CPU dispatch—it cannot jump directly to Running while another process may hold the CPU (c is false, d is true). Conclusion: Options a, b, and d.",
            base_tags + ["operating-systems", "multiple-select"],
        ),
        _co(
            "In CoCubes DBMS SQL NULL Semantics (Module 3), what exact output does this SQLite query produce?",
            "Database and SQL",
            "SQL Queries",
            "Intermediate",
            "sql",
            (
                "CREATE TABLE scores (id INT, bonus INT);\n"
                "INSERT INTO scores VALUES (1, 10), (2, NULL), (3, 20), (4, NULL), (5, 30);\n"
                "SELECT COUNT(*) || ' | ' || COUNT(bonus) || ' | ' || SUM(bonus) FROM scores;"
            ),
            ("5 | 5 | 60", "5 | 3 | 60", "3 | 3 | 60", "5 | 3 | NULL"),
            "b",
            "Step 1: COUNT(*) counts all 5 rows regardless of NULLs -> 5. Step 2: COUNT(bonus) ignores the 2 NULL rows and counts 3 non-NULL rows -> 3. Step 3: SUM(bonus) ignores NULLs and sums 10 + 20 + 30 = 60. Conclusion: 5 | 3 | 60.",
            base_tags + ["sql", "code-output"],
        ),
        _co(
            "In CoCubes SQL Left Join Trace (Module 3), what exact count does this SQLite LEFT JOIN query output?",
            "Database and SQL",
            "SQL Joins",
            "Intermediate",
            "sql",
            (
                "CREATE TABLE depts (did INT, dname TEXT);\n"
                "CREATE TABLE staff (sid INT, did INT);\n"
                "INSERT INTO depts VALUES (1, 'CSE'), (2, 'ECE'), (3, 'ME');\n"
                "INSERT INTO staff VALUES (101, 1), (102, 1), (103, 2);\n"
                "SELECT COUNT(*) FROM depts d LEFT JOIN staff s ON d.did = s.did;"
            ),
            ("3", "4", "6", "9"),
            "b",
            "Step 1: Dept 1 matches 2 staff rows (101, 102). Step 2: Dept 2 matches 1 staff row (103). Step 3: Dept 3 has no staff match, but LEFT JOIN retains it once with NULLs for staff columns. Step 4: Total rows = 2 + 1 + 1 = 4. Conclusion: 4.",
            base_tags + ["sql", "code-output"],
        ),
        _co(
            "In CoCubes OS Page Replacement Trace (Module 3), what exact output (hit and fault counts) does this Python LRU simulator print?",
            "Computer Science Fundamentals",
            "Operating Systems",
            "Intermediate",
            "python",
            (
                "pages = [7, 0, 1, 2, 0, 3, 0, 4]\n"
                "cap = 3\n"
                "cache = []\n"
                "faults = 0\n"
                "hits = 0\n"
                "for p in pages:\n"
                "    if p in cache:\n"
                "        hits += 1\n"
                "        cache.remove(p)\n"
                "        cache.append(p)\n"
                "    else:\n"
                "        faults += 1\n"
                "        if len(cache) == cap:\n"
                "            cache.pop(0)\n"
                "        cache.append(p)\n"
                "print(f'{faults} {hits}')"
            ),
            ("5 3", "6 2", "7 1", "4 4"),
            "b",
            "Step 1: Trace [7,0,1,2,0,3,0,4] with cap=3: 7(F:[7]), 0(F:[7,0]), 1(F:[7,0,1]), 2(F:[0,1,2]), 0(H:[1,2,0]), 3(F:[2,0,3]), 0(H:[2,3,0]), 4(F:[3,0,4]). Step 2: Faults = 6, Hits = 2. Conclusion: Prints 6 2.",
            base_tags + ["python", "operating-systems", "code-output"],
        ),
        _sa(
            "In CoCubes IPv4 Subnetting, a network administrator divides a /24 network into 4 equal-sized subnets. What is the CIDR prefix length (integer after the slash, e.g. 26) of each subnet? Enter the exact integer value.",
            "Computer Science Fundamentals",
            "Computer Networks",
            "Intermediate",
            ["26", "/26"],
            "Step 1: Creating 4 = 2^2 equal subnets requires borrowing 2 bits from the host portion. Step 2: New prefix length = 24 + 2 = 26.",
            base_tags + ["computer-networks", "short-answer"],
        ),
        _sa(
            "In CoCubes Virtual Memory Calculation, a 32-bit virtual address system uses a page size of 4 KB (4096 bytes). How many bits are used for the page offset within a page? Enter the exact integer value.",
            "Computer Science Fundamentals",
            "Operating Systems",
            "Intermediate",
            ["12"],
            "Step 1: Page size = 4 KB = 4096 bytes = 2^12 bytes. Step 2: Addressing every byte inside a 2^12-byte page requires 12 offset bits (leaving 32 - 12 = 20 bits for the virtual page number).",
            base_tags + ["operating-systems", "short-answer"],
        ),
        _sa(
            "In CoCubes Relational Algebra, Relation R has degree 4 and cardinality 10, while Relation S has degree 3 and cardinality 6. What is the DEGREE (number of columns) of the Cartesian product R x S? Enter the exact integer value.",
            "Database and SQL",
            "Relational Model",
            "Intermediate",
            ["7"],
            "Step 1: In a Cartesian product R x S, the resulting schema concatenates all attributes of R and S, so degree(R x S) = degree(R) + degree(S) = 4 + 3 = 7 (while cardinality is 10 * 6 = 60).",
            base_tags + ["dbms", "short-answer"],
        ),
    ]
    return {
        "title": "CoCubes Module 3: Computer Fundamentals (OS, DBMS & Networks)",
        "slug": "cocubes-module-3-computer-fundamentals",
        "description": (
            "Covers the Aon CoCubes Computer Fundamentals module (zero negative marking): "
            "DBMS normalization, ACID, SQL NULLs/joins, OS threads, deadlocks, LRU paging, "
            "and OSI/TCP-IP networking with IPv4 subnetting."
        ),
        "category": round_cat,
        "difficulty": "Intermediate",
        "duration_minutes": 30,
        "passing_percentage": 55.0,
        "company": "CoCubes",
        "round_number": 3,
        "round_label": "Module 3 · Computer Fundamentals",
        "display_order": 403,
        "questions": questions,
    }


def _cocubes_m4_cse_domain() -> dict:
    round_cat = "Programming Fundamentals"
    base_tags = ["cocubes", "cocube-tests", "module-4", "cse-domain"]
    questions = [
        _sc(
            "In CoCubes C Dynamic Memory, what is the critical difference between malloc(n * sizeof(int)) and calloc(n, sizeof(int)) in C?",
            "Programming Fundamentals",
            "C Dynamic Memory",
            "Intermediate",
            (
                "malloc zero-initializes memory whereas calloc leaves garbage bytes",
                "calloc zero-initializes the allocated memory whereas malloc leaves bytes uninitialized",
                "calloc allocates memory on the call stack rather than the heap",
                "malloc automatically frees memory when the function returns",
            ),
            "b",
            "Step 1: malloc(bytes) allocates uninitialized heap memory containing indeterminate values. Step 2: calloc(count, size) allocates count * size bytes on the heap and initializes every bit to zero. Conclusion: Option b.",
            base_tags + ["c-memory"],
        ),
        _sc(
            "In CoCubes C Memory Safety, what happens if a program calls free(ptr) on a heap pointer and subsequently dereferences ptr without reassigning it?",
            "Programming Fundamentals",
            "C Dynamic Memory",
            "Intermediate",
            (
                "It creates a dangling pointer dereference, resulting in undefined behavior",
                "The C runtime safely returns 0 on every read",
                "The compiler automatically reallocates the freed block",
                "It triggers a compile-time type mismatch error",
            ),
            "a",
            "Step 1: free(ptr) releases the heap block back to the allocator, turning ptr into a dangling pointer. Step 2: Reading or writing through a dangling pointer is undefined behavior; setting ptr = NULL immediately after free() avoids accidental reuse. Conclusion: Option a.",
            base_tags + ["c-memory"],
        ),
        _sc(
            "In CoCubes Java Collections, which statement best compares ArrayList and LinkedList in Java's standard library?",
            "Data Structures and Algorithms",
            "Java Collections",
            "Intermediate",
            (
                "ArrayList provides O(1) random index access via get(i), whereas LinkedList requires O(n) traversal",
                "LinkedList provides O(1) random index access via get(i), whereas ArrayList requires O(n)",
                "ArrayList cannot dynamically resize once created",
                "LinkedList uses contiguous CPU cache-friendly arrays internally",
            ),
            "a",
            "Step 1: ArrayList wraps a resizable contiguous array, enabling O(1) get(i). Step 2: LinkedList is a doubly linked list, requiring O(n) pointer traversal for arbitrary get(i). Conclusion: Option a.",
            base_tags + ["java-collections"],
        ),
        _sc(
            "In CoCubes Java Exceptions, which category of exceptions MUST be either caught in a try-catch block or declared in the method's throws clause?",
            "Programming Fundamentals",
            "Java Exceptions",
            "Intermediate",
            (
                "Unchecked RuntimeExceptions such as NullPointerException",
                "Checked exceptions such as IOException and SQLException",
                "JVM Errors such as OutOfMemoryError",
                "All subclasses of ArithmeticException",
            ),
            "b",
            "Step 1: Java enforces compile-time checking for checked exceptions (subclasses of Exception excluding RuntimeException), such as IOException. Step 2: RuntimeException and Error subclasses are unchecked. Conclusion: Option b.",
            base_tags + ["java-exceptions"],
        ),
        _sc(
            "In CoCubes Data Structures, which data structure uses two stacks (or a circular array) to efficiently support FIFO enqueue and dequeue in O(1) amortized time?",
            "Data Structures and Algorithms",
            "Stacks and Queues",
            "Intermediate",
            ("Priority Queue", "Queue", "Binary Search Tree", "Adjacency Matrix"),
            "b",
            "Step 1: A Queue enforces First-In, First-Out (FIFO) ordering. Step 2: Both a circular ring buffer and a two-stack queue achieve O(1) amortized enqueue and dequeue. Conclusion: Queue.",
            base_tags + ["stacks-queues"],
        ),
        _sc(
            "In CoCubes Sorting Complexity, which comparison-based sorting algorithm guarantees O(n log n) worst-case time complexity AND O(1) auxiliary space (in-place)?",
            "Data Structures and Algorithms",
            "Sorting Algorithms",
            "Intermediate",
            ("Merge Sort", "Quick Sort", "Heap Sort", "Counting Sort"),
            "c",
            "Step 1: Merge Sort is O(n log n) worst-case but uses O(n) auxiliary space for arrays. Step 2: Standard Quick Sort degrades to O(n^2) worst-case and uses O(log n) stack space. Step 3: Heap Sort runs in O(n log n) worst-case time and sorts in place using O(1) auxiliary space. Conclusion: Heap Sort.",
            base_tags + ["sorting"],
        ),
        _sc(
            "In CoCubes Tree Traversals, given the Pre-order traversal [A, B, D, E, C] and In-order traversal [D, B, E, A, C] of a binary tree, what is its Post-order traversal?",
            "Data Structures and Algorithms",
            "Trees and BST",
            "Intermediate",
            (
                "[D, E, B, C, A]",
                "[D, B, E, C, A]",
                "[E, D, B, C, A]",
                "[D, E, C, B, A]",
            ),
            "a",
            "Step 1: Pre-order starts with root A. In-order splits around A into left subtree [D, B, E] and right subtree [C]. Step 2: Pre-order for left subtree starts with root B, splitting [D, B, E] into left D and right E. Step 3: Post-order visits left, right, root: left subtree -> D, E, B; right subtree -> C; root -> A, yielding [D, E, B, C, A]. Conclusion: Option a.",
            base_tags + ["trees"],
        ),
        _sc(
            "In CoCubes Graph Representations, for a sparse graph with V = 10,000 vertices and E = 20,000 edges, which representation uses asymptotically less memory?",
            "Data Structures and Algorithms",
            "Graph Algorithms",
            "Intermediate",
            (
                "Adjacency Matrix requiring O(V^2) space",
                "Adjacency List requiring O(V + E) space",
                "Complete Incidence Matrix requiring O(V * E) space",
                "All three require identical O(V^2) space",
            ),
            "b",
            "Step 1: An adjacency matrix allocates V * V = 10^8 entries regardless of E. Step 2: An adjacency list stores only O(V + E) = ~30,000 entries, making it vastly more memory-efficient for sparse graphs. Conclusion: Option b.",
            base_tags + ["graphs"],
        ),
        _ms(
            "In CoCubes C++ & OOPs Principles, which statements about constructors and encapsulation are TRUE? Select all that apply.",
            "Programming Fundamentals",
            "OOPs Concepts",
            "Intermediate",
            (
                "A constructor has the same name as its class and specifies no return type, not even void.",
                "Encapsulation bundles data with methods and restricts direct external mutation via access modifiers.",
                "A private constructor prevents external callers from instantiating the class directly (useful in Singleton or factory classes).",
                "A class in Java or C++ can define at most one constructor.",
            ),
            ["a", "b", "c"],
            "Step 1: Constructors carry the class name with no return type (a is true). Step 2: Encapsulation hides internal representation behind controlled methods (b is true). Step 3: Private constructors restrict direct instantiation outside the class/friends (c is true). Step 4: Constructor overloading allows multiple constructors with distinct parameter lists (d is false). Conclusion: Options a, b, and c.",
            base_tags + ["oops", "multiple-select"],
        ),
        _ms(
            "In CoCubes Java Interfaces & Abstract Classes, which statements are VALID in Java 21? Select all that apply.",
            "Programming Fundamentals",
            "Java OOPs",
            "Intermediate",
            (
                "A class can implement multiple interfaces simultaneously.",
                "An interface can contain default methods with concrete bodies.",
                "A concrete class can extend two different abstract classes simultaneously.",
                "An abstract class can declare constructors that run when subclasses are instantiated.",
            ),
            ["a", "b", "d"],
            "Step 1: Java supports multiple interface implementation (a is true) and default interface methods since Java 8 (b is true). Step 2: Java prohibits multiple class inheritance (c is false). Step 3: Abstract classes can have constructors invoked via super() by subclasses (d is true). Conclusion: Options a, b, and d.",
            base_tags + ["java-oops", "multiple-select"],
        ),
        _ms(
            "In CoCubes Data Structure Complexities, which operations run in O(1) worst-case time? Select all that apply.",
            "Data Structures and Algorithms",
            "Asymptotic Analysis",
            "Intermediate",
            (
                "Inserting a node at the head of a singly linked list when a head pointer is maintained",
                "Peeking the minimum element of a Min-Heap",
                "Deleting an arbitrary element from the middle of a sorted array while preserving order",
                "Pushing onto a fixed-capacity array stack when it is not full",
            ),
            ["a", "b", "d"],
            "Step 1: Head insertion in a linked list updates two pointers in O(1) (a is true). Step 2: Min-Heap root holds the minimum at index 0, so peek is O(1) (b is true). Step 3: Deleting from a sorted array shifts O(n) elements (c is false). Step 4: Pushing onto a non-full array stack increments top and writes in O(1) (d is true). Conclusion: Options a, b, and d.",
            base_tags + ["complexity", "multiple-select"],
        ),
        _ms(
            "In CoCubes C Preprocessor Traps, why can #define SQ(x) x * x fail when invoked as SQ(2 + 3)? Select all that apply.",
            "Programming Fundamentals",
            "C Macros",
            "Intermediate",
            (
                "Macro substitution expands SQ(2 + 3) textually to 2 + 3 * 2 + 3.",
                "Due to operator precedence, 3 * 2 evaluates first, producing 2 + 6 + 3 = 11 instead of 25.",
                "The C compiler automatically wraps macro arguments in parentheses before substitution.",
                "Wrapping parameters and the whole expression as #define SQ(x) ((x) * (x)) fixes the precedence bug.",
            ),
            ["a", "b", "d"],
            "Step 1: Textual macro substitution produces 2 + 3 * 2 + 3 (a is true), which evaluates to 11 rather than 25 (b is true). Step 2: C does NOT auto-parenthesize macro args (c is false). Step 3: Writing ((x) * (x)) fixes precedence (d is true). Conclusion: Options a, b, and d.",
            base_tags + ["c-macros", "multiple-select"],
        ),
        _co(
            "In CoCubes C Macro Precedence (Module 4), what exact output does this C macro expansion snippet print?",
            "Programming Fundamentals",
            "C Macros",
            "Intermediate",
            "c",
            (
                "#include <stdio.h>\n"
                "#define MUL(a, b) a * b\n"
                "int main(void) {\n"
                "    int res = MUL(2 + 3, 4 + 1);\n"
                "    printf(\"%d\\n\", res);\n"
                "    return 0;\n"
                "}"
            ),
            ("25", "15", "17", "21"),
            "b",
            "Step 1: Textual substitution expands MUL(2 + 3, 4 + 1) to 2 + 3 * 4 + 1. Step 2: Multiplication has higher precedence than addition, so 3 * 4 = 12 executes first. Step 3: 2 + 12 + 1 = 15. Conclusion: Prints 15.",
            base_tags + ["c", "c-macros", "code-output"],
        ),
        _co(
            "In CoCubes C Dynamic Array Trace (Module 4), what exact output does this C calloc and pointer-offset program print?",
            "Programming Fundamentals",
            "C Dynamic Memory",
            "Intermediate",
            "c",
            (
                "#include <stdio.h>\n"
                "#include <stdlib.h>\n"
                "int main(void) {\n"
                "    int *buf = (int *)calloc(4, sizeof(int));\n"
                "    buf[1] = 12;\n"
                "    *(buf + 3) = buf[0] + buf[1] + 8;\n"
                "    printf(\"%d %d %d\\n\", buf[0], buf[2], buf[3]);\n"
                "    free(buf);\n"
                "    return 0;\n"
                "}"
            ),
            ("0 0 20", "0 12 20", "12 0 20", "0 0 8"),
            "a",
            "Step 1: calloc(4, sizeof(int)) zero-initializes all 4 integers: [0, 0, 0, 0]. Step 2: buf[1] = 12 -> [0, 12, 0, 0]. Step 3: *(buf + 3) = buf[3] = 0 + 12 + 8 = 20. Step 4: Printing buf[0], buf[2], buf[3] outputs 0 0 20. Conclusion: 0 0 20.",
            base_tags + ["c", "c-memory", "code-output"],
        ),
        _co(
            "In CoCubes C++ STL Stack & Queue (Module 4), what exact output does this C++ container reversal trace print?",
            "Data Structures and Algorithms",
            "Stacks and Queues",
            "Intermediate",
            "cpp",
            (
                "#include <iostream>\n"
                "#include <stack>\n"
                "#include <queue>\n"
                "int main() {\n"
                "    std::queue<int> q;\n"
                "    std::stack<int> st;\n"
                "    for (int x : {10, 20, 30, 40}) q.push(x);\n"
                "    while (!q.empty()) {\n"
                "        st.push(q.front());\n"
                "        q.pop();\n"
                "    }\n"
                "    std::cout << st.top() << \" \";\n"
                "    st.pop();\n"
                "    std::cout << st.top() << std::endl;\n"
                "    return 0;\n"
                "}"
            ),
            ("10 20", "40 30", "40 10", "30 20"),
            "b",
            "Step 1: Queue pops in FIFO order: 10, 20, 30, 40, pushing each onto stack st. Step 2: Bottom-to-top of st is [10, 20, 30, 40]. Step 3: First st.top() prints 40; after st.pop(), st.top() prints 30. Conclusion: Prints 40 30.",
            base_tags + ["cpp", "stacks-queues", "code-output"],
        ),
        _co(
            "In CoCubes Java Inheritance & Static Binding (Module 4), what exact output does this Java class-constructor and method-call snippet print?",
            "Programming Fundamentals",
            "Java OOPs",
            "Intermediate",
            "java",
            (
                "class Vehicle {\n"
                "    Vehicle() { System.out.print(\"V-\"); }\n"
                "    static String kind() { return \"Base\"; }\n"
                "}\n"
                "class Car extends Vehicle {\n"
                "    Car() { System.out.print(\"C-\"); }\n"
                "    static String kind() { return \"Car\"; }\n"
                "}\n"
                "public class Main {\n"
                "    public static void main(String[] args) {\n"
                "        Vehicle v = new Car();\n"
                "        System.out.println(v.kind());\n"
                "    }\n"
                "}"
            ),
            ("V-C-Car", "V-C-Base", "C-V-Base", "C-V-Car"),
            "b",
            "Step 1: new Car() invokes superclass constructor Vehicle() first ('V-') and then Car() ('C-'). Step 2: Static methods in Java are hidden, not overridden, and resolve by reference type (Vehicle), so v.kind() returns 'Base'. Conclusion: Prints V-C-Base.",
            base_tags + ["java", "java-oops", "code-output"],
        ),
        _co(
            "In CoCubes Java Collections Sorting (Module 4), what exact output does this Java HashSet and TreeSet size comparison print?",
            "Data Structures and Algorithms",
            "Java Collections",
            "Intermediate",
            "java",
            (
                "import java.util.*;\n"
                "public class Main {\n"
                "    public static void main(String[] args) {\n"
                "        List<Integer> list = Arrays.asList(5, 2, 5, 1, 2, 8);\n"
                "        Set<Integer> sorted = new TreeSet<>(list);\n"
                "        System.out.println(sorted.size() + \" \" + sorted.toString());\n"
                "    }\n"
                "}"
            ),
            ("6 [5, 2, 5, 1, 2, 8]", "4 [1, 2, 5, 8]", "4 [5, 2, 1, 8]", "6 [1, 2, 2, 5, 5, 8]"),
            "b",
            "Step 1: TreeSet implements Set (eliminating duplicates: 5 and 2 appear once) and SortedSet (storing elements in ascending natural order). Step 2: Unique sorted elements are [1, 2, 5, 8] with size 4. Conclusion: Prints 4 [1, 2, 5, 8].",
            base_tags + ["java", "java-collections", "code-output"],
        ),
        _sa(
            "In CoCubes Heap & Binary Tree Properties, what is the maximum number of nodes in a binary tree of height 5 (where the root node alone has height 0)? Enter the exact integer value.",
            "Data Structures and Algorithms",
            "Trees and BST",
            "Intermediate",
            ["63"],
            "Step 1: When the root is at height 0, a full binary tree of height h has 2^(h + 1) - 1 nodes. Step 2: For h = 5, maximum nodes = 2^6 - 1 = 64 - 1 = 63.",
            base_tags + ["trees", "short-answer"],
        ),
        _sa(
            "In CoCubes Postfix Evaluation, evaluate the Reverse Polish (postfix) expression: 6 2 3 + - 3 8 2 / + * . Enter the exact integer value.",
            "Data Structures and Algorithms",
            "Stacks and Queues",
            "Intermediate",
            ["7"],
            "Step 1: Scan left to right: push 6, 2, 3. '+' pops 2 and 3 -> pushes 5. '-' pops 6 and 5 -> pushes 6 - 5 = 1. Step 2: Push 3, 8, 2. '/' pops 8 and 2 -> pushes 8 / 2 = 4. '+' pops 3 and 4 -> pushes 3 + 4 = 7. Step 3: '*' pops 1 and 7 -> 1 * 7 = 7.",
            base_tags + ["stacks-queues", "short-answer"],
        ),
        _sa(
            "In CoCubes Sorting Analysis, what is the minimum number of adjacent swaps needed by Bubble Sort to sort the array [4, 2, 5, 1, 3] in ascending order? Enter the exact integer value.",
            "Data Structures and Algorithms",
            "Sorting Algorithms",
            "Intermediate",
            ["6"],
            "Step 1: The minimum adjacent swaps equal the number of inversions (pairs i < j with arr[i] > arr[j]). Step 2: Count inversions in [4, 2, 5, 1, 3]: (4,2), (4,1), (4,3) give 3; (2,1) gives 1; (5,1), (5,3) give 2. Step 3: Total inversions = 3 + 1 + 2 = 6 swaps.",
            base_tags + ["sorting", "short-answer"],
        ),
    ]
    return {
        "title": "CoCubes Module 4: CSE Domain — C/C++, Java OOPs & DSA",
        "slug": "cocubes-module-4-cse-domain",
        "description": (
            "Matches the Aon CoCubes CSE Domain Module (zero negative marking): "
            "C dynamic memory & macros, Java OOPs/exceptions/collections, stacks/queues, "
            "trees, sorting complexities, and graph representations."
        ),
        "category": round_cat,
        "difficulty": "Intermediate",
        "duration_minutes": 30,
        "passing_percentage": 50.0,
        "company": "CoCubes",
        "round_number": 4,
        "round_label": "Module 4 · CSE Domain",
        "display_order": 404,
        "questions": questions,
    }


def _cocubes_m5_coding_debugging() -> dict:
    cat = "Coding and Output Prediction"
    base_tags = ["cocubes", "cocube-tests", "module-5", "coding-debugging"]
    questions = [
        _sc(
            "In CoCubes Snippet Debugging, a binary search function computes mid = (low + high) / 2 and fails with an integer overflow on 32-bit signed ints when low + high > 2^31 - 1. Which expression prevents overflow while computing the exact same midpoint?",
            "Coding and Output Prediction",
            "Snippet Debugging",
            "Advanced",
            (
                "mid = (low - high) / 2",
                "mid = low + (high - low) / 2",
                "mid = (low * high) / 2",
                "mid = high + (high - low) / 2",
            ),
            "b",
            "Step 1: When low <= high and both are non-negative 32-bit ints, high - low cannot overflow. Step 2: Adding (high - low) / 2 to low produces the exact same mathematical floor((low + high)/2) without exceeding INT_MAX. Conclusion: Option b.",
            base_tags + ["debugging"],
        ),
        _sc(
            "In CoCubes Off-by-One Debugging, a developer writes for (int i = 0; i <= n; i++) sum += arr[i]; on an int arr[n] of length n. What bug does this introduce?",
            "Coding and Output Prediction",
            "Snippet Debugging",
            "Advanced",
            (
                "It skips arr[0], undercounting the sum by the first element",
                "It reads one element past the end at arr[n], causing out-of-bounds undefined behavior",
                "It loops infinitely whenever n > 0",
                "It divides sum by n instead of accumulating",
            ),
            "b",
            "Step 1: Valid zero-based indices for an array of length n are 0 through n - 1. Step 2: Using i <= n accesses arr[n] on the final iteration, an out-of-bounds read. Conclusion: Option b.",
            base_tags + ["debugging"],
        ),
        _sc(
            "In CoCubes Number Theory Logic, why does trial division for checking whether integer n > 1 is prime only need to test divisors d up to floor(sqrt(n))?",
            "Data Structures and Algorithms",
            "Number Theory",
            "Advanced",
            (
                "Because every prime number ends in 1, 3, 7, or 9",
                "Because if n = a * b is composite, at least one factor a or b must satisfy <= sqrt(n)",
                "Because factors larger than sqrt(n) are always even",
                "Because Euclidean GCD guarantees all divisors lie below log2(n)",
            ),
            "b",
            "Step 1: Suppose n = a * b with both a > sqrt(n) and b > sqrt(n). Step 2: Multiplying gives a * b > sqrt(n) * sqrt(n) = n, a contradiction. Step 3: Thus any composite n has a non-trivial factor <= sqrt(n). Conclusion: Option b.",
            base_tags + ["number-theory"],
        ),
        _sc(
            "In CoCubes Debugging Compilation Errors, which mistake in C causes a silent logic bug rather than a compiler syntax error in: if (flag = 0) { trigger_alert(); }?",
            "Coding and Output Prediction",
            "Snippet Debugging",
            "Advanced",
            (
                "Assignment operator (=) is used instead of equality (==), assigning 0 to flag and making the condition always false",
                "The curly braces around trigger_alert() are illegal in C17",
                "0 is treated as boolean true in C conditionals",
                "flag cannot be evaluated inside an if statement",
            ),
            "a",
            "Step 1: In C, flag = 0 is a valid assignment expression whose value is 0 (falsy). Step 2: Thus flag is overwritten with 0 and trigger_alert() never runs, whereas flag == 0 tests equality. Conclusion: Option a.",
            base_tags + ["debugging"],
        ),
        _sc(
            "In CoCubes String & Palindrome Debugging, a two-pointer palindrome check while (l < r) { if (s[l] != s[r]) return false; l++; r--; } forgets to update l++ and r-- inside the loop. What happens when s = \"radar\"?",
            "Coding and Output Prediction",
            "Snippet Debugging",
            "Advanced",
            (
                "It immediately returns false on the first comparison",
                "It enters an infinite loop because s[0] == s[4] ('r' == 'r') remains true forever",
                "It returns true after checking only the outer characters",
                "It throws an ArrayIndexOutOfBoundsException",
            ),
            "b",
            "Step 1: At start, l = 0, r = 4, and s[0] == s[4] == 'r', so the if-condition is false. Step 2: Without l++ and r--, l < r (0 < 4) stays true permanently, causing an infinite loop. Conclusion: Option b.",
            base_tags + ["debugging"],
        ),
        _ms(
            "In CoCubes Code Review & Debugging, which bugs commonly cause wrong answers on boundary inputs in competitive/placement coding? Select all that apply.",
            "Coding and Output Prediction",
            "Snippet Debugging",
            "Advanced",
            (
                "Multiplying two 32-bit ints up to 10^5 * 10^5 in an int accumulator before casting to 64-bit long long",
                "Using float instead of integer arithmetic for exact modulo or divisibility checks on large integers",
                "Returning early with 0 when an input array is empty after checking len == 0",
                "Forgetting to reset a global/static accumulator between multiple test cases",
            ),
            ["a", "b", "d"],
            "Step 1: 10^5 * 10^5 = 10^10 overflows signed 32-bit int before widening to long long (a is a real bug). Step 2: 32-bit float only has 24 mantissa bits and loses integer precision above 2^24 (b is a real bug). Step 3: Guarding len == 0 is good defensive coding, not a bug (c is false). Step 4: Stale global state across test cases corrupts subsequent results (d is a real bug). Conclusion: Options a, b, and d.",
            base_tags + ["debugging", "multiple-select"],
        ),
        _ms(
            "In CoCubes Number Theory Algorithms, which statements about GCD, LCM, and Sieve of Eratosthenes are TRUE? Select all that apply.",
            "Data Structures and Algorithms",
            "Number Theory",
            "Advanced",
            (
                "Euclidean algorithm computes gcd(a, b) in O(log(min(a, b))) steps.",
                "For positive integers a and b, lcm(a, b) = (a / gcd(a, b)) * b avoids intermediate overflow better than (a * b) / gcd(a, b).",
                "The Sieve of Eratosthenes marks multiples starting from p^2 for each prime p <= sqrt(n) in O(n log log n) time.",
                "The integer 1 is classified as a prime number by the Fundamental Theorem of Arithmetic.",
            ),
            ["a", "b", "c"],
            "Step 1: Euclid's algorithm shrinks arguments logarithmically (a is true). Step 2: Dividing by gcd before multiplying prevents unnecessary overflow (b is true). Step 3: Sieve starts at p^2 because smaller multiples k*p (k < p) were already crossed off by smaller primes (c is true). Step 4: 1 is a unit, neither prime nor composite (d is false). Conclusion: Options a, b, and c.",
            base_tags + ["number-theory", "multiple-select"],
        ),
        _co(
            "In CoCubes C Array Reversal Trace (Module 5), what exact output does this C in-place array transformation print?",
            cat,
            "Array and String Trace",
            "Advanced",
            "c",
            (
                "#include <stdio.h>\n"
                "int main(void) {\n"
                "    int a[] = {2, 5, 8, 11, 14};\n"
                "    int l = 0, r = 4;\n"
                "    while (l < r) {\n"
                "        int t = a[l];\n"
                "        a[l] = a[r] + 1;\n"
                "        a[r] = t - 1;\n"
                "        l++; r--;\n"
                "    }\n"
                "    for (int i = 0; i < 5; i++) printf(\"%d \", a[i]);\n"
                "    return 0;\n"
                "}"
            ),
            ("15 12 8 4 1", "14 11 8 5 2", "15 12 9 4 1", "13 10 8 6 3"),
            "a",
            "Step 1: Iteration 1 (l=0, r=4): t=2, a[0]=14+1=15, a[4]=2-1=1. Step 2: Iteration 2 (l=1, r=3): t=5, a[1]=11+1=12, a[3]=5-1=4. Step 3: l=2, r=2 stops loop; a[2]=8 stays unchanged. Conclusion: Prints 15 12 8 4 1.",
            base_tags + ["c", "arrays", "code-output"],
        ),
        _co(
            "In CoCubes C Number Theory Trace (Module 5), what exact output does this C Euclidean GCD and LCM program print?",
            cat,
            "Number Theory",
            "Advanced",
            "c",
            (
                "#include <stdio.h>\n"
                "int gcd(int a, int b) {\n"
                "    while (b != 0) {\n"
                "        int r = a % b;\n"
                "        a = b;\n"
                "        b = r;\n"
                "    }\n"
                "    return a;\n"
                "}\n"
                "int main(void) {\n"
                "    int x = 36, y = 48;\n"
                "    int g = gcd(x, y);\n"
                "    int l = (x / g) * y;\n"
                "    printf(\"%d %d\\n\", g, l);\n"
                "    return 0;\n"
                "}"
            ),
            ("6 288", "12 144", "12 288", "24 144"),
            "b",
            "Step 1: gcd(36, 48) -> gcd(48, 36) -> gcd(36, 12) -> gcd(12, 0) = 12. Step 2: LCM = (36 / 12) * 48 = 3 * 48 = 144. Conclusion: Prints 12 144.",
            base_tags + ["c", "number-theory", "code-output"],
        ),
        _co(
            "In CoCubes C Pattern Printing Trace (Module 5), what exact output does this C nested pattern loop print?",
            cat,
            "Pattern Printing",
            "Advanced",
            "c",
            (
                "#include <stdio.h>\n"
                "int main(void) {\n"
                "    int num = 1;\n"
                "    for (int r = 1; r <= 3; r++) {\n"
                "        for (int c = 1; c <= r; c++) {\n"
                "            printf(\"%d\", num++);\n"
                "        }\n"
                "        if (r < 3) printf(\"-\");\n"
                "    }\n"
                "    return 0;\n"
                "}"
            ),
            ("1-23-456", "1-12-123", "1-22-333", "12-34-56"),
            "a",
            "Step 1: Row 1 (1 digit): prints 1, then '-'. Step 2: Row 2 (2 digits): prints 2, 3, then '-'. Step 3: Row 3 (3 digits): prints 4, 5, 6 (no trailing '-' since r == 3). Conclusion: Prints 1-23-456.",
            base_tags + ["c", "pattern-printing", "code-output"],
        ),
        _co(
            "In CoCubes C++ String Frequency Trace (Module 5), what exact output does this C++ character-counting snippet print?",
            cat,
            "Array and String Trace",
            "Advanced",
            "cpp",
            (
                "#include <iostream>\n"
                "#include <string>\n"
                "int main() {\n"
                "    std::string s = \"abracadabra\";\n"
                "    int freq[26] = {0};\n"
                "    for (char ch : s) freq[ch - 'a']++;\n"
                "    std::cout << freq['a' - 'a'] << \" \" << freq['b' - 'a'] << \" \" << freq['r' - 'a'] << std::endl;\n"
                "    return 0;\n"
                "}"
            ),
            ("4 2 2", "5 2 2", "5 2 1", "4 3 2"),
            "b",
            "Step 1: Count occurrences in 'abracadabra' (length 11): 'a' appears at indices 0,3,5,7,10 (5 times). Step 2: 'b' appears at indices 1,8 (2 times). Step 3: 'r' appears at indices 2,9 (2 times). Conclusion: Prints 5 2 2.",
            base_tags + ["cpp", "strings", "code-output"],
        ),
        _co(
            "In CoCubes C++ Base Conversion Trace (Module 5), what exact output does this C++ decimal-to-binary bit-extraction program print?",
            cat,
            "Number Theory",
            "Advanced",
            "cpp",
            (
                "#include <iostream>\n"
                "#include <string>\n"
                "int main() {\n"
                "    int n = 45;\n"
                "    std::string bin = \"\";\n"
                "    while (n > 0) {\n"
                "        bin = char('0' + (n % 2)) + bin;\n"
                "        n /= 2;\n"
                "    }\n"
                "    std::cout << bin << std::endl;\n"
                "    return 0;\n"
                "}"
            ),
            ("101101", "101100", "110101", "100101"),
            "a",
            "Step 1: Divide 45 repeatedly by 2 collecting remainders from LSB to MSB: 45%2=1 (22), 22%2=0 (11), 11%2=1 (5), 5%2=1 (2), 2%2=0 (1), 1%2=1 (0). Step 2: Prepending builds MSB-first string 101101 (32 + 8 + 4 + 1 = 45). Conclusion: Prints 101101.",
            base_tags + ["cpp", "number-theory", "code-output"],
        ),
        _co(
            "In CoCubes Java Two-Pointer Trace (Module 5), what exact output does this Java sorted-array pair-count snippet print?",
            cat,
            "Array and String Trace",
            "Advanced",
            "java",
            (
                "public class Main {\n"
                "    public static void main(String[] args) {\n"
                "        int[] arr = {1, 3, 4, 6, 8, 9};\n"
                "        int target = 10, l = 0, r = arr.length - 1, pairs = 0;\n"
                "        while (l < r) {\n"
                "            int sum = arr[l] + arr[r];\n"
                "            if (sum == target) { pairs++; l++; r--; }\n"
                "            else if (sum < target) l++;\n"
                "            else r--;\n"
                "        }\n"
                "        System.out.println(pairs);\n"
                "    }\n"
                "}"
            ),
            ("1", "2", "3", "4"),
            "b",
            "Step 1: l=0(1), r=5(9) -> sum=10 -> match! pairs=1, l=1, r=4. Step 2: l=1(3), r=4(8) -> sum=11 > 10 -> r=3. Step 3: l=1(3), r=3(6) -> sum=9 < 10 -> l=2. Step 4: l=2(4), r=3(6) -> sum=10 -> match! pairs=2, l=3, r=2 stops loop. Conclusion: Prints 2.",
            base_tags + ["java", "two-pointers", "code-output"],
        ),
        _co(
            "In CoCubes Java Prime Sieve Trace (Module 5), what exact output does this Java prime-counting snippet print?",
            cat,
            "Number Theory",
            "Advanced",
            "java",
            (
                "import java.util.Arrays;\n"
                "public class Main {\n"
                "    public static void main(String[] args) {\n"
                "        int n = 20;\n"
                "        boolean[] isPrime = new boolean[n + 1];\n"
                "        Arrays.fill(isPrime, true);\n"
                "        isPrime[0] = isPrime[1] = false;\n"
                "        for (int p = 2; p * p <= n; p++) {\n"
                "            if (isPrime[p]) {\n"
                "                for (int m = p * p; m <= n; m += p) isPrime[m] = false;\n"
                "            }\n"
                "        }\n"
                "        int count = 0;\n"
                "        for (boolean b : isPrime) if (b) count++;\n"
                "        System.out.println(count);\n"
                "    }\n"
                "}"
            ),
            ("7", "8", "9", "10"),
            "b",
            "Step 1: The Sieve of Eratosthenes up to 20 marks composites 4,6,8,9,10,12,14,15,16,18,20 as false. Step 2: Remaining primes <= 20 are 2, 3, 5, 7, 11, 13, 17, 19. Step 3: Count is 8. Conclusion: Prints 8.",
            base_tags + ["java", "number-theory", "code-output"],
        ),
        _co(
            "In CoCubes Python Prefix-Sum Trace (Module 5), what exact output does this Python subarray-sum-equals-k counter print?",
            cat,
            "Array and String Trace",
            "Advanced",
            "python",
            (
                "nums = [1, 2, 3, -2, 2, 1]\n"
                "k = 3\n"
                "seen = {0: 1}\n"
                "pref = 0\n"
                "ans = 0\n"
                "for x in nums:\n"
                "    pref += x\n"
                "    ans += seen.get(pref - k, 0)\n"
                "    seen[pref] = seen.get(pref, 0) + 1\n"
                "print(ans)"
            ),
            ("3", "4", "5", "6"),
            "c",
            "Step 1: Track pref and seen: x=1 -> pref=1, ans+=seen[-2]=0, seen[1]=1. Step 2: x=2 -> pref=3, ans+=seen[0]=1 (ans=1), seen[3]=1. Step 3: x=3 -> pref=6, ans+=seen[3]=1 (ans=2), seen[6]=1. Step 4: x=-2 -> pref=4, ans+=seen[1]=1 (ans=3), seen[4]=1. Step 5: x=2 -> pref=6, ans+=seen[3]=1 (ans=4), seen[6]=2. Step 6: x=1 -> pref=7, ans+=seen[4]=1 (ans=5), seen[7]=1. Conclusion: Prints 5.",
            base_tags + ["python", "prefix-sum", "code-output"],
        ),
        _co(
            "In CoCubes Python Matrix Rotation Trace (Module 5), what exact output does this Python 90-degree clockwise matrix rotation print?",
            cat,
            "Array and String Trace",
            "Advanced",
            "python",
            (
                "mat = [[1, 2, 3], [4, 5, 6], [7, 8, 9]]\n"
                "rot = [list(row)[::-1] for row in zip(*mat)]\n"
                "print(' '.join(map(str, rot[0])) + ' | ' + ' '.join(map(str, rot[2])))"
            ),
            ("7 4 1 | 9 6 3", "3 6 9 | 1 4 7", "1 4 7 | 3 6 9", "9 8 7 | 3 2 1"),
            "a",
            "Step 1: zip(*mat) transposes columns into rows: (1,4,7), (2,5,8), (3,6,9). Step 2: Reversing each row ([::-1]) produces rot[0] = [7, 4, 1], rot[1] = [8, 5, 2], rot[2] = [9, 6, 3]. Conclusion: Prints 7 4 1 | 9 6 3.",
            base_tags + ["python", "matrices", "code-output"],
        ),
        _co(
            "In CoCubes Python Bit-Manipulation Debugging (Module 5), what exact output does this Python single-non-duplicate XOR finder print?",
            cat,
            "Bitwise and Debugging",
            "Advanced",
            "python",
            (
                "arr = [9, 4, 7, 4, 9, 13, 7]\n"
                "acc = 0\n"
                "for val in arr:\n"
                "    acc ^= val\n"
                "print(acc)"
            ),
            ("0", "4", "9", "13"),
            "d",
            "Step 1: XOR is associative and commutative, with x ^ x = 0 and x ^ 0 = x. Step 2: Paired values 9, 4, and 7 cancel out to 0. Step 3: Remaining unpaired value is 13. Conclusion: Prints 13.",
            base_tags + ["python", "bitwise", "code-output"],
        ),
        _sa(
            "In CoCubes Base Conversion, convert the hexadecimal literal 0x2F into its decimal (base-10) integer equivalent. Enter the exact integer value.",
            "Programming Fundamentals",
            "Number Systems",
            "Advanced",
            ["47"],
            "Step 1: Hexadecimal digit '2' is in the 16^1 place and 'F' (= 15) is in the 16^0 place. Step 2: Value = 2 * 16 + 15 * 1 = 32 + 15 = 47.",
            base_tags + ["number-systems", "short-answer"],
        ),
        _sa(
            "In CoCubes String Deduplication Trace, if we collapse consecutive duplicate characters in the string 'aaabbbccdaa' (retaining one per adjacent run), what exact output string is produced? Enter the exact string.",
            cat,
            "Array and String Trace",
            "Advanced",
            ["abcda"],
            "Step 1: Scan adjacent runs in 'aaabbbccdaa': 'aaa' -> 'a', 'bbb' -> 'b', 'cc' -> 'c', 'd' -> 'd', 'aa' -> 'a'. Step 2: Note that the final 'a' is not adjacent to the initial 'a', so the collapsed string is 'abcda'.",
            base_tags + ["strings", "short-answer"],
        ),
        _sa(
            "In CoCubes Recursion Counting, for the recursive Fibonacci function f(n) = f(n-1) + f(n-2) with base cases f(0)=0 and f(1)=1, how many TOTAL calls to f (including the initial call) execute when computing f(4)? Enter the exact integer value.",
            cat,
            "Recursion",
            "Advanced",
            ["9"],
            "Step 1: Build the call tree for f(4): f(4) calls f(3) and f(2). Step 2: f(3) calls f(2) and f(1); each f(2) calls f(1) and f(0). Step 3: Count nodes: f(4)[1] + f(3)[1] + f(2)[2] + f(1)[3] + f(0)[2] = 9 total calls.",
            base_tags + ["recursion", "short-answer"],
        ),
    ]
    return {
        "title": "CoCubes Module 5: Coding Logic, Debugging & Output Prediction",
        "slug": "cocubes-module-5-coding-debugging",
        "description": (
            "Covers the Aon CoCubes Coding and Debugging module (zero negative marking): "
            "overflow/off-by-one/loop debugging, array/string tracing, pattern printing, "
            "Euclidean GCD/LCM, Sieve of Eratosthenes, base conversion, and prefix sums."
        ),
        "category": cat,
        "difficulty": "Advanced",
        "duration_minutes": 35,
        "passing_percentage": 50.0,
        "company": "CoCubes",
        "round_number": 5,
        "round_label": "Module 5 · Coding & Debugging",
        "display_order": 405,
        "questions": questions,
    }


def get_tcs_cocubes_suite_specs() -> list[dict]:
    """Return structured specifications for TCS Test Suit and CoCube Tests."""
    tcs_suite = {
        "pack": {
            "title": "TCS Test Suit",
            "slug": "tcs-test-suit",
            "short_description": (
                "Complete 5-round TCS NQT (Ninja, Digital & Prime) placement preparation suite "
                "with 115 verified questions, zero negative marking, and step-by-step solutions."
            ),
            "description": (
                "Authentic company-aligned preparation mirroring the TCS NQT Integrated Assessment "
                "for Ninja, Digital, and Prime tracks. Includes Foundation Numerical Ability, "
                "Foundation Verbal & Reasoning, Advanced Quantitative & Logical Puzzles, "
                "C/C++/Java Programming Logic & Output Prediction, and Digital/Prime DSA, SQL, OS & CN "
                "technical interview rounds with zero negative marking."
            ),
            "price_inr": 0,
            "price": 0.0,
            "is_free": True,
            "is_paid": False,
            "badge_text": "Free Company Suite",
            "features": [
                "5 timed TCS NQT rounds covering Ninja, Digital & Prime tracks",
                "115 verified questions across single-choice, multi-select, code output & short answer",
                "Zero negative marking aligned with official TCS NQT test rules",
                "Real C, C++, Java, Python & SQL output traces with step-by-step derivations",
                "Server-timed exam room with 4-strike focus-loss anti-cheating protection",
            ],
            "status": "published",
            "display_order": 7,
        },
        "rounds": [
            _tcs_r1_numerical(),
            _tcs_r2_verbal_reasoning(),
            _tcs_r3_advanced_quant_reasoning(),
            _tcs_r4_programming_logic(),
            _tcs_r5_digital_prime(),
        ],
    }

    cocubes_suite = {
        "pack": {
            "title": "CoCube Tests",
            "slug": "cocube-tests",
            "short_description": (
                "Complete 5-module Aon CoCubes Pre-Assess placement suite with 110 verified questions, "
                "zero negative marking, and detailed step-by-step explanations."
            ),
            "description": (
                "Comprehensive campus placement assessment mirroring Aon CoCubes Pre-Assess modules. "
                "Covers Quantitative Aptitude & Data Interpretation, Analytical Reasoning & Verbal Usage, "
                "Computer Fundamentals (OS, DBMS & Networks), CSE Domain (C/C++, Java OOPs & DSA), and "
                "Coding Logic, Snippet Debugging & Output Prediction with zero negative marking."
            ),
            "price_inr": 0,
            "price": 0.0,
            "is_free": True,
            "is_paid": False,
            "badge_text": "Free Company Suite",
            "features": [
                "5 timed Aon CoCubes modules spanning Aptitude, CS Fundamentals, CSE & Coding",
                "110 verified questions across all 4 SkillRock question formats",
                "Zero negative marking matching CoCubes campus Pre-Assess rules",
                "Compilable C, C++, Java, Python & SQL debugging and output challenges",
                "Server-timed exam enforcement with focus-loss monitoring and topic breakdown",
            ],
            "status": "published",
            "display_order": 8,
        },
        "rounds": [
            _cocubes_m1_quant_di(),
            _cocubes_m2_reasoning_verbal(),
            _cocubes_m3_cs_fundamentals(),
            _cocubes_m4_cse_domain(),
            _cocubes_m5_coding_debugging(),
        ],
    }

    return [tcs_suite, cocubes_suite]
