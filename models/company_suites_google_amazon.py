"""
SkillRock — Pure-Data Company Placement Suite Specifications (Google & Amazon)
Exports `get_google_amazon_suite_specs() -> list[dict]` containing:
  1. Google Test Suit (5 rounds, 110 verified questions)
  2. Amazon Test Suit (5 rounds, 110 verified questions)

Zero database, Flask, or model imports are executed when loading this module.
"""

ALLOWED_CATEGORIES = (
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


def _opts(a: str, b: str, c: str, d: str) -> list[dict]:
    return [
        {"id": "a", "text": a},
        {"id": "b", "text": b},
        {"id": "c", "text": c},
        {"id": "d", "text": d},
    ]


def _q(
    *,
    question_text: str,
    question_type: str,
    category: str,
    subtopic: str,
    difficulty: str,
    options: list[dict],
    correct_answers: list[str],
    explanation: str,
    negative_marks: float,
    tags: list[str],
    code_snippet: str = "",
    language: str = "",
    marks: float = 1.0,
) -> dict:
    return {
        "question_text": question_text,
        "question_type": question_type,
        "category": category,
        "subtopic": subtopic,
        "difficulty": difficulty,
        "options": options,
        "correct_answers": correct_answers,
        "explanation": explanation,
        "code_snippet": code_snippet,
        "language": language,
        "marks": float(marks),
        "negative_marks": float(negative_marks),
        "tags": list(tags),
    }


def _google_round_1_questions() -> list[dict]:
    """Google Round 1: GHA & Analytical Logic (25 Qs: 16 SC, 5 MS, 0 CO, 4 SA)."""
    neg = 0.0
    base_tags = ["google", "google-test-suit", "round-1"]
    return [
        # --- Subtopic A: Work-Style & Collaboration (GHA) (10 Qs: 7 SC, 3 MS) ---
        _q(
            question_text=(
                "Two days before a sprint freeze, your product manager sends an ambiguous "
                "two-sentence feature requirement that could alter an existing public API "
                "contract. Which action best reflects Google engineering practice?"
            ),
            question_type="single_choice",
            category="Company-Style Placement Preparation",
            subtopic="Work-Style & Collaboration (GHA)",
            difficulty="Beginner",
            options=_opts(
                "Implement your best guess silently to avoid delaying the sprint freeze",
                "Write a brief design note listing open questions, backward-compatibility impacts, and proposed options, then align with the PM and tech lead immediately",
                "Defer the ticket automatically to the next quarter without notifying anyone",
                "Duplicate the endpoint under a temporary private route and merge without tests",
            ),
            correct_answers=["b"],
            explanation=(
                "Step 1: Unclear requirements affecting public API contracts carry high "
                "migration risk if implemented on assumptions. Step 2: Writing a concise "
                "note or mini-RFC surfaces trade-offs, compatibility constraints, and concrete "
                "options quickly so stakeholders can converge before code is frozen. "
                "Step 3: Silent guessing or unilateral deferral harms reliability and team alignment."
            ),
            negative_marks=neg,
            tags=base_tags + ["gha", "ambiguity"],
        ),
        _q(
            question_text=(
                "After a configuration rollout triggers a 20-minute latency spike in staging, "
                "your team conducts a postmortem. Which approach aligns with Google's "
                "Site Reliability Engineering culture?"
            ),
            question_type="single_choice",
            category="Company-Style Placement Preparation",
            subtopic="Work-Style & Collaboration (GHA)",
            difficulty="Beginner",
            options=_opts(
                "Assign formal blame to the engineer who merged the configuration change",
                "Run a blameless postmortem focusing on timeline, missing automated canary guards, and systemic safeguards",
                "Skip documentation because staging outages do not affect external users",
                "Restrict future deployments exclusively to senior staff engineers",
            ),
            correct_answers=["b"],
            explanation=(
                "Step 1: Blameless postmortems assume engineers acted with good intent given "
                "available information. Step 2: Investigating why automated checks or canary "
                "rollbacks failed to catch the bad config strengthens system resilience. "
                "Step 3: Blaming individuals discourages transparent incident reporting."
            ),
            negative_marks=neg,
            tags=base_tags + ["gha", "postmortem"],
        ),
        _q(
            question_text=(
                "During a design review, a senior engineer proposes an in-memory caching "
                "strategy that your micro-benchmark indicates will exhaust memory under peak "
                "load. What is the most constructive way to respond?"
            ),
            question_type="single_choice",
            category="Company-Style Placement Preparation",
            subtopic="Work-Style & Collaboration (GHA)",
            difficulty="Beginner",
            options=_opts(
                "Accept the proposal without comment because the engineer is more senior",
                "Share your reproducible memory benchmark data respectfully and propose bounded eviction or size limits as alternatives",
                "Rewrite the entire service privately over the weekend to prove your point",
                "Escalate directly to upper management before discussing with the engineer",
            ),
            correct_answers=["b"],
            explanation=(
                "Step 1: Engineering decisions at Google rely on objective evidence rather than "
                "hierarchy. Step 2: Presenting reproducible benchmark numbers constructively "
                "alongside concrete mitigations (such as LRU eviction or TTL caps) keeps the "
                "discussion collaborative and focused on user reliability."
            ),
            negative_marks=neg,
            tags=base_tags + ["gha", "design-review"],
        ),
        _q(
            question_text=(
                "Two partner teams simultaneously request urgent schema changes before the "
                "weekly release cut, and your team only has bandwidth to validate one safely. "
                "How should you handle the conflict?"
            ),
            question_type="single_choice",
            category="Company-Style Placement Preparation",
            subtopic="Work-Style & Collaboration (GHA)",
            difficulty="Beginner",
            options=_opts(
                "Rush both changes without integration tests so neither team feels rejected",
                "Evaluate user impact and risk for both requests, share the trade-off transparently with both leads, and agree on a sequenced delivery plan",
                "Pick whichever team messaged you first and ignore the second request",
                "Postpone both requests indefinitely until additional engineers are hired",
            ),
            correct_answers=["b"],
            explanation=(
                "Step 1: Cutting validation introduces production risk for both partners. "
                "Step 2: Quantifying user impact, communicating capacity limits early, and "
                "co-agreeing on sequencing preserves trust and engineering quality."
            ),
            negative_marks=neg,
            tags=base_tags + ["gha", "prioritization"],
        ),
        _q(
            question_text=(
                "A reviewer leaves twelve detailed comments on your pull request questioning "
                "naming clarity, error handling, and test coverage. What is the best response?"
            ),
            question_type="single_choice",
            category="Company-Style Placement Preparation",
            subtopic="Work-Style & Collaboration (GHA)",
            difficulty="Beginner",
            options=_opts(
                "Mark all threads as resolved without edits to preserve your initial style",
                "Address the substantive error-handling and test gaps, ask clarifying questions where intent is unclear, and thank the reviewer",
                "Close the pull request and ask a different teammate for a rubber-stamp approval",
                "Reply defensively arguing that existing legacy code also lacks tests",
            ),
            correct_answers=["b"],
            explanation=(
                "Step 1: Code review improves long-term maintainability and catches edge-case "
                "defects early. Step 2: Treating feedback objectively, fixing legitimate gaps, "
                "and discussing trade-offs professionally accelerates team velocity."
            ),
            negative_marks=neg,
            tags=base_tags + ["gha", "code-review"],
        ),
        _q(
            question_text=(
                "You are assigned a high-priority task using an internal distributed tracing "
                "tool you have never operated before. Which course of action is most effective?"
            ),
            question_type="single_choice",
            category="Company-Style Placement Preparation",
            subtopic="Work-Style & Collaboration (GHA)",
            difficulty="Beginner",
            options=_opts(
                "Hide your unfamiliarity and spend several days guessing configuration flags",
                "Read the official quickstart docs, try a sandbox example, and ask targeted questions early to unblock delivery",
                "Reassign the ticket back to the backlog without explanation",
                "Copy production configuration files blindly without understanding their effects",
            ),
            correct_answers=["b"],
            explanation=(
                "Step 1: Self-directed exploration via documentation and sandboxes builds "
                "context quickly. Step 2: Asking focused, well-researched questions early "
                "prevents silent schedule slips and avoids unsafe production guesswork."
            ),
            negative_marks=neg,
            tags=base_tags + ["gha", "ownership"],
        ),
        _q(
            question_text=(
                "A colleague suggests removing input validation from a public microservice "
                "endpoint to shave 0.2 milliseconds off median latency before a demo. What "
                "should you recommend?"
            ),
            question_type="single_choice",
            category="Company-Style Placement Preparation",
            subtopic="Work-Style & Collaboration (GHA)",
            difficulty="Beginner",
            options=_opts(
                "Remove all validation temporarily and re-enable it sometime next month",
                "Keep input validation for security and correctness, and profile real bottlenecks instead of trading away safety for 0.2 ms",
                "Move validation exclusively to the browser client so the backend stays fast",
                "Disable authentication checks as well to maximize demo throughput",
            ),
            correct_answers=["b"],
            explanation=(
                "Step 1: Server-side input validation protects data integrity and prevents "
                "injection or crash vulnerabilities; client checks alone can be bypassed. "
                "Step 2: Prematurely sacrificing correctness for negligible micro-gains "
                "creates severe security and reliability risk."
            ),
            negative_marks=neg,
            tags=base_tags + ["gha", "reliability"],
        ),
        _q(
            question_text=(
                "Which behaviors actively strengthen psychological safety and constructive "
                "engineering reviews within a software team? (Select all that apply.)"
            ),
            question_type="multiple_select",
            category="Company-Style Placement Preparation",
            subtopic="Work-Style & Collaboration (GHA)",
            difficulty="Beginner",
            options=_opts(
                "Critiquing code behavior and edge cases rather than attacking the author's competence",
                "Explaining the reasoning behind suggested changes and marking minor style notes as optional",
                "Publicly shaming engineers who ask basic domain questions during standups",
                "Acknowledging well-structured tests or clean abstractions in the review",
            ),
            correct_answers=["a", "b", "d"],
            explanation=(
                "Step 1: Focusing comments on technical behavior (a), giving clear rationale "
                "and severity context (b), and recognizing good work (d) foster trust and "
                "learning. Step 2: Shaming teammates for questions (c) suppresses risk reporting "
                "and damages psychological safety."
            ),
            negative_marks=neg,
            tags=base_tags + ["gha", "team-culture"],
        ),
        _q(
            question_text=(
                "In Google Hiring Assessment scenarios, which actions demonstrate strong "
                "consistency, ownership, and adaptability under shifting requirements? "
                "(Select all that apply.)"
            ),
            question_type="multiple_select",
            category="Company-Style Placement Preparation",
            subtopic="Work-Style & Collaboration (GHA)",
            difficulty="Beginner",
            options=_opts(
                "Proactively updating affected stakeholders and test plans when scope changes",
                "Breaking large ambiguous goals into verifiable incremental milestones",
                "Ignoring new constraints so your original code does not require edits",
                "Taking responsibility for end-to-end verification including monitoring after release",
            ),
            correct_answers=["a", "b", "d"],
            explanation=(
                "Step 1: Effective ownership spans planning, communication, and post-release "
                "health. Step 2: Updating stakeholders (a), decomposing work iteratively (b), "
                "and monitoring rollouts (d) directly reflect adaptability and accountability, "
                "whereas ignoring changed constraints (c) ships broken features."
            ),
            negative_marks=neg,
            tags=base_tags + ["gha", "adaptability"],
        ),
        _q(
            question_text=(
                "When an analytics experiment reveals a metric boost that conflicts with user "
                "privacy expectations, which engineering practices are appropriate? "
                "(Select all that apply.)"
            ),
            question_type="multiple_select",
            category="Company-Style Placement Preparation",
            subtopic="Work-Style & Collaboration (GHA)",
            difficulty="Beginner",
            options=_opts(
                "Flagging the privacy concern to the team and privacy reviewers before launch",
                "Minimizing collected personal fields and applying aggregation or anonymization",
                "Deploying silently because short-term engagement metrics increased",
                "Documenting clear user-consent and data-retention boundaries in the design doc",
            ),
            correct_answers=["a", "b", "d"],
            explanation=(
                "Step 1: User trust is foundational; privacy concerns must surface prior to "
                "launch (a). Step 2: Data minimization (b) and explicit retention/consent "
                "documentation (d) protect users while preserving useful telemetry. "
                "Step 3: Silent deployment (c) violates ethical and policy standards."
            ),
            negative_marks=neg,
            tags=base_tags + ["gha", "ethics"],
        ),
        # --- Subtopic B: Algorithmic Reasoning & Invariants (8 Qs: 5 SC, 1 MS, 2 SA) ---
        _q(
            question_text=(
                "In a lower-bound binary search maintaining the invariant that the first "
                "index satisfying predicate P lies in [lo, hi] with loop condition lo < hi "
                "and mid = lo + (hi - lo) // 2, which branch updates preserve termination "
                "without skipping the answer?"
            ),
            question_type="single_choice",
            category="Logical Reasoning",
            subtopic="Algorithmic Reasoning & Invariants",
            difficulty="Beginner",
            options=_opts(
                "If P(mid) is true set hi = mid - 1; else set lo = mid",
                "If P(mid) is true set hi = mid; else set lo = mid + 1",
                "If P(mid) is true set lo = mid + 1; else set hi = mid - 1",
                "If P(mid) is true set hi = mid + 1; else set lo = mid",
            ),
            correct_answers=["b"],
            explanation=(
                "Step 1: Since mid is floor((lo + hi) / 2) and lo < hi, mid is strictly less "
                "than hi. Step 2: When P(mid) is true, mid itself could be the first valid "
                "index, so we keep it via hi = mid (strictly shrinking the range). "
                "Step 3: When P(mid) is false, mid cannot be valid, so lo = mid + 1 strictly "
                "advances lo and guarantees termination."
            ),
            negative_marks=neg,
            tags=base_tags + ["invariants", "binary-search"],
        ),
        _q(
            question_text=(
                "Two diagonally opposite corner squares are removed from a standard 8x8 "
                "chessboard, leaving 62 squares. Why is it impossible to tile the remaining "
                "62 squares with thirty-one 2x1 dominoes?"
            ),
            question_type="single_choice",
            category="Logical Reasoning",
            subtopic="Algorithmic Reasoning & Invariants",
            difficulty="Beginner",
            options=_opts(
                "Because 62 is not divisible by 4",
                "Because diagonally opposite corners share the same color, leaving 32 squares of one color and 30 of the other while every domino covers 1 black and 1 white square",
                "Because the board perimeter becomes odd after removing two corners",
                "Because edge squares can only be covered horizontally",
            ),
            correct_answers=["b"],
            explanation=(
                "Step 1: Color the 8x8 board in alternating black and white squares (32 each). "
                "Step 2: Diagonally opposite corners have identical color, so removing them "
                "leaves 32 of one color and 30 of the other. Step 3: Each 2x1 domino covers "
                "exactly 1 black and 1 white square, so 31 dominoes must cover 31 of each "
                "color—contradicting the 32-to-30 invariant."
            ),
            negative_marks=neg,
            tags=base_tags + ["invariants", "parity"],
        ),
        _q(
            question_text=(
                "What is the minimum number of pairwise comparisons required in the worst "
                "case to find both the minimum and the maximum of N = 100 distinct elements?"
            ),
            question_type="single_choice",
            category="Logical Reasoning",
            subtopic="Algorithmic Reasoning & Invariants",
            difficulty="Beginner",
            options=_opts("198", "148", "150", "100"),
            correct_answers=["b"],
            explanation=(
                "Step 1: Pair elements into N/2 = 50 pairs and compare within each pair "
                "(50 comparisons) to put the smaller in a min-pool and larger in a max-pool. "
                "Step 2: Finding the minimum of 50 candidates takes 49 comparisons, and "
                "finding the maximum of 50 candidates takes 49 comparisons. "
                "Step 3: Total = 50 + 49 + 49 = 148 = (3N/2 - 2) comparisons."
            ),
            negative_marks=neg,
            tags=base_tags + ["comparisons", "divide-and-conquer"],
        ),
        _q(
            question_text=(
                "In single-machine interval scheduling where you want to maximize the number "
                "of non-overlapping intervals selected, sorting intervals by earliest finish "
                "time is provably optimal. Which proof technique establishes this?"
            ),
            question_type="single_choice",
            category="Logical Reasoning",
            subtopic="Algorithmic Reasoning & Invariants",
            difficulty="Beginner",
            options=_opts(
                "Exchange argument showing the earliest-finishing interval can replace the first interval of any optimal solution without creating overlap",
                "Pumping lemma showing intervals with shorter duration always dominate longer ones",
                "Master Theorem recurrence on interval midpoints",
                "Bayes rule over random interval start times",
            ),
            correct_answers=["a"],
            explanation=(
                "Step 1: Let g1 be the interval with the smallest finish time and o1 be the "
                "first interval in an arbitrary optimal schedule O. Step 2: Since finish(g1) "
                "<= finish(o1), replacing o1 with g1 leaves all remaining intervals in O "
                "compatible (no overlap) with identical count. Step 3: Inducting over the "
                "remaining subproblem proves greedy earliest-finish-time is optimal."
            ),
            negative_marks=neg,
            tags=base_tags + ["greedy", "proof"],
        ),
        _q(
            question_text=(
                "You are given two identical glass marbles and a 100-story building. What "
                "is the minimum number of drops guaranteed in the worst case to determine "
                "the exact highest floor from which a marble can fall without breaking?"
            ),
            question_type="single_choice",
            category="Logical Reasoning",
            subtopic="Algorithmic Reasoning & Invariants",
            difficulty="Beginner",
            options=_opts("10", "13", "14", "15"),
            correct_answers=["c"],
            explanation=(
                "Step 1: If the maximum worst-case drops allowed is k, the first marble "
                "should be dropped at floor k; if it breaks, the second marble tests floors "
                "1..(k-1) linearly in at most k - 1 more drops (total k). Step 2: If it "
                "survives, jump by k - 1 floors next, then k - 2, and so on. "
                "Step 3: Total covered floors = k(k+1)/2 >= 100. For k = 13, 13*14/2 = 91 < 100; "
                "for k = 14, 14*15/2 = 105 >= 100. Minimum guaranteed drops = 14."
            ),
            negative_marks=neg,
            tags=base_tags + ["puzzle", "dynamic-programming"],
        ),
        _q(
            question_text=(
                "Which properties must hold to apply Binary Search on the Answer over a "
                "candidate integer range [low, high]? (Select all that apply.)"
            ),
            question_type="multiple_select",
            category="Logical Reasoning",
            subtopic="Algorithmic Reasoning & Invariants",
            difficulty="Beginner",
            options=_opts(
                "The feasibility predicate P(x) is monotonic across [low, high] (all false then all true, or vice versa)",
                "We can write a deterministic check(x) function to evaluate feasibility for any candidate x",
                "Valid finite lower and upper bounds [low, high] containing the optimum can be established",
                "The objective cost function must strictly alternate between positive and negative values",
            ),
            correct_answers=["a", "b", "c"],
            explanation=(
                "Step 1: Binary search relies on monotonicity (a) so discarding half the "
                "search space never discards the transition point. Step 2: A decision oracle "
                "check(x) (b) and finite search bounds (c) are required to run the loop. "
                "Step 3: Alternating values (d) break monotonicity and make binary search invalid."
            ),
            negative_marks=neg,
            tags=base_tags + ["binary-search", "invariants"],
        ),
        _q(
            question_text=(
                "You have 27 identical-looking coins, one of which is slightly heavier than "
                "the remaining 26 coins of equal weight. Using a standard two-pan balance "
                "scale, what is the minimum number of weighings guaranteed to identify the "
                "heavier coin in the worst case? (Enter a single integer.)"
            ),
            question_type="short_answer",
            category="Logical Reasoning",
            subtopic="Algorithmic Reasoning & Invariants",
            difficulty="Beginner",
            options=[],
            correct_answers=["3", "3 weighings"],
            explanation=(
                "Step 1: Each weighing on a two-pan balance has 3 outcomes: left heavier, "
                "right heavier, or balanced. Step 2: Divide 27 coins into three groups of 9 "
                "and weigh two groups of 9 against each other to isolate the heavy group of 9 "
                "(1st weighing). Step 3: Split 9 into three groups of 3 (2nd weighing), then "
                "3 into three singles (3rd weighing). Since 3^3 = 27, exactly 3 weighings suffice."
            ),
            negative_marks=neg,
            tags=base_tags + ["information-theory", "puzzle"],
        ),
        _q(
            question_text=(
                "In a knockout tournament among 16 distinct numbers, what is the minimum "
                "total number of pairwise comparisons needed to find both the largest and "
                "the second-largest numbers? (Enter a single integer.)"
            ),
            question_type="short_answer",
            category="Logical Reasoning",
            subtopic="Algorithmic Reasoning & Invariants",
            difficulty="Beginner",
            options=[],
            correct_answers=["18", "18 comparisons"],
            explanation=(
                "Step 1: Build a binary tournament tree over 16 items; finding the overall "
                "maximum requires N - 1 = 15 comparisons in log2(16) = 4 rounds. "
                "Step 2: The true second-largest element can only have lost directly to the "
                "eventual champion, so there are exactly 4 candidates that lost to the winner. "
                "Step 3: Finding the max among those 4 candidates takes 4 - 1 = 3 comparisons. "
                "Total = 15 + 3 = 18 comparisons."
            ),
            negative_marks=neg,
            tags=base_tags + ["tournament-tree", "comparisons"],
        ),
        # --- Subtopic C: Quantitative & Combinatorial Logic (7 Qs: 4 SC, 1 MS, 2 SA) ---
        _q(
            question_text=(
                "An automated canary alert has a 99% true positive rate on actual regressions "
                "and a 2% false positive rate on healthy builds. If 1% of all builds contain "
                "a regression, what is the exact probability that a build triggering the alert "
                "actually has a regression?"
            ),
            question_type="single_choice",
            category="Quantitative Aptitude",
            subtopic="Quantitative & Combinatorial Logic",
            difficulty="Beginner",
            options=_opts("1/3 (33.3%)", "1/2 (50.0%)", "99/100 (99.0%)", "1/5 (20.0%)"),
            correct_answers=["a"],
            explanation=(
                "Step 1: Let P(R) = 0.01 and P(not R) = 0.99. By Bayes theorem, "
                "P(Alert) = P(Alert|R)*P(R) + P(Alert|not R)*P(not R) = "
                "(0.99 * 0.01) + (0.02 * 0.99) = 0.0099 + 0.0198 = 0.0297. "
                "Step 2: P(R | Alert) = 0.0099 / 0.0297 = 1/3 (approximately 33.3%)."
            ),
            negative_marks=neg,
            tags=base_tags + ["probability", "bayes"],
        ),
        _q(
            question_text=(
                "What is the expected number of independent fair coin flips required until "
                "two consecutive Heads (HH) appear for the first time?"
            ),
            question_type="single_choice",
            category="Quantitative Aptitude",
            subtopic="Quantitative & Combinatorial Logic",
            difficulty="Beginner",
            options=_opts("4", "5", "6", "8"),
            correct_answers=["c"],
            explanation=(
                "Step 1: Let E be expected flips from the start, and E1 be expected remaining "
                "flips given the last flip was H. Step 2: E = 1 + 0.5*E1 + 0.5*E, and "
                "E1 = 1 + 0.5*0 + 0.5*E (if Tails, reset to start). Step 3: Substituting "
                "0.5*E = 1 + 0.5*(1 + 0.5*E) gives 0.5*E = 1.5 + 0.25*E, so 0.25*E = 1.5, "
                "yielding E = 6 flips."
            ),
            negative_marks=neg,
            tags=base_tags + ["expected-value", "markov-chain"],
        ),
        _q(
            question_text=(
                "You pick arbitrary integers from {1, 2, ..., 100}. By the Pigeonhole "
                "Principle, what is the minimum number of integers you must pick to "
                "guarantee that at least two chosen integers have a difference divisible by 7?"
            ),
            question_type="single_choice",
            category="Quantitative Aptitude",
            subtopic="Quantitative & Combinatorial Logic",
            difficulty="Beginner",
            options=_opts("7", "8", "14", "15"),
            correct_answers=["b"],
            explanation=(
                "Step 1: Two integers a and b have difference (a - b) divisible by 7 if and "
                "only if they leave the same remainder modulo 7. Step 2: There are 7 possible "
                "remainders modulo 7: {0, 1, 2, 3, 4, 5, 6} (the pigeonholes). "
                "Step 3: Picking 7 numbers could yield one of each remainder, so picking 7 + 1 "
                "= 8 integers guarantees at least two share the same remainder."
            ),
            negative_marks=neg,
            tags=base_tags + ["pigeonhole", "modular-arithmetic"],
        ),
        _q(
            question_text=(
                "In a data pipeline, 4 distinct jobs must be assigned to 4 distinct worker "
                "slots. How many assignments place zero jobs in their originally scheduled "
                "slot (complete derangements of 4 items)?"
            ),
            question_type="single_choice",
            category="Quantitative Aptitude",
            subtopic="Quantitative & Combinatorial Logic",
            difficulty="Beginner",
            options=_opts("6", "8", "9", "12"),
            correct_answers=["c"],
            explanation=(
                "Step 1: Use the derangement recurrence D(n) = (n - 1) * (D(n - 1) + D(n - 2)) "
                "with D(0) = 1, D(1) = 0, D(2) = 1. Step 2: D(3) = 2 * (1 + 0) = 2. "
                "Step 3: D(4) = 3 * (D(3) + D(2)) = 3 * (2 + 1) = 9 valid derangements."
            ),
            negative_marks=neg,
            tags=base_tags + ["combinatorics", "derangements"],
        ),
        _q(
            question_text=(
                "Which of the following asymptotic growth comparisons hold true for "
                "sufficiently large positive integers n? (Select all that apply.)"
            ),
            question_type="multiple_select",
            category="Quantitative Aptitude",
            subtopic="Quantitative & Combinatorial Logic",
            difficulty="Beginner",
            options=_opts(
                "log2(n) grows strictly slower than sqrt(n)",
                "n * log2(n) grows strictly slower than n^1.5",
                "2^n grows strictly slower than n!",
                "n^2 grows strictly faster than 1.5^n",
            ),
            correct_answers=["a", "b", "c"],
            explanation=(
                "Step 1: Any positive power n^eps dominates polylogarithmic (log n)^k, so "
                "log2(n) = o(sqrt(n)) (a) and n*log2(n) = o(n^1.5) (b) are true. "
                "Step 2: Factorial n! grows faster than any fixed exponential c^n, so 2^n = "
                "o(n!) (c) is true. Step 3: Exponential 1.5^n dominates polynomial n^2, so (d) is false."
            ),
            negative_marks=neg,
            tags=base_tags + ["asymptotics", "growth-rates"],
        ),
        _q(
            question_text=(
                "How many binary strings of length 5 contain no two consecutive 1s (no '11' "
                "substring)? (Enter a single integer.)"
            ),
            question_type="short_answer",
            category="Quantitative Aptitude",
            subtopic="Quantitative & Combinatorial Logic",
            difficulty="Beginner",
            options=[],
            correct_answers=["13"],
            explanation=(
                "Step 1: Let f(n) be the count of valid binary strings of length n ending in "
                "0 or 1 without '11'. Append 0 to any valid (n-1)-string, or append 10 to any "
                "valid (n-2)-string: f(n) = f(n-1) + f(n-2). Step 2: Base cases: f(1) = 2 "
                "('0', '1'), f(2) = 3 ('00', '01', '10'). Step 3: f(3) = 5, f(4) = 8, f(5) = 13."
            ),
            negative_marks=neg,
            tags=base_tags + ["combinatorics", "fibonacci"],
        ),
        _q(
            question_text=(
                "In a fully connected monitoring mesh of 9 microservices where every pair of "
                "distinct services shares exactly one bidirectional heartbeat link, how many "
                "total heartbeat links exist? (Enter a single integer.)"
            ),
            question_type="short_answer",
            category="Quantitative Aptitude",
            subtopic="Quantitative & Combinatorial Logic",
            difficulty="Beginner",
            options=[],
            correct_answers=["36", "36 links"],
            explanation=(
                "Step 1: A single bidirectional link connects an unordered pair of 2 distinct "
                "services out of 9. Step 2: Compute the combination C(9, 2) = 9 * 8 / 2. "
                "Step 3: 72 / 2 = 36 total heartbeat links."
            ),
            negative_marks=neg,
            tags=base_tags + ["combinatorics", "graphs"],
        ),
    ]


def _google_round_2_questions() -> list[dict]:
    """Google Round 2: SWE/STEP OA — Arrays, Strings & Sliding Window (25 Qs: 9 SC, 4 MS, 8 CO, 4 SA)."""
    neg = 0.25
    base_tags = ["google", "google-test-suit", "round-2"]
    return [
        # --- Subtopic A: Sliding Window & Two Pointers (8 Qs: 3 SC, 1 MS, 3 CO, 1 SA) ---
        _q(
            question_text=(
                "Why does the standard O(N) variable-size sliding window shrink-from-left "
                "technique fail to find the longest subarray with sum <= K when the input "
                "array contains negative integers?"
            ),
            question_type="single_choice",
            category="Data Structures and Algorithms",
            subtopic="Sliding Window & Two Pointers",
            difficulty="Intermediate",
            options=_opts(
                "Because Python dictionaries cannot store negative prefix sums",
                "Because adding an element or shrinking from the left no longer changes window sum monotonically, so advancing left may miss a later valid longer window",
                "Because sliding window requires the array to be sorted in ascending order",
                "Because negative integers prevent computing prefix sums in O(N) time",
            ),
            correct_answers=["b"],
            explanation=(
                "Step 1: Two-pointer shrinking relies on monotonicity: if window [L, R] "
                "exceeds K, every extension [L, R'] with non-negative elements also exceeds K, "
                "so discarding L is safe. Step 2: With negative numbers, a later negative value "
                "could drop the sum of [L, R'] back <= K. Step 3: Thus discarding L can miss "
                "the true longest window; prefix sums + monotonic deque are needed instead."
            ),
            negative_marks=neg,
            tags=base_tags + ["sliding-window", "invariants"],
        ),
        _q(
            question_text=(
                "To count the exact number of subarrays containing precisely K distinct "
                "integers in O(N) time using a sliding window, what identity should you compute?"
            ),
            question_type="single_choice",
            category="Data Structures and Algorithms",
            subtopic="Sliding Window & Two Pointers",
            difficulty="Intermediate",
            options=_opts(
                "atMost(K) + atMost(K - 1)",
                "atMost(K) - atMost(K - 1)",
                "atLeast(K) - atMost(K)",
                "atMost(K) * atMost(1)",
            ),
            correct_answers=["b"],
            explanation=(
                "Step 1: Counting subarrays with at most K distinct elements is monotonic "
                "(shrinking restores validity), so each right endpoint R adds (R - L + 1) "
                "subarrays in O(N) time. Step 2: The set of subarrays with <= K distinct "
                "elements is the disjoint union of subarrays with <= K - 1 distinct elements "
                "and those with exactly K distinct elements. Step 3: Subtracting gives exact(K)."
            ),
            negative_marks=neg,
            tags=base_tags + ["sliding-window", "subarrays"],
        ),
        _q(
            question_text=(
                "In the O(1)-space two-pointer Trapping Rain Water algorithm, when "
                "height[left] <= height[right], why is it guaranteed safe to compute trapped "
                "water at index left using left_max without knowing the full right_max?"
            ),
            question_type="single_choice",
            category="Data Structures and Algorithms",
            subtopic="Sliding Window & Two Pointers",
            difficulty="Intermediate",
            options=_opts(
                "Because left_max is always strictly greater than right_max",
                "Because height[right] is a proven right wall at least as tall as height[left], and left_max <= height[right] holds whenever left_max is bounded by earlier bars",
                "Because trapped water only depends on the left neighbor bar",
                "Because the algorithm processes bars in sorted height order",
            ),
            correct_answers=["b"],
            explanation=(
                "Step 1: Trapped water at i is min(max_left(i), max_right(i)) - height[i]. "
                "Step 2: When height[left] <= height[right], any update to left_max comes "
                "from bars <= height[right] or an earlier branch where right moved past a "
                "taller bar, guaranteeing left_max <= max_right(left). Step 3: Hence left_max "
                "is always the limiting bottleneck at left."
            ),
            negative_marks=neg,
            tags=base_tags + ["two-pointers", "invariants"],
        ),
        _q(
            question_text=(
                "Which statements accurately describe the O(N) sliding window solution for "
                "Longest Substring Without Repeating Characters? (Select all that apply.)"
            ),
            question_type="multiple_select",
            category="Data Structures and Algorithms",
            subtopic="Sliding Window & Two Pointers",
            difficulty="Intermediate",
            options=_opts(
                "Storing each character's last seen index lets left jump directly to max(left, last_seen[ch] + 1)",
                "Taking max(left, last_seen[ch] + 1) prevents left from ever moving backward on stale duplicates",
                "Both time complexity and worst-case auxiliary space over an unbounded Unicode alphabet are O(N) and O(min(N, sigma))",
                "Whenever a duplicate is seen, left must reset all the way to 0",
            ),
            correct_answers=["a", "b", "c"],
            explanation=(
                "Step 1: Recording last_seen[ch] avoids shrinking left one character at a time "
                "(a). Step 2: Using max(left, last_seen[ch] + 1) ignores occurrences before "
                "the current window start (b). Step 3: Single pass is O(N) time and stores at "
                "most min(N, alphabet_size) entries (c). Resetting to 0 (d) is incorrect."
            ),
            negative_marks=neg,
            tags=base_tags + ["sliding-window", "strings"],
        ),
        _q(
            question_text=(
                "What does this Python variable sliding window function print for the longest "
                "subarray in [3, 1, 2, 7, 4, 2, 1, 1, 5] whose sum is at most 8?"
            ),
            question_type="code_output",
            category="Coding and Output Prediction",
            subtopic="Sliding Window & Two Pointers",
            difficulty="Intermediate",
            options=_opts("3", "4", "5", "6"),
            correct_answers=["b"],
            explanation=(
                "Step 1: Tracing right over [3, 1, 2, 7, 4, 2, 1, 1, 5]: window [3, 1, 2] has "
                "sum 6 (length 3). Adding 7 exceeds 8, shrinking to [7] (sum 7, len 1). "
                "Step 2: Adding 4 yields 11 -> [4] (len 1), then +2 +1 +1 reaches [4, 2, 1, 1] "
                "with sum 8 and length 4. Step 3: Adding 5 shrinks to [1, 1, 5] (sum 7, len 3). "
                "Maximum length printed is 4."
            ),
            code_snippet=(
                "nums = [3, 1, 2, 7, 4, 2, 1, 1, 5]\n"
                "k = 8\n"
                "left = curr = best = 0\n"
                "for right, val in enumerate(nums):\n"
                "    curr += val\n"
                "    while curr > k:\n"
                "        curr -= nums[left]\n"
                "        left += 1\n"
                "    best = max(best, right - left + 1)\n"
                "print(best)"
            ),
            language="python",
            negative_marks=neg,
            tags=base_tags + ["sliding-window", "python"],
        ),
        _q(
            question_text=(
                "What integer is printed by this Python sliding window trace computing the "
                "maximum consecutive 1s in [1, 0, 1, 1, 0, 1] when at most k = 1 zero can be flipped?"
            ),
            question_type="code_output",
            category="Coding and Output Prediction",
            subtopic="Sliding Window & Two Pointers",
            difficulty="Intermediate",
            options=_opts("3", "4", "5", "6"),
            correct_answers=["b"],
            explanation=(
                "Step 1: Indices 0..3 ([1, 0, 1, 1]) contain one zero, giving length 4. "
                "Step 2: At index 4 (second 0), zeros becomes 2 > 1, so left advances past "
                "index 1 to index 2, leaving [1, 1, 0] (length 3). Step 3: Index 5 gives "
                "[1, 1, 0, 1] (length 4). Final printed maximum is 4."
            ),
            code_snippet=(
                "bits = [1, 0, 1, 1, 0, 1]\n"
                "left = zeros = best = 0\n"
                "for right, b in enumerate(bits):\n"
                "    if b == 0:\n"
                "        zeros += 1\n"
                "    while zeros > 1:\n"
                "        if bits[left] == 0:\n"
                "            zeros -= 1\n"
                "        left += 1\n"
                "    best = max(best, right - left + 1)\n"
                "print(best)"
            ),
            language="python",
            negative_marks=neg,
            tags=base_tags + ["sliding-window", "python"],
        ),
        _q(
            question_text=(
                "What single-line list output is printed after running the Dutch National "
                "Flag 3-way partition in Python on [2, 0, 1, 2, 1, 0]?"
            ),
            question_type="code_output",
            category="Coding and Output Prediction",
            subtopic="Sliding Window & Two Pointers",
            difficulty="Intermediate",
            options=_opts(
                "[0, 0, 1, 1, 2, 2]",
                "[0, 1, 0, 1, 2, 2]",
                "[0, 0, 2, 1, 1, 2]",
                "[2, 2, 1, 1, 0, 0]",
            ),
            correct_answers=["a"],
            explanation=(
                "Step 1: Three pointers lo, mid, hi partition [0..lo-1] as 0s, [lo..mid-1] "
                "as 1s, and [hi+1..n-1] as 2s. Step 2: Notice when a[mid] == 2, we swap with "
                "a[hi] and decrement hi without incrementing mid because the swapped value is "
                "unexamined. Step 3: All 0s, 1s, and 2s end sorted as [0, 0, 1, 1, 2, 2]."
            ),
            code_snippet=(
                "a = [2, 0, 1, 2, 1, 0]\n"
                "lo, mid, hi = 0, 0, len(a) - 1\n"
                "while mid <= hi:\n"
                "    if a[mid] == 0:\n"
                "        a[lo], a[mid] = a[mid], a[lo]\n"
                "        lo += 1; mid += 1\n"
                "    elif a[mid] == 1:\n"
                "        mid += 1\n"
                "    else:\n"
                "        a[mid], a[hi] = a[hi], a[mid]\n"
                "        hi -= 1\n"
                "print(a)"
            ),
            language="python",
            negative_marks=neg,
            tags=base_tags + ["two-pointers", "python"],
        ),
        _q(
            question_text=(
                "How many contiguous non-empty subarrays of [1, 2, 1, 2] contain at most 2 "
                "distinct integers? (Enter a single integer.)"
            ),
            question_type="short_answer",
            category="Data Structures and Algorithms",
            subtopic="Sliding Window & Two Pointers",
            difficulty="Intermediate",
            options=[],
            correct_answers=["10"],
            explanation=(
                "Step 1: An array of length N = 4 has N * (N + 1) / 2 = 4 * 5 / 2 = 10 "
                "contiguous non-empty subarrays in total. Step 2: The entire array [1, 2, 1, 2] "
                "only contains 2 distinct values (1 and 2), so every subarray automatically "
                "has at most 2 distinct values. Answer: 10."
            ),
            negative_marks=neg,
            tags=base_tags + ["sliding-window", "counting"],
        ),
        # --- Subtopic B: Prefix Sums & Hashing (6 Qs: 2 SC, 1 MS, 2 CO, 1 SA) ---
        _q(
            question_text=(
                "In the O(N) Subarray Sum Equals K algorithm using a prefix-sum frequency "
                "map, why must we initialize counts[0] = 1 before iterating over the array?"
            ),
            question_type="single_choice",
            category="Data Structures and Algorithms",
            subtopic="Prefix Sums & Hashing",
            difficulty="Intermediate",
            options=_opts(
                "To avoid division by zero when computing average prefix sum",
                "To account for the empty prefix of sum 0 so subarrays starting at index 0 with total prefix == K are counted",
                "To guarantee the hash map resizes only once",
                "To handle negative array indices in Python",
            ),
            correct_answers=["b"],
            explanation=(
                "Step 1: A subarray nums[0..j] starting at index 0 has sum prefix[j] - 0. "
                "Step 2: When prefix[j] == K, the lookup target prefix[j] - K equals 0. "
                "Step 3: Initializing counts[0] = 1 represents the empty prefix before index 0 "
                "and ensures prefix-zero matches are counted."
            ),
            negative_marks=neg,
            tags=base_tags + ["prefix-sum", "hashing"],
        ),
        _q(
            question_text=(
                "In C++ or Java, when counting subarrays whose sum is divisible by positive "
                "integer K with negative elements present, why does raw (prefix % K) fail "
                "without normalization?"
            ),
            question_type="single_choice",
            category="Data Structures and Algorithms",
            subtopic="Prefix Sums & Hashing",
            difficulty="Intermediate",
            options=_opts(
                "C++ and Java raise an arithmetic exception on negative modulo",
                "In C++/Java, (-3) % 5 yields -3 instead of +2, causing equivalent modulo classes (-3 and +2) to hash to different buckets",
                "Prefix sums overflow 64-bit integers after 10 elements",
                "Java HashMap keys cannot hold negative integers",
            ),
            correct_answers=["b"],
            explanation=(
                "Step 1: Two prefix sums differing by a multiple of K must map to the same "
                "canonical remainder in [0, K-1]. Step 2: C++ and Java truncate toward zero, "
                "giving -3 for (-3) % 5 while 2 % 5 gives +2, even though 2 - (-3) = 5. "
                "Step 3: Normalizing via ((prefix % K) + K) % K maps both to 2."
            ),
            negative_marks=neg,
            tags=base_tags + ["prefix-sum", "modular-arithmetic"],
        ),
        _q(
            question_text=(
                "Which statements are true regarding Difference Arrays and 2D Prefix Sum "
                "matrices? (Select all that apply.)"
            ),
            question_type="multiple_select",
            category="Data Structures and Algorithms",
            subtopic="Prefix Sums & Hashing",
            difficulty="Intermediate",
            options=_opts(
                "A 1D difference array performs each range increment [L, R] += V in O(1) time via diff[L] += V and diff[R + 1] -= V",
                "Reconstructing final array values from a 1D difference array requires a single O(N) prefix-sum pass",
                "A 2D prefix sum answers arbitrary submatrix sum queries in O(1) using inclusion-exclusion",
                "A 1D difference array can return point queries after every single update in O(1) without rebuilding",
            ),
            correct_answers=["a", "b", "c"],
            explanation=(
                "Step 1: Difference arrays record endpoint deltas in O(1) (a) and recover "
                "values in one O(N) prefix pass (b), ideal for offline batch updates. "
                "Step 2: 2D prefix sums use P[r2][c2] - P[r1-1][c2] - P[r2][c1-1] + P[r1-1][c1-1] "
                "in O(1) (c). Step 3: Interleaved point queries require O(N) or a Fenwick tree, "
                "not O(1) on a plain diff array (d)."
            ),
            negative_marks=neg,
            tags=base_tags + ["prefix-sum", "difference-array"],
        ),
        _q(
            question_text=(
                "What integer count is printed by this Python prefix-sum hash map code "
                "counting subarrays in [1, 2, 1, 2, -1, 2] whose sum equals 3?"
            ),
            question_type="code_output",
            category="Coding and Output Prediction",
            subtopic="Prefix Sums & Hashing",
            difficulty="Intermediate",
            options=_opts("2", "3", "4", "5"),
            correct_answers=["c"],
            explanation=(
                "Step 1: Prefixes are 0->1->3->4->6->5->7 with counts initialized {0:1}. "
                "Step 2: Matches for (prefix - 3): at prefix 3 (need 0: +1), at 4 (need 1: +1), "
                "at 6 (need 3: +1), at 5 (need 2: +0), at 7 (need 4: +1). "
                "Step 3: Total matching subarrays ([1,2], [2,1], [1,2], [2,-1,2]) = 4."
            ),
            code_snippet=(
                "nums = [1, 2, 1, 2, -1, 2]\n"
                "counts = {0: 1}\n"
                "pref = ans = 0\n"
                "for x in nums:\n"
                "    pref += x\n"
                "    ans += counts.get(pref - 3, 0)\n"
                "    counts[pref] = counts.get(pref, 0) + 1\n"
                "print(ans)"
            ),
            language="python",
            negative_marks=neg,
            tags=base_tags + ["prefix-sum", "python"],
        ),
        _q(
            question_text=(
                "What integer is printed by this Python hash-set Longest Consecutive "
                "Sequence algorithm on [100, 4, 200, 1, 3, 2, 2]?"
            ),
            question_type="code_output",
            category="Coding and Output Prediction",
            subtopic="Prefix Sums & Hashing",
            difficulty="Intermediate",
            options=_opts("3", "4", "5", "6"),
            correct_answers=["b"],
            explanation=(
                "Step 1: Deduplicating into a set gives {1, 2, 3, 4, 100, 200}. "
                "Step 2: Only sequence starts (x where x - 1 is absent) trigger inner while "
                "loops: 1 walks 1->2->3->4 (length 4), 100 has length 1, 200 has length 1. "
                "Step 3: Printed maximum consecutive length is 4."
            ),
            code_snippet=(
                "s = set([100, 4, 200, 1, 3, 2, 2])\n"
                "best = 0\n"
                "for x in s:\n"
                "    if x - 1 not in s:\n"
                "        y = x\n"
                "        while y in s:\n"
                "            y += 1\n"
                "        best = max(best, y - x)\n"
                "print(best)"
            ),
            language="python",
            negative_marks=neg,
            tags=base_tags + ["hashing", "python"],
        ),
        _q(
            question_text=(
                "How many contiguous non-empty subarrays of [4, 5, 0, -2, -3, 1] have a "
                "sum divisible by 5? (Enter a single integer.)"
            ),
            question_type="short_answer",
            category="Data Structures and Algorithms",
            subtopic="Prefix Sums & Hashing",
            difficulty="Intermediate",
            options=[],
            correct_answers=["7"],
            explanation=(
                "Step 1: Compute running prefix sums and remainders mod 5 starting with rem 0 "
                "count = 1: sums are 4(rem 4), 9(rem 4), 9(rem 4), 7(rem 2), 4(rem 4), 5(rem 0). "
                "Step 2: Remainder frequencies are rem 0 -> 2, rem 4 -> 4, rem 2 -> 1. "
                "Step 3: Pairs = C(2, 2) + C(4, 2) + C(1, 2) = 1 + 6 + 0 = 7 subarrays."
            ),
            negative_marks=neg,
            tags=base_tags + ["prefix-sum", "modular-arithmetic"],
        ),
        # --- Subtopic C: Intervals & Binary Search on Answer (6 Qs: 2 SC, 1 MS, 2 CO, 1 SA) ---
        _q(
            question_text=(
                "To find the minimum number of conference rooms required for N meetings, "
                "you sort start times and end times separately and scan with two pointers. "
                "What are the time and extra space complexities of this approach?"
            ),
            question_type="single_choice",
            category="Data Structures and Algorithms",
            subtopic="Intervals & Binary Search on Answer",
            difficulty="Intermediate",
            options=_opts(
                "O(N^2) time and O(1) space",
                "O(N log N) time and O(N) space",
                "O(N) time and O(1) space",
                "O(N log N) time and O(log N) space without extracting separate arrays",
            ),
            correct_answers=["b"],
            explanation=(
                "Step 1: Extracting and sorting the N start times and N end times separately "
                "takes O(N) space and O(N log N) time. Step 2: The two-pointer sweep increments "
                "active rooms when start[i] < end[j] and frees a room otherwise in O(N) time. "
                "Step 3: Overall complexity is O(N log N) time and O(N) auxiliary space."
            ),
            negative_marks=neg,
            tags=base_tags + ["intervals", "complexity"],
        ),
        _q(
            question_text=(
                "In the O(log(min(m, n))) Median of Two Sorted Arrays algorithm partitioning "
                "array A at i and array B at j = (m + n + 1) // 2 - i, which condition "
                "confirms a valid median partition?"
            ),
            question_type="single_choice",
            category="Data Structures and Algorithms",
            subtopic="Intervals & Binary Search on Answer",
            difficulty="Intermediate",
            options=_opts(
                "A[i - 1] <= B[j] and B[j - 1] <= A[i]",
                "A[i] <= B[j] and A[i - 1] <= B[j - 1]",
                "A[i - 1] >= B[j] and B[j - 1] >= A[i]",
                "A[0] <= B[n - 1] and B[0] <= A[m - 1]",
            ),
            correct_answers=["a"],
            explanation=(
                "Step 1: Left half contains A[0..i-1] and B[0..j-1]; right half contains "
                "A[i..m-1] and B[j..n-1]. Step 2: Every left element is already <= every right "
                "element within its own sorted array, so we only need cross-array inequalities "
                "A[i - 1] <= B[j] and B[j - 1] <= A[i] (with +/-infinity sentinels at edges)."
            ),
            negative_marks=neg,
            tags=base_tags + ["binary-search", "divide-and-conquer"],
        ),
        _q(
            question_text=(
                "Which binary search update patterns over integer range [lo, hi] safely "
                "avoid infinite loops when finding the minimum or maximum valid value? "
                "(Select all that apply.)"
            ),
            question_type="multiple_select",
            category="Data Structures and Algorithms",
            subtopic="Intervals & Binary Search on Answer",
            difficulty="Intermediate",
            options=_opts(
                "Finding minimum valid x: mid = lo + (hi - lo) // 2; if valid(mid): hi = mid else: lo = mid + 1 (loop while lo < hi)",
                "Finding maximum valid x: mid = lo + (hi - lo + 1) // 2; if valid(mid): lo = mid else: hi = mid - 1 (loop while lo < hi)",
                "Finding maximum valid x: mid = lo + (hi - lo) // 2; if valid(mid): lo = mid else: hi = mid - 1 (loop while lo < hi)",
                "Recording ans = mid and always stepping lo = mid + 1 or hi = mid - 1 with loop condition while lo <= hi",
            ),
            correct_answers=["a", "b", "d"],
            explanation=(
                "Step 1: Floor midpoint can equal lo when hi = lo + 1, so lo = mid in (c) "
                "loops forever when valid(mid) is true. Step 2: Ceiling midpoint in (b) prevents "
                "stalling on lo = mid; floor midpoint with hi = mid in (a) strictly shrinks "
                "range; and saving ans with strict +/-1 bounds in (d) always terminates."
            ),
            negative_marks=neg,
            tags=base_tags + ["binary-search", "debugging"],
        ),
        _q(
            question_text=(
                "What minimum integer eating speed k is printed by this Python Binary Search "
                "on Answer solution for piles = [3, 6, 7, 11] within h = 8 hours?"
            ),
            question_type="code_output",
            category="Coding and Output Prediction",
            subtopic="Intervals & Binary Search on Answer",
            difficulty="Intermediate",
            options=_opts("3", "4", "5", "6"),
            correct_answers=["b"],
            explanation=(
                "Step 1: Total hours at speed k is sum(ceil(p / k)). Step 2: At k = 3, hours = "
                "1 + 2 + 3 + 4 = 10 > 8 (infeasible). Step 3: At k = 4, hours = 1 + 2 + 2 + 3 "
                "= 8 <= 8 (feasible). Binary search converges to minimum speed 4."
            ),
            code_snippet=(
                "piles = [3, 6, 7, 11]\n"
                "lo, hi = 1, max(piles)\n"
                "while lo < hi:\n"
                "    mid = (lo + hi) // 2\n"
                "    hrs = sum((p + mid - 1) // mid for p in piles)\n"
                "    if hrs <= 8:\n"
                "        hi = mid\n"
                "    else:\n"
                "        lo = mid + 1\n"
                "print(lo)"
            ),
            language="python",
            negative_marks=neg,
            tags=base_tags + ["binary-search", "python"],
        ),
        _q(
            question_text=(
                "What space-separated merged interval count and final end time are printed "
                "by this C++ interval merge program?"
            ),
            question_type="code_output",
            category="Coding and Output Prediction",
            subtopic="Intervals & Binary Search on Answer",
            difficulty="Intermediate",
            options=_opts("2 12", "3 12", "2 10", "4 12"),
            correct_answers=["a"],
            explanation=(
                "Step 1: Sorting pairs by start time preserves order {1,4}, {2,6}, {8,10}, "
                "{9,12}. Step 2: {1,4} and {2,6} overlap (2 <= 4), merging into {1,6}. "
                "Step 3: {8,10} starts after 6, starting a second interval, then {9,12} merges "
                "to {8,12}. Result has 2 intervals and last end = 12, printing 2 12."
            ),
            code_snippet=(
                "#include <iostream>\n"
                "#include <vector>\n"
                "#include <algorithm>\n"
                "using namespace std;\n"
                "int main() {\n"
                "    vector<pair<int,int>> iv = {{8,10},{1,4},{9,12},{2,6}};\n"
                "    sort(iv.begin(), iv.end());\n"
                "    vector<pair<int,int>> res;\n"
                "    for (auto &p : iv) {\n"
                "        if (res.empty() || res.back().second < p.first)\n"
                "            res.push_back(p);\n"
                "        else\n"
                "            res.back().second = max(res.back().second, p.second);\n"
                "    }\n"
                "    cout << res.size() << ' ' << res.back().second;\n"
                "    return 0;\n"
                "}"
            ),
            language="cpp",
            negative_marks=neg,
            tags=base_tags + ["intervals", "cpp"],
        ),
        _q(
            question_text=(
                "What is the minimum number of meeting rooms needed to schedule all four "
                "half-open intervals [[0, 30], [5, 10], [15, 20], [10, 25]] without conflict? "
                "(Enter a single integer.)"
            ),
            question_type="short_answer",
            category="Data Structures and Algorithms",
            subtopic="Intervals & Binary Search on Answer",
            difficulty="Intermediate",
            options=[],
            correct_answers=["3"],
            explanation=(
                "Step 1: Sorted starts = [0, 5, 10, 15]; sorted ends = [10, 20, 25, 30]. "
                "Step 2: At t=0 (+1 -> 1), t=5 (+1 -> 2), t=10 ([5,10] ends and [10,25] starts "
                "-> still 2), t=15 (15 < 20 so +1 -> 3 concurrent meetings: [0,30], [10,25], [15,20]). "
                "Minimum rooms required = 3."
            ),
            negative_marks=neg,
            tags=base_tags + ["intervals", "heap"],
        ),
        # --- Subtopic D: String Matching & Parsing (5 Qs: 2 SC, 1 MS, 1 CO, 1 SA) ---
        _q(
            question_text=(
                "During KMP Longest Prefix Suffix (LPS) table construction on a pattern of "
                "length M, why is the total runtime O(M) despite the inner fallback while loop?"
            ),
            question_type="single_choice",
            category="Data Structures and Algorithms",
            subtopic="String Matching & Parsing",
            difficulty="Intermediate",
            options=_opts(
                "Because the inner while loop runs at most twice per character",
                "Because each match increments length by at most 1 (at most M increments total), and each inner fallback strictly decreases length by at least 1",
                "Because KMP uses a rolling hash to skip mismatches in O(1)",
                "Because LPS values never exceed M / 2",
            ),
            correct_answers=["b"],
            explanation=(
                "Step 1: Let len track the matched prefix length. Across the outer loop of M "
                "steps, len increases by 1 at most M times. Step 2: Every iteration of "
                "len = lps[len - 1] strictly decreases len while len >= 0. Step 3: By "
                "potential/aggregate analysis, total while-loop steps cannot exceed M, giving O(M)."
            ),
            negative_marks=neg,
            tags=base_tags + ["kmp", "amortized"],
        ),
        _q(
            question_text=(
                "In Rabin-Karp substring search using a polynomial rolling hash modulo prime P, "
                "what step is mandatory whenever the rolling hash of a window equals the "
                "pattern's hash?"
            ),
            question_type="single_choice",
            category="Data Structures and Algorithms",
            subtopic="String Matching & Parsing",
            difficulty="Intermediate",
            options=_opts(
                "Report a match immediately without comparing characters",
                "Verify the window characters directly against the pattern to rule out hash collisions (spurious hits)",
                "Recompute the prime modulus P dynamically",
                "Reverse the window string before advancing",
            ),
            correct_answers=["b"],
            explanation=(
                "Step 1: Because distinct strings of length M can collide modulo P, hash "
                "equality is necessary but not sufficient for string equality. Step 2: Checking "
                "text[i..i+M-1] == pattern eliminates false-positive spurious hits."
            ),
            negative_marks=neg,
            tags=base_tags + ["rabin-karp", "strings"],
        ),
        _q(
            question_text=(
                "Which string algorithms achieve worst-case O(N) or O(N + M) linear time "
                "complexity on text length N and pattern length M? (Select all that apply.)"
            ),
            question_type="multiple_select",
            category="Data Structures and Algorithms",
            subtopic="String Matching & Parsing",
            difficulty="Intermediate",
            options=_opts(
                "Knuth-Morris-Pratt (KMP) exact pattern matching",
                "Z-algorithm prefix-substring length computation",
                "Manacher's algorithm for longest palindromic substring",
                "Naive brute-force sliding comparison on worst-case inputs like 'aaaa...ab'",
            ),
            correct_answers=["a", "b", "c"],
            explanation=(
                "Step 1: KMP (a) and the Z-algorithm (b) run in O(N + M) worst-case time by "
                "reusing matched prefix borders. Step 2: Manacher's algorithm (c) exploits "
                "palindrome symmetry to run in O(N) time. Step 3: Naive matching (d) degrades "
                "to O(N * M) worst-case time."
            ),
            negative_marks=neg,
            tags=base_tags + ["strings", "complexity"],
        ),
        _q(
            question_text=(
                "What list is printed by this Python KMP LPS (Longest Proper Prefix which is "
                "also Suffix) builder for pattern 'ababaab'?"
            ),
            question_type="code_output",
            category="Coding and Output Prediction",
            subtopic="String Matching & Parsing",
            difficulty="Intermediate",
            options=_opts(
                "[0, 0, 1, 2, 3, 1, 2]",
                "[0, 0, 1, 2, 3, 0, 1]",
                "[0, 1, 1, 2, 3, 1, 2]",
                "[0, 0, 1, 2, 2, 1, 2]",
            ),
            correct_answers=["a"],
            explanation=(
                "Step 1: For 'ababaab': i=0->0, i=1('b')!= 'a'->0, i=2('a')->1, i=3('b')->2, "
                "i=4('a')->3. Step 2: At i=5('a'), pat[5]='a' != pat[3]='b', so length falls "
                "back to lps[2]=1; pat[5]='a' != pat[1]='b', falls back to lps[0]=0; now "
                "pat[5]=='pat[0]' ('a'=='a') -> lps[5]=1. Step 3: i=6('b')==pat[1] -> lps[6]=2. "
                "Output is [0, 0, 1, 2, 3, 1, 2]."
            ),
            code_snippet=(
                "p = 'ababaab'\n"
                "lps = [0] * len(p)\n"
                "length, i = 0, 1\n"
                "while i < len(p):\n"
                "    if p[i] == p[length]:\n"
                "        length += 1\n"
                "        lps[i] = length\n"
                "        i += 1\n"
                "    elif length:\n"
                "        length = lps[length - 1]\n"
                "    else:\n"
                "        i += 1\n"
                "print(lps)"
            ),
            language="python",
            negative_marks=neg,
            tags=base_tags + ["kmp", "python"],
        ),
        _q(
            question_text=(
                "For the string 'aabaaab', what is the length of the longest proper prefix "
                "that is also a suffix (the last element of its KMP LPS array)? (Enter a "
                "single integer.)"
            ),
            question_type="short_answer",
            category="Data Structures and Algorithms",
            subtopic="String Matching & Parsing",
            difficulty="Intermediate",
            options=[],
            correct_answers=["3"],
            explanation=(
                "Step 1: Proper prefixes of 'aabaaab' are 'a', 'aa', 'aab', 'aaba', 'aabaa', "
                "'aabaaa'. Step 2: Proper suffixes are 'b', 'ab', 'aab', 'aaab', 'baaab', "
                "'abaaab'. Step 3: The longest string appearing in both sets is 'aab', which "
                "has length 3 (LPS array: [0, 1, 0, 1, 2, 2, 3])."
            ),
            negative_marks=neg,
            tags=base_tags + ["kmp", "strings"],
        ),
    ]


def _google_round_3_questions() -> list[dict]:
    """Google Round 3: Trees, Graphs & Dynamic Programming (20 Qs: 7 SC, 3 MS, 7 CO, 3 SA)."""
    neg = 0.25
    base_tags = ["google", "google-test-suit", "round-3"]
    return [
        # --- Subtopic A: Graphs (BFS/DFS, Topo Sort, Dijkstra, DSU) (6 Qs: 2 SC, 1 MS, 2 CO, 1 SA) ---
        _q(
            question_text=(
                "Why can Dijkstra's shortest-path algorithm produce an incorrect shortest "
                "distance when a graph contains negative edge weights, even if there are no "
                "negative-weight cycles?"
            ),
            question_type="single_choice",
            category="Data Structures and Algorithms",
            subtopic="Graphs (BFS, Topo Sort, Dijkstra, DSU)",
            difficulty="Advanced",
            options=_opts(
                "Because a min-heap cannot store negative integers",
                "Because Dijkstra greedily finalizes the closest unsettled vertex assuming future paths cannot decrease an already-settled distance, which fails with negative edges",
                "Because adjacency lists cannot represent directed negative edges",
                "Because Dijkstra visits vertices in BFS hop order rather than weight order",
            ),
            correct_answers=["b"],
            explanation=(
                "Step 1: Dijkstra assumes all edge weights are non-negative so any path "
                "extending an unsettled vertex can only have distance >= the current popped "
                "minimum. Step 2: With a negative edge, a longer initial path can drop below "
                "an already-finalized vertex's distance later. Step 3: Because Dijkstra does "
                "not re-propagate updates from settled nodes, it returns a suboptimal path."
            ),
            negative_marks=neg,
            tags=base_tags + ["dijkstra", "graphs"],
        ),
        _q(
            question_text=(
                "When running Kahn's BFS topological sort on a directed graph with V vertices "
                "using an in-degree array, how do you detect whether the graph contains at "
                "least one directed cycle?"
            ),
            question_type="single_choice",
            category="Data Structures and Algorithms",
            subtopic="Graphs (BFS, Topo Sort, Dijkstra, DSU)",
            difficulty="Advanced",
            options=_opts(
                "Check whether any vertex initially has out-degree equal to zero",
                "Check whether the number of vertices popped and appended to the topological order is strictly less than V",
                "Check whether the graph has more than V - 1 edges",
                "Check whether the queue ever contains more than two vertices simultaneously",
            ),
            correct_answers=["b"],
            explanation=(
                "Step 1: Every vertex participating in a directed cycle (or reachable only "
                "from a cycle) always maintains in-degree >= 1 because its cycle predecessor "
                "never gets popped. Step 2: Therefore, Kahn's algorithm stops before popping "
                "all V vertices if and only if a directed cycle exists."
            ),
            negative_marks=neg,
            tags=base_tags + ["topological-sort", "graphs"],
        ),
        _q(
            question_text=(
                "Which statements accurately describe Disjoint Set Union (Union-Find) "
                "implemented with both path compression and union by rank? (Select all that apply.)"
            ),
            question_type="multiple_select",
            category="Data Structures and Algorithms",
            subtopic="Graphs (BFS, Topo Sort, Dijkstra, DSU)",
            difficulty="Advanced",
            options=_opts(
                "A sequence of M find/union operations over N elements runs in amortized O(M * alpha(N)) time, where alpha is the inverse Ackermann function",
                "It detects cycles in an undirected graph as edges are added incrementally",
                "It powers Kruskal's Minimum Spanning Tree algorithm to test whether an edge connects two separate components",
                "It can compute shortest weighted paths in directed graphs in O(alpha(N)) time per query",
            ),
            correct_answers=["a", "b", "c"],
            explanation=(
                "Step 1: Combining path compression and union by rank achieves near-constant "
                "amortized O(alpha(N)) per operation (a). Step 2: Two endpoints sharing the "
                "same root indicate an undirected cycle (b), which Kruskal's MST uses to skip "
                "cycle-forming edges (c). Step 3: DSU tracks equivalence classes, not shortest "
                "directed path weights (d)."
            ),
            negative_marks=neg,
            tags=base_tags + ["union-find", "graphs"],
        ),
        _q(
            question_text=(
                "What maximum shortest distance to the nearest 1 is printed by this Python "
                "multi-source BFS over a 3x3 binary grid?"
            ),
            question_type="code_output",
            category="Coding and Output Prediction",
            subtopic="Graphs (BFS, Topo Sort, Dijkstra, DSU)",
            difficulty="Advanced",
            options=_opts("1", "2", "3", "4"),
            correct_answers=["b"],
            explanation=(
                "Step 1: Both cells with value 1 at (0,0) and (2,2) start in the queue at "
                "distance 0. Step 2: Distance-1 neighbors are (0,1), (1,0), (1,2), and (2,1). "
                "Step 3: Remaining cells (0,2), (1,1), and (2,0) are reached in wave 2 at "
                "distance 2. Maximum distance printed is 2."
            ),
            code_snippet=(
                "from collections import deque\n"
                "g = [[1, 0, 0], [0, 0, 0], [0, 0, 1]]\n"
                "q = deque()\n"
                "dist = [[-1]*3 for _ in range(3)]\n"
                "for r in range(3):\n"
                "    for c in range(3):\n"
                "        if g[r][c] == 1:\n"
                "            dist[r][c] = 0\n"
                "            q.append((r, c))\n"
                "while q:\n"
                "    r, c = q.popleft()\n"
                "    for dr, dc in ((1,0),(-1,0),(0,1),(0,-1)):\n"
                "        nr, nc = r + dr, c + dc\n"
                "        if 0 <= nr < 3 and 0 <= nc < 3 and dist[nr][nc] == -1:\n"
                "            dist[nr][nc] = dist[r][c] + 1\n"
                "            q.append((nr, nc))\n"
                "print(max(max(row) for row in dist))"
            ),
            language="python",
            negative_marks=neg,
            tags=base_tags + ["bfs", "python"],
        ),
        _q(
            question_text=(
                "What integer number of remaining connected components is printed by this "
                "C++ Disjoint Set Union trace after processing four edges?"
            ),
            question_type="code_output",
            category="Coding and Output Prediction",
            subtopic="Graphs (BFS, Topo Sort, Dijkstra, DSU)",
            difficulty="Advanced",
            options=_opts("1", "2", "3", "4"),
            correct_answers=["b"],
            explanation=(
                "Step 1: Start with 5 isolated components {0},{1},{2},{3},{4}. "
                "Step 2: unite(0,1) -> 4; unite(1,2) -> 3; unite(3,4) -> 2. "
                "Step 3: unite(0,2) finds find(0) == find(2), so it is redundant and does not "
                "decrement comp. Final printed component count is 2."
            ),
            code_snippet=(
                "#include <iostream>\n"
                "#include <vector>\n"
                "using namespace std;\n"
                "int findp(vector<int>& p, int x) {\n"
                "    return p[x] == x ? x : p[x] = findp(p, p[x]);\n"
                "}\n"
                "int main() {\n"
                "    vector<int> p = {0, 1, 2, 3, 4};\n"
                "    int comp = 5;\n"
                "    int edges[4][2] = {{0,1},{1,2},{3,4},{0,2}};\n"
                "    for (auto &e : edges) {\n"
                "        int a = findp(p, e[0]), b = findp(p, e[1]);\n"
                "        if (a != b) { p[b] = a; comp--; }\n"
                "    }\n"
                "    cout << comp;\n"
                "    return 0;\n"
                "}"
            ),
            language="cpp",
            negative_marks=neg,
            tags=base_tags + ["union-find", "cpp"],
        ),
        _q(
            question_text=(
                "What is the maximum possible number of directed edges in a simple Directed "
                "Acyclic Graph (DAG) with 6 vertices and no self-loops or parallel edges? "
                "(Enter a single integer.)"
            ),
            question_type="short_answer",
            category="Data Structures and Algorithms",
            subtopic="Graphs (BFS, Topo Sort, Dijkstra, DSU)",
            difficulty="Advanced",
            options=[],
            correct_answers=["15"],
            explanation=(
                "Step 1: Any DAG admits a topological ordering v1, v2, ..., v6 such that "
                "every directed edge (vi, vj) satisfies i < j. Step 2: To maximize edges "
                "without forming a cycle, include every forward pair (vi, vj) with i < j. "
                "Step 3: Count = 6 * 5 / 2 = 15 directed edges."
            ),
            negative_marks=neg,
            tags=base_tags + ["dag", "graphs"],
        ),
        # --- Subtopic B: Trees & BST/LCA (5 Qs: 2 SC, 1 MS, 2 CO) ---
        _q(
            question_text=(
                "In the O(N) post-order recursive Lowest Common Ancestor (LCA) algorithm on a "
                "general binary tree containing distinct nodes p and q, when the current node "
                "receives non-null returns from both its left and right subtrees, what does "
                "that prove?"
            ),
            question_type="single_choice",
            category="Data Structures and Algorithms",
            subtopic="Trees & BST / LCA",
            difficulty="Advanced",
            options=_opts(
                "One target is in the left subtree and the other is in the right subtree, making the current node their LCA",
                "Both p and q reside strictly inside the left subtree",
                "The binary tree must be a valid Binary Search Tree",
                "The current node is a leaf node",
            ),
            correct_answers=["a"],
            explanation=(
                "Step 1: The recursive helper returns non-null if and only if its subtree "
                "contains p, q, or their LCA. Step 2: Because p and q are distinct and left "
                "and right subtrees are disjoint, both returning non-null means one target "
                "lives on the left and the other on the right. Step 3: Therefore the current "
                "node is their deepest common ancestor."
            ),
            negative_marks=neg,
            tags=base_tags + ["trees", "lca"],
        ),
        _q(
            question_text=(
                "Using Binary Lifting (jump pointers up[v][k] for 2^k-th ancestor) on a "
                "rooted tree of N nodes, what are the preprocessing time/space complexity "
                "and per-query LCA time complexity?"
            ),
            question_type="single_choice",
            category="Data Structures and Algorithms",
            subtopic="Trees & BST / LCA",
            difficulty="Advanced",
            options=_opts(
                "O(N) preprocessing, O(1) space, O(N) per query",
                "O(N log N) preprocessing time and space, O(log N) per query",
                "O(N^2) preprocessing time and space, O(1) per query",
                "O(N log N) preprocessing, O(N) space, O(log^2 N) per query",
            ),
            correct_answers=["b"],
            explanation=(
                "Step 1: Each of the N nodes stores ceil(log2 N) ancestor pointers, requiring "
                "O(N log N) space and O(N log N) DP transition time up[v][k] = up[up[v][k-1]][k-1]. "
                "Step 2: Equalizing depths and lifting both nodes together inspects log2 N "
                "powers of two, taking O(log N) per LCA query."
            ),
            negative_marks=neg,
            tags=base_tags + ["trees", "binary-lifting"],
        ),
        _q(
            question_text=(
                "Which statements about Binary Trees and Binary Search Trees are true? "
                "(Select all that apply.)"
            ),
            question_type="multiple_select",
            category="Data Structures and Algorithms",
            subtopic="Trees & BST / LCA",
            difficulty="Advanced",
            options=_opts(
                "Preorder traversal combined with explicit null markers uniquely serializes and reconstructs any general binary tree",
                "Morris Inorder Traversal traverses a binary tree in O(N) time using O(1) auxiliary space by temporarily threading predecessors",
                "In a BST with distinct keys, the inorder successor of a node with a right child is the leftmost node in its right subtree",
                "Preorder traversal alone without null markers uniquely reconstructs any general binary tree",
            ),
            correct_answers=["a", "b", "c"],
            explanation=(
                "Step 1: Including null markers in preorder fixes every empty child boundary "
                "(a), whereas preorder alone is ambiguous across shapes (d). Step 2: Morris "
                "threading uses temporary right pointers to avoid recursion stack (b). "
                "Step 3: The minimum key greater than a node with a right subtree is the "
                "leftmost descendant of that right subtree (c)."
            ),
            negative_marks=neg,
            tags=base_tags + ["trees", "bst"],
        ),
        _q(
            question_text=(
                "What integer edge-count diameter is printed by this Python post-order DFS "
                "over the specified 7-node binary tree?"
            ),
            question_type="code_output",
            category="Coding and Output Prediction",
            subtopic="Trees & BST / LCA",
            difficulty="Advanced",
            options=_opts("3", "4", "5", "6"),
            correct_answers=["b"],
            explanation=(
                "Step 1: Tree structure: 1 has children (2, 3); 2 has (4, 5); 4 has left 6; "
                "5 has right 7. Step 2: Heights (node counts below): h(6)=1, h(4)=2, h(7)=1, "
                "h(5)=2. At node 2, left+right edge path = 2 + 2 = 4 (path 6-4-2-5-7). "
                "Step 3: At root 1, left height=3 and right height=1 -> 3 + 1 = 4. Printed "
                "maximum diameter is 4."
            ),
            code_snippet=(
                "tree = {1: (2, 3), 2: (4, 5), 3: (None, None),\n"
                "        4: (6, None), 5: (None, 7), 6: (None, None), 7: (None, None)}\n"
                "best = 0\n"
                "def height(u):\n"
                "    global best\n"
                "    if u is None:\n"
                "        return 0\n"
                "    l = height(tree[u][0])\n"
                "    r = height(tree[u][1])\n"
                "    best = max(best, l + r)\n"
                "    return 1 + max(l, r)\n"
                "height(1)\n"
                "print(best)"
            ),
            language="python",
            negative_marks=neg,
            tags=base_tags + ["trees", "dfs", "python"],
        ),
        _q(
            question_text=(
                "What 3rd-smallest integer key is printed by this iterative Python BST "
                "inorder traversal?"
            ),
            question_type="code_output",
            category="Coding and Output Prediction",
            subtopic="Trees & BST / LCA",
            difficulty="Advanced",
            options=_opts("3", "4", "5", "6"),
            correct_answers=["b"],
            explanation=(
                "Step 1: BST nodes: root 5 -> left 3 (left 2, right 4), right 7 (left 6). "
                "Step 2: Iterative inorder pushes 5, 3, 2; pops 2 (k=2), pops 3 (k=1), pushes "
                "right child 4 and pops 4 (k=0). Step 3: Break and print 4."
            ),
            code_snippet=(
                "bst = {5: (3, 7), 3: (2, 4), 7: (6, None),\n"
                "       2: (None, None), 4: (None, None), 6: (None, None)}\n"
                "st, cur, k = [], 5, 3\n"
                "while st or cur is not None:\n"
                "    while cur is not None:\n"
                "        st.append(cur)\n"
                "        cur = bst[cur][0]\n"
                "    cur = st.pop()\n"
                "    k -= 1\n"
                "    if k == 0:\n"
                "        print(cur)\n"
                "        break\n"
                "    cur = bst[cur][1]"
            ),
            language="python",
            negative_marks=neg,
            tags=base_tags + ["bst", "python"],
        ),
        # --- Subtopic C: Dynamic Programming & Memoization (5 Qs: 2 SC, 0 MS, 2 CO, 1 SA) ---
        _q(
            question_text=(
                "When optimizing 0/1 Knapsack from a 2D table to a 1D dp[0..W] array, why "
                "must the inner capacity loop iterate backward from W down to weight[i]?"
            ),
            question_type="single_choice",
            category="Data Structures and Algorithms",
            subtopic="Dynamic Programming & Memoization",
            difficulty="Advanced",
            options=_opts(
                "To avoid negative array indexing in C++",
                "To ensure dp[w - weight[i]] still reflects the previous item row so each item is used at most once rather than multiple times",
                "Because backward iteration sorts items by value density automatically",
                "Because forward iteration runs in O(W^2) time instead of O(W)",
            ),
            correct_answers=["b"],
            explanation=(
                "Step 1: The transition dp[w] = max(dp[w], val[i] + dp[w - wt[i]]) reads "
                "a smaller capacity w - wt[i]. Step 2: Updating w from W down to wt[i] reads "
                "dp[w - wt[i]] before it is overwritten in the current iteration (using row i-1). "
                "Step 3: Forward iteration would reuse updated values from row i, turning 0/1 "
                "Knapsack into Unbounded Knapsack."
            ),
            negative_marks=neg,
            tags=base_tags + ["dp", "knapsack"],
        ),
        _q(
            question_text=(
                "In the O(N log N) patience-sorting Longest Increasing Subsequence algorithm, "
                "suppose you want the longest STRICTLY increasing subsequence. Which binary "
                "search function should locate the replacement index in the tails array?"
            ),
            question_type="single_choice",
            category="Data Structures and Algorithms",
            subtopic="Dynamic Programming & Memoization",
            difficulty="Advanced",
            options=_opts(
                "bisect_right (first element strictly greater than x)",
                "bisect_left (first element greater than or equal to x)",
                "Linear scan from the right stopping at the first element < x",
                "bisect_left on the reversed tails array",
            ),
            correct_answers=["b"],
            explanation=(
                "Step 1: In strictly increasing subsequences, duplicate values cannot extend "
                "an existing tail of equal value. Step 2: bisect_left finds the leftmost "
                "index where tails[idx] >= x, replacing an equal tail in-place instead of "
                "extending length. Step 3: bisect_right would allow equal elements (non-decreasing)."
            ),
            negative_marks=neg,
            tags=base_tags + ["dp", "lis", "binary-search"],
        ),
        _q(
            question_text=(
                "What minimum coin count is printed by this Python 1D Dynamic Programming "
                "Coin Change trace for amount = 11 with coins = [1, 5, 6, 9]?"
            ),
            question_type="code_output",
            category="Coding and Output Prediction",
            subtopic="Dynamic Programming & Memoization",
            difficulty="Advanced",
            options=_opts("1", "2", "3", "4"),
            correct_answers=["b"],
            explanation=(
                "Step 1: A naive greedy pick would take 9 + 1 + 1 = 3 coins. Step 2: Bottom-up "
                "DP evaluates dp[5]=1, dp[6]=1, and at a=11 checks dp[11-5]+1 = 2 and "
                "dp[11-6]+1 = 2, beating dp[11-9]+1 = dp[2]+1 = 3. Step 3: Printed answer is 2."
            ),
            code_snippet=(
                "coins = [1, 5, 6, 9]\n"
                "amt = 11\n"
                "dp = [amt + 1] * (amt + 1)\n"
                "dp[0] = 0\n"
                "for a in range(1, amt + 1):\n"
                "    for c in coins:\n"
                "        if a >= c:\n"
                "            dp[a] = min(dp[a], 1 + dp[a - c])\n"
                "print(dp[amt])"
            ),
            language="python",
            negative_marks=neg,
            tags=base_tags + ["dp", "python"],
        ),
        _q(
            question_text=(
                "What integer number of unique paths is printed by this Python DP script on "
                "a 3x3 grid containing a blocked obstacle at the center cell (1, 1)?"
            ),
            question_type="code_output",
            category="Coding and Output Prediction",
            subtopic="Dynamic Programming & Memoization",
            difficulty="Advanced",
            options=_opts("1", "2", "3", "6"),
            correct_answers=["b"],
            explanation=(
                "Step 1: Starting dp = [1, 0, 0]: row 0 yields [1, 1, 1]. Step 2: Row 1 has "
                "obstacle at col 1, resetting dp[1] = 0 -> [1, 0, 1]. Step 3: Row 2 computes "
                "dp[0]=1, dp[1]=1+0=1, dp[2]=1+1=2. Only 2 perimeter paths avoid center (1, 1)."
            ),
            code_snippet=(
                "grid = [[0, 0, 0], [0, 1, 0], [0, 0, 0]]\n"
                "dp = [1, 0, 0]\n"
                "for row in grid:\n"
                "    for c in range(3):\n"
                "        if row[c] == 1:\n"
                "            dp[c] = 0\n"
                "        elif c > 0:\n"
                "            dp[c] += dp[c - 1]\n"
                "print(dp[-1])"
            ),
            language="python",
            negative_marks=neg,
            tags=base_tags + ["dp", "grid", "python"],
        ),
        _q(
            question_text=(
                "What is the length of the Longest Strictly Increasing Subsequence (LIS) of "
                "[10, 9, 2, 5, 3, 7, 101, 18]? (Enter a single integer.)"
            ),
            question_type="short_answer",
            category="Data Structures and Algorithms",
            subtopic="Dynamic Programming & Memoization",
            difficulty="Advanced",
            options=[],
            correct_answers=["4"],
            explanation=(
                "Step 1: Trace patience-sorting tails: 10->[10], 9->[9], 2->[2], 5->[2,5], "
                "3->[2,3], 7->[2,3,7], 101->[2,3,7,101], 18->[2,3,7,18]. "
                "Step 2: One valid LIS is [2, 3, 7, 18] (or [2, 5, 7, 101]), of length 4."
            ),
            negative_marks=neg,
            tags=base_tags + ["dp", "lis"],
        ),
        # --- Subtopic D: Heaps & Monotonic Stacks (4 Qs: 1 SC, 1 MS, 1 CO, 1 SA) ---
        _q(
            question_text=(
                "When maintaining a running median of an integer stream using a max-heap "
                "for the lower half and a min-heap for the upper half, which size invariant "
                "guarantees O(1) median lookup?"
            ),
            question_type="single_choice",
            category="Data Structures and Algorithms",
            subtopic="Heaps & Monotonic Stacks",
            difficulty="Advanced",
            options=_opts(
                "Both heaps must always contain the exact same number of elements even for odd N",
                "Every element in lower_max_heap <= every element in upper_min_heap, and len(lower) - len(upper) is kept in {0, 1}",
                "upper_min_heap must always hold twice as many elements as lower_max_heap",
                "Both heaps must be re-sorted with mergesort after each insertion",
            ),
            correct_answers=["b"],
            explanation=(
                "Step 1: Ordering invariant ensures lower_max_heap.top <= upper_min_heap.top. "
                "Step 2: Keeping size difference in {0, 1} means for odd N, the median is "
                "lower_max_heap.top, and for even N, it is the average of both heap tops—both "
                "accessible in O(1) without popping."
            ),
            negative_marks=neg,
            tags=base_tags + ["heaps", "streaming"],
        ),
        _q(
            question_text=(
                "Which classic problems can be solved in linear O(N) time using a monotonic "
                "stack or monotonic deque? (Select all that apply.)"
            ),
            question_type="multiple_select",
            category="Data Structures and Algorithms",
            subtopic="Heaps & Monotonic Stacks",
            difficulty="Advanced",
            options=_opts(
                "Next Greater Element for every index in an array",
                "Largest Rectangle Area in a Histogram",
                "Sliding Window Maximum over fixed window size k",
                "All-Pairs Shortest Paths in an arbitrary weighted directed graph",
            ),
            correct_answers=["a", "b", "c"],
            explanation=(
                "Step 1: Next Greater Element (a) and Largest Rectangle in Histogram (b) use "
                "a monotonic stack where each index is pushed and popped at most once -> O(N). "
                "Step 2: Sliding Window Maximum (c) uses a monotonic decreasing deque in O(N). "
                "Step 3: All-Pairs Shortest Paths (d) requires O(V^3) Floyd-Warshall or repeated SSSP."
            ),
            negative_marks=neg,
            tags=base_tags + ["monotonic-stack", "complexity"],
        ),
        _q(
            question_text=(
                "What list of wait days until a warmer temperature is printed by this Python "
                "monotonic decreasing stack on [73, 74, 75, 71, 69, 72, 76, 73]?"
            ),
            question_type="code_output",
            category="Coding and Output Prediction",
            subtopic="Heaps & Monotonic Stacks",
            difficulty="Advanced",
            options=_opts(
                "[1, 1, 4, 2, 1, 1, 0, 0]",
                "[1, 1, 3, 2, 1, 1, 0, 0]",
                "[1, 2, 4, 2, 1, 1, 0, 0]",
                "[0, 1, 4, 2, 1, 1, 0, 0]",
            ),
            correct_answers=["a"],
            explanation=(
                "Step 1: 73 pops at 74 (1-0=1); 74 pops at 75 (2-1=1). Step 2: 75, 71, 69 stay "
                "until 72 pops 69 (5-4=1) and 71 (5-3=2). Step 3: 76 pops 72 (6-5=1) and 75 "
                "(6-2=4). Trailing 76 and 73 have no warmer day (0, 0). Output: [1, 1, 4, 2, 1, 1, 0, 0]."
            ),
            code_snippet=(
                "temps = [73, 74, 75, 71, 69, 72, 76, 73]\n"
                "ans = [0] * len(temps)\n"
                "st = []\n"
                "for i, t in enumerate(temps):\n"
                "    while st and temps[st[-1]] < t:\n"
                "        j = st.pop()\n"
                "        ans[j] = i - j\n"
                "    st.append(i)\n"
                "print(ans)"
            ),
            language="python",
            negative_marks=neg,
            tags=base_tags + ["monotonic-stack", "python"],
        ),
        _q(
            question_text=(
                "What is the area of the largest rectangle that can be formed within the "
                "histogram with bar heights [2, 1, 5, 6, 2, 3] and unit bar width 1? "
                "(Enter a single integer.)"
            ),
            question_type="short_answer",
            category="Data Structures and Algorithms",
            subtopic="Heaps & Monotonic Stacks",
            difficulty="Advanced",
            options=[],
            correct_answers=["10"],
            explanation=(
                "Step 1: Single bars give at most 6. Two adjacent bars of heights 5 and 6 at "
                "indices 2 and 3 span width 2 with limiting height min(5, 6) = 5 -> area 10. "
                "Step 2: Wider spans drop height to 2 (width 4 -> area 8) or 1 (width 6 -> 6). "
                "Maximum rectangle area = 10."
            ),
            negative_marks=neg,
            tags=base_tags + ["monotonic-stack", "histogram"],
        ),
    ]


def _google_round_4_questions() -> list[dict]:
    """Google Round 4: CS Fundamentals — Complexity, Concurrency & Databases (20 Qs: 8 SC, 4 MS, 5 CO, 3 SA)."""
    neg = 0.25
    base_tags = ["google", "google-test-suit", "round-4"]
    return [
        # --- Subtopic A: Asymptotic Complexity & Amortized Analysis (6 Qs: 3 SC, 1 MS, 2 SA) ---
        _q(
            question_text=(
                "Using the extended Master Theorem, what is the tight asymptotic bound for "
                "the recurrence T(n) = 2 * T(n / 2) + n * log(n)?"
            ),
            question_type="single_choice",
            category="Computer Science Fundamentals",
            subtopic="Asymptotic Complexity & Amortized Analysis",
            difficulty="Intermediate",
            options=_opts(
                "Theta(n * log(n))",
                "Theta(n * (log(n))^2)",
                "Theta(n^2)",
                "Theta(n * sqrt(log(n)))",
            ),
            correct_answers=["b"],
            explanation=(
                "Step 1: Here a = 2, b = 2, so n^(log_b a) = n^1 = n. Step 2: Work per level "
                "is f(n) = n * (log n)^k with k = 1, matching Master Theorem Case 2 extended: "
                "Theta(n^(log_b a) * (log n)^(k + 1)). Step 3: Substituting k = 1 gives "
                "Theta(n * (log n)^2)."
            ),
            negative_marks=neg,
            tags=base_tags + ["master-theorem", "complexity"],
        ),
        _q(
            question_text=(
                "What is the time complexity of marking all composite numbers up to N using "
                "the classic Sieve of Eratosthenes (iterating only over prime p <= sqrt(N))?"
            ),
            question_type="single_choice",
            category="Computer Science Fundamentals",
            subtopic="Asymptotic Complexity & Amortized Analysis",
            difficulty="Intermediate",
            options=_opts(
                "O(N * sqrt(N))",
                "O(N * log(log(N)))",
                "O(N * (log(N))^2)",
                "O(N) strictly without any prime sum factor",
            ),
            correct_answers=["b"],
            explanation=(
                "Step 1: Each prime p <= sqrt(N) performs N / p inner markings. "
                "Step 2: Total work is N * sum(1 / p for prime p <= sqrt(N)). "
                "Step 3: By Mertens' second theorem, the sum of reciprocals of primes up to N "
                "grows as ln(ln(N)), giving O(N * log(log(N))) total time."
            ),
            negative_marks=neg,
            tags=base_tags + ["number-theory", "complexity"],
        ),
        _q(
            question_text=(
                "A dynamic array doubles its capacity from C to 2C whenever it becomes full "
                "(n == C). Using the potential function Phi = 2n - C after initialization, "
                "what is the amortized cost of each append operation?"
            ),
            question_type="single_choice",
            category="Computer Science Fundamentals",
            subtopic="Asymptotic Complexity & Amortized Analysis",
            difficulty="Intermediate",
            options=_opts("O(log N)", "O(1)", "O(sqrt(N))", "O(N)"),
            correct_answers=["b"],
            explanation=(
                "Step 1: Without resize, actual cost is 1 and Delta(Phi) = 2(n+1) - C - (2n - C) "
                "= 2 -> amortized cost = 3. Step 2: On resize when n == C, capacity doubles to "
                "2C, actual cost is C + 1, and Delta(Phi) = (2(C+1) - 2C) - (2C - C) = 2 - C. "
                "Step 3: Amortized cost = (C + 1) + (2 - C) = 3 = O(1)."
            ),
            negative_marks=neg,
            tags=base_tags + ["amortized", "complexity"],
        ),
        _q(
            question_text=(
                "Which statements about complexity classes P, NP, and NP-complete are "
                "accurate under standard complexity theory? (Select all that apply.)"
            ),
            question_type="multiple_select",
            category="Computer Science Fundamentals",
            subtopic="Asymptotic Complexity & Amortized Analysis",
            difficulty="Intermediate",
            options=_opts(
                "Every problem in P is also in NP because a deterministic polynomial solver doubles as a polynomial verifier",
                "If any single NP-complete problem is solved in deterministic polynomial time, then P = NP",
                "Showing problem X is NP-hard requires reducing a known NP-hard problem Y to X in polynomial time (Y <=_p X)",
                "To prove problem X is NP-complete, you reduce X to 3-SAT rather than reducing 3-SAT to X",
            ),
            correct_answers=["a", "b", "c"],
            explanation=(
                "Step 1: P is a subset of NP (a). Step 2: Because every NP problem reduces "
                "to any NP-complete problem in polynomial time, solving one in P solves all "
                "of NP in P (b). Step 3: Proving hardness reduces a known hard problem Y to X "
                "(c); reducing X to 3-SAT only shows X is in NP, not NP-hard (d)."
            ),
            negative_marks=neg,
            tags=base_tags + ["complexity-theory", "np-complete"],
        ),
        _q(
            question_text=(
                "Using the Master Theorem, express the tight asymptotic time complexity "
                "Theta(...) of T(n) = 4 * T(n / 2) + n in Big-O notation (e.g., O(n))."
            ),
            question_type="short_answer",
            category="Computer Science Fundamentals",
            subtopic="Asymptotic Complexity & Amortized Analysis",
            difficulty="Intermediate",
            options=[],
            correct_answers=["O(n^2)", "Theta(n^2)", "n^2", "O(N^2)", "Theta(N^2)", "N^2"],
            explanation=(
                "Step 1: Here a = 4, b = 2, giving critical exponent c_crit = log2(4) = 2 "
                "and watershed function n^2. Step 2: Driving cost f(n) = n is polynomially "
                "smaller than n^2 (n = O(n^(2 - 1))). Step 3: By Master Theorem Case 1, T(n) "
                "= Theta(n^2) = O(n^2)."
            ),
            negative_marks=neg,
            tags=base_tags + ["master-theorem", "complexity"],
        ),
        _q(
            question_text=(
                "If integers 1, 2, 3, ..., 15 are inserted sequentially into an unbalanced "
                "Binary Search Tree, what is the number of edges on the longest path from "
                "the root to the deepest leaf? (Enter a single integer.)"
            ),
            question_type="short_answer",
            category="Computer Science Fundamentals",
            subtopic="Asymptotic Complexity & Amortized Analysis",
            difficulty="Intermediate",
            options=[],
            correct_answers=["14"],
            explanation=(
                "Step 1: Inserting keys in strictly ascending order appends every new key as "
                "the right child of the previous node, forming a degenerate right-skewed chain "
                "of 15 nodes. Step 2: A chain of 15 nodes contains 15 - 1 = 14 edges."
            ),
            negative_marks=neg,
            tags=base_tags + ["bst", "trees"],
        ),
        # --- Subtopic B: OS Concurrency, Threads & Memory (5 Qs: 2 SC, 2 MS, 1 CO) ---
        _q(
            question_text=(
                "When waiting on a POSIX/Java/Python condition variable, why must threads "
                "always wrap wait() inside a while (!condition) loop rather than an if "
                "(!condition) check?"
            ),
            question_type="single_choice",
            category="Computer Science Fundamentals",
            subtopic="OS Concurrency, Threads & Memory",
            difficulty="Intermediate",
            options=_opts(
                "Because an if statement cannot hold a mutex lock",
                "Because OS schedulers permit spurious wakeups and under Mesa semantics another thread may consume the condition before the woken thread re-acquires the mutex",
                "Because condition variables automatically invert boolean predicates after notify()",
                "Because while loops execute faster in CPU branch predictors than if statements",
            ),
            correct_answers=["b"],
            explanation=(
                "Step 1: POSIX and JVM condition variables allow spurious wakeups without a "
                "matching signal. Step 2: Under Mesa semantics, signaling wakes a waiter into "
                "the ready queue rather than transferring the lock immediately, so another "
                "thread can steal the resource first. Step 3: Re-checking in a while loop "
                "guarantees the predicate holds before proceeding."
            ),
            negative_marks=neg,
            tags=base_tags + ["concurrency", "os"],
        ),
        _q(
            question_text=(
                "How does a modern Linux/Unix kernel execute fork() efficiently for a "
                "process holding 4 GB of heap memory without immediately copying 4 GB?"
            ),
            question_type="single_choice",
            category="Computer Science Fundamentals",
            subtopic="OS Concurrency, Threads & Memory",
            difficulty="Intermediate",
            options=_opts(
                "By pausing the parent process until the child exits",
                "By using Copy-on-Write (CoW): sharing read-only page-table mappings initially and duplicating a physical page only when either process writes to it",
                "By compressing all 4 GB into swap space before cloning",
                "By sharing a single mutable stack between parent and child",
            ),
            correct_answers=["b"],
            explanation=(
                "Step 1: fork() copies page-table metadata and marks writable pages read-only "
                "in both parent and child. Step 2: Reads proceed without allocation. "
                "Step 3: Any write raises a page fault caught by the kernel, which lazily "
                "duplicates just that 4 KB physical page and restores write permission."
            ),
            negative_marks=neg,
            tags=base_tags + ["virtual-memory", "os"],
        ),
        _q(
            question_text=(
                "Which statements accurately describe Deadlock Prevention using the four "
                "Coffman conditions? (Select all that apply.)"
            ),
            question_type="multiple_select",
            category="Computer Science Fundamentals",
            subtopic="OS Concurrency, Threads & Memory",
            difficulty="Intermediate",
            options=_opts(
                "Deadlock requires Mutual Exclusion, Hold-and-Wait, No Preemption, and Circular Wait simultaneously",
                "Enforcing a strict global lock acquisition ordering breaks the Circular Wait condition",
                "Requiring threads to release existing locks before requesting unavailable ones breaks Hold-and-Wait",
                "Using spinlocks instead of mutexes automatically prevents all four Coffman conditions",
            ),
            correct_answers=["a", "b", "c"],
            explanation=(
                "Step 1: All four Coffman conditions are necessary for deadlock (a). "
                "Step 2: Global lock ordering prevents cycles in the resource-wait graph (b), "
                "and releasing held locks on failed try_lock breaks Hold-and-Wait (c). "
                "Step 3: Spinlocks still hold mutual exclusion and can deadlock in cycles (d)."
            ),
            negative_marks=neg,
            tags=base_tags + ["deadlock", "os"],
        ),
        _q(
            question_text=(
                "Which statements correctly explain CPU Cache False Sharing and CPython's "
                "Global Interpreter Lock (GIL)? (Select all that apply.)"
            ),
            question_type="multiple_select",
            category="Computer Science Fundamentals",
            subtopic="OS Concurrency, Threads & Memory",
            difficulty="Intermediate",
            options=_opts(
                "False sharing occurs when different CPU cores modify independent variables residing on the same 64-byte cache line, causing cache-coherency invalidations",
                "Padding hot per-thread counters to separate cache lines eliminates false sharing",
                "In standard CPython, the GIL prevents multiple Python threads from executing Python bytecode simultaneously across multiple cores for CPU-bound tasks",
                "CPython's GIL also blocks Python threads during blocking socket I/O and disk reads",
            ),
            correct_answers=["a", "b", "c"],
            explanation=(
                "Step 1: Cache coherence operates at cache-line granularity (typically 64 bytes), "
                "so adjacent independent writes ping-pong ownership (a), solved by alignment "
                "padding (b). Step 2: CPython's GIL serializes bytecode execution across cores "
                "(c), but releases the lock around blocking OS I/O syscalls (so d is false)."
            ),
            negative_marks=neg,
            tags=base_tags + ["cache", "gil", "concurrency"],
        ),
        _q(
            question_text=(
                "What space-separated output is printed by this deterministic Java bounded "
                "ArrayBlockingQueue concurrency primitive test?"
            ),
            question_type="code_output",
            category="Coding and Output Prediction",
            subtopic="OS Concurrency, Threads & Memory",
            difficulty="Intermediate",
            options=_opts(
                "true true false 10",
                "true true true 10",
                "true false false 20",
                "true true false 20",
            ),
            correct_answers=["a"],
            explanation=(
                "Step 1: ArrayBlockingQueue with capacity 2 accepts 10 (true) and 20 (true). "
                "Step 2: Because it is full without blocking, offer(30) immediately returns "
                "false instead of throwing or overwriting. Step 3: FIFO poll() removes and "
                "returns the head element 10. Output: true true false 10."
            ),
            code_snippet=(
                "import java.util.concurrent.ArrayBlockingQueue;\n"
                "public class Main {\n"
                "    public static void main(String[] args) {\n"
                "        ArrayBlockingQueue<Integer> q = new ArrayBlockingQueue<>(2);\n"
                "        boolean a = q.offer(10);\n"
                "        boolean b = q.offer(20);\n"
                "        boolean c = q.offer(30);\n"
                "        System.out.print(a + \" \" + b + \" \" + c + \" \" + q.poll());\n"
                "    }\n"
                "}"
            ),
            language="java",
            negative_marks=neg,
            tags=base_tags + ["concurrency", "java"],
        ),
        # --- Subtopic C: Databases, Indexing & SQL (5 Qs: 1 SC, 1 MS, 2 CO, 1 SA) ---
        _q(
            question_text=(
                "Why do write-heavy storage engines like RocksDB and Cassandra use Log-Structured "
                "Merge (LSM) trees rather than traditional in-place B+ Trees?"
            ),
            question_type="single_choice",
            category="Database and SQL",
            subtopic="Databases, Indexing & SQL",
            difficulty="Intermediate",
            options=_opts(
                "Because LSM trees never require background compaction or Bloom filters",
                "Because LSM trees buffer writes in memory (MemTable) and flush sequentially as immutable SSTables, turning random disk writes into fast sequential I/O",
                "Because B+ Trees cannot support range queries or secondary indexes",
                "Because LSM trees guarantee zero read amplification across all SSTables",
            ),
            correct_answers=["b"],
            explanation=(
                "Step 1: In-place B+ Tree updates trigger random 4 KB/16 KB page writes and "
                "page splits on disk. Step 2: LSM trees append to a WAL + in-memory MemTable "
                "and flush sorted SSTables sequentially, maximizing write throughput. "
                "Step 3: The trade-off is higher read/space amplification managed via Bloom "
                "filters and compaction."
            ),
            negative_marks=neg,
            tags=base_tags + ["storage-engines", "lsm"],
        ),
        _q(
            question_text=(
                "A relational table events has a composite B+ Tree index on (user_id, event_date, "
                "event_type). Which SQL predicates can efficiently use this index via the "
                "leftmost-prefix rule? (Select all that apply.)"
            ),
            question_type="multiple_select",
            category="Database and SQL",
            subtopic="Databases, Indexing & SQL",
            difficulty="Intermediate",
            options=_opts(
                "WHERE user_id = 42 AND event_date >= '2026-01-01'",
                "WHERE user_id = 42 AND event_date = '2026-01-01' AND event_type = 'click'",
                "WHERE user_id = 42",
                "WHERE event_date = '2026-01-01' AND event_type = 'click'",
            ),
            correct_answers=["a", "b", "c"],
            explanation=(
                "Step 1: Entries in a composite index (user_id, event_date, event_type) are "
                "sorted primarily by user_id, then event_date, then event_type. Step 2: Queries "
                "(a), (b), and (c) constrain a contiguous prefix starting at user_id, enabling "
                "an index range/point seek. Step 3: Omitting user_id (d) breaks the leftmost "
                "prefix, preventing a direct B+ Tree seek."
            ),
            negative_marks=neg,
            tags=base_tags + ["indexing", "sql"],
        ),
        _q(
            question_text=(
                "What single scalar integer is returned by this SQLite query placing the "
                "status filter inside the LEFT JOIN ON clause?"
            ),
            question_type="code_output",
            category="Database and SQL",
            subtopic="Databases, Indexing & SQL",
            difficulty="Intermediate",
            options=_opts("1", "2", "3", "0"),
            correct_answers=["c"],
            explanation=(
                "Step 1: Filtering o.status = 'PAID' inside the ON clause restricts which "
                "orders rows match, NOT which users rows are retained. Step 2: User 1 matches "
                "order 10; users 2 and 3 still appear once each with NULL order columns. "
                "Step 3: COUNT(*) counts all 3 rows, returning 3 (whereas moving that filter "
                "to WHERE would discard users 2 and 3 and return 1)."
            ),
            code_snippet=(
                "CREATE TABLE users (id INT, name TEXT);\n"
                "CREATE TABLE orders (id INT, user_id INT, status TEXT);\n"
                "INSERT INTO users VALUES (1, 'A'), (2, 'B'), (3, 'C');\n"
                "INSERT INTO orders VALUES (10, 1, 'PAID'), (11, 2, 'CANCELLED');\n"
                "SELECT COUNT(*) FROM users u LEFT JOIN orders o\n"
                "ON u.id = o.user_id AND o.status = 'PAID';"
            ),
            language="sql",
            negative_marks=neg,
            tags=base_tags + ["sql", "joins"],
        ),
        _q(
            question_text=(
                "What comma-separated sequence of DENSE_RANK values is returned by this "
                "SQLite window query over tied engineering scores?"
            ),
            question_type="code_output",
            category="Database and SQL",
            subtopic="Databases, Indexing & SQL",
            difficulty="Intermediate",
            options=_opts("1, 1, 2", "1, 1, 3", "1, 2, 3", "1, 2, 2"),
            correct_answers=["a"],
            explanation=(
                "Step 1: Scores ordered descending are 95 (Amy), 95 (Ben), 80 (Cal). "
                "Step 2: Both 95s tie at rank 1. Step 3: Unlike RANK() which would skip rank 2 "
                "to produce 3, DENSE_RANK() assigns consecutive integers with no gaps, giving "
                "80 rank 2 -> 1, 1, 2."
            ),
            code_snippet=(
                "CREATE TABLE emp (name TEXT, dept TEXT, score INT);\n"
                "INSERT INTO emp VALUES ('Amy','Eng',95),('Ben','Eng',95),('Cal','Eng',80);\n"
                "SELECT DENSE_RANK() OVER (PARTITION BY dept ORDER BY score DESC)\n"
                "FROM emp ORDER BY score DESC, name ASC;"
            ),
            language="sql",
            negative_marks=neg,
            tags=base_tags + ["sql", "window-functions"],
        ),
        _q(
            question_text=(
                "A SQL table payouts has 5 rows whose bonus column values are (100, NULL, "
                "250, NULL, 50). What single integer does SELECT COUNT(bonus) FROM payouts; "
                "return? (Enter a single integer.)"
            ),
            question_type="short_answer",
            category="Database and SQL",
            subtopic="Databases, Indexing & SQL",
            difficulty="Intermediate",
            options=[],
            correct_answers=["3"],
            explanation=(
                "Step 1: In SQL, COUNT(*) counts all rows including NULLs (which would be 5). "
                "Step 2: COUNT(column_name) counts only non-NULL values in that column. "
                "Step 3: Out of (100, NULL, 250, NULL, 50), three values are non-NULL, so "
                "COUNT(bonus) returns 3."
            ),
            negative_marks=neg,
            tags=base_tags + ["sql", "aggregates"],
        ),
        # --- Subtopic D: Language Internals (Python / C++ / Java) (4 Qs: 2 SC, 0 MS, 2 CO) ---
        _q(
            question_text=(
                "In C++, what happens if a polymorphic base class has a non-virtual "
                "destructor and a caller executes delete ptr; where ptr is a Base* pointing "
                "to a heap-allocated Derived object?"
            ),
            question_type="single_choice",
            category="Programming Fundamentals",
            subtopic="Language Internals (Python / C++ / Java)",
            difficulty="Intermediate",
            options=_opts(
                "The Derived destructor runs first automatically via RTTI",
                "It triggers undefined behavior (commonly invoking only ~Base() and leaking Derived resources)",
                "The C++ compiler automatically promotes ~Base() to virtual at link time",
                "Both destructors run twice in reverse order",
            ),
            correct_answers=["b"],
            explanation=(
                "Step 1: Deleting a derived object through a pointer to a base class without a "
                "virtual destructor is explicitly undefined behavior in the C++ standard. "
                "Step 2: In practice, static dispatch calls only ~Base(), skipping ~Derived() "
                "and leaking derived members/handles. Step 3: Declaring virtual ~Base() ensures "
                "dynamic dispatch runs ~Derived() then ~Base()."
            ),
            negative_marks=neg,
            tags=base_tags + ["cpp", "oop"],
        ),
        _q(
            question_text=(
                "In Java's HashMap, which contract between equals() and hashCode() MUST hold "
                "for custom key classes to retrieve stored entries reliably?"
            ),
            question_type="single_choice",
            category="Programming Fundamentals",
            subtopic="Language Internals (Python / C++ / Java)",
            difficulty="Intermediate",
            options=_opts(
                "Two unequal objects must always have different hashCode() values",
                "If a.equals(b) is true, then a.hashCode() == b.hashCode() must also be true",
                "hashCode() must return the object's mutable memory address",
                "equals() is only called when hashCode() returns zero",
            ),
            correct_answers=["b"],
            explanation=(
                "Step 1: HashMap locates the bucket solely using hashCode() before checking "
                "equals() within that bucket. Step 2: If two equal keys returned different "
                "hash codes, get(b) would search the wrong bucket and miss a's entry. "
                "Step 3: Unequal objects are allowed to collide (though fewer collisions keep "
                "lookup O(1))."
            ),
            negative_marks=neg,
            tags=base_tags + ["java", "hashing"],
        ),
        _q(
            question_text=(
                "What list is printed by this Python closure example demonstrating late "
                "binding of loop variable i inside a list comprehension?"
            ),
            question_type="code_output",
            category="Coding and Output Prediction",
            subtopic="Language Internals (Python / C++ / Java)",
            difficulty="Intermediate",
            options=_opts("[10, 11, 12]", "[12, 12, 12]", "[10, 10, 10]", "[0, 1, 2]"),
            correct_answers=["b"],
            explanation=(
                "Step 1: Python closures capture variables by lexical cell reference, not by "
                "value at definition time. Step 2: After the comprehension finishes, i holds "
                "its final value 2. Step 3: When each lambda f(10) executes, it reads i == 2, "
                "returning 10 + 2 = 12 for all three functions -> [12, 12, 12]."
            ),
            code_snippet=(
                "funcs = [lambda x: x + i for i in range(3)]\n"
                "print([f(10) for f in funcs])"
            ),
            language="python",
            negative_marks=neg,
            tags=base_tags + ["python", "closures"],
        ),
        _q(
            question_text=(
                "What two space-separated integers are printed by this C++ program comparing "
                "virtual dispatch on f() against non-virtual static dispatch on g()?"
            ),
            question_type="code_output",
            category="Coding and Output Prediction",
            subtopic="Language Internals (Python / C++ / Java)",
            difficulty="Intermediate",
            options=_opts("1 10", "2 10", "2 20", "1 20"),
            correct_answers=["b"],
            explanation=(
                "Step 1: f() is declared virtual in Base, so b->f() resolves dynamically via "
                "Derived's vtable to Derived::f() returning 2. Step 2: g() is NOT virtual, so "
                "b->g() binds statically to pointer type Base*, invoking Base::g() returning 10. "
                "Step 3: Output is 2 10."
            ),
            code_snippet=(
                "#include <iostream>\n"
                "using namespace std;\n"
                "struct Base {\n"
                "    virtual int f() const { return 1; }\n"
                "    int g() const { return 10; }\n"
                "    virtual ~Base() = default;\n"
                "};\n"
                "struct Derived : Base {\n"
                "    int f() const override { return 2; }\n"
                "    int g() const { return 20; }\n"
                "};\n"
                "int main() {\n"
                "    Base* b = new Derived();\n"
                "    cout << b->f() << ' ' << b->g();\n"
                "    delete b;\n"
                "    return 0;\n"
                "}"
            ),
            language="cpp",
            negative_marks=neg,
            tags=base_tags + ["cpp", "virtual-dispatch"],
        ),
    ]


def _google_round_5_questions() -> list[dict]:
    """Google Round 5: Engineering Problem Solving, LLD & Googliness (20 Qs: 10 SC, 6 MS, 2 CO, 2 SA)."""
    neg = 0.0
    base_tags = ["google", "google-test-suit", "round-5"]
    return [
        # --- Subtopic A: Low-Level Design & API Trade-offs (7 Qs: 3 SC, 2 MS, 2 CO) ---
        _q(
            question_text=(
                "Why can a Fixed Window Counter rate limiter (say 100 requests per minute) "
                "allow double the intended burst traffic across a minute boundary?"
            ),
            question_type="single_choice",
            category="Technical Interviews",
            subtopic="Low-Level Design & API Trade-offs",
            difficulty="Advanced",
            options=_opts(
                "Because Redis INCR commands are non-atomic",
                "Because 100 requests at 00:59 and 100 requests at 01:00 each fall into separate buckets, totaling 200 requests inside a 2-second span",
                "Because fixed windows drop valid requests during clock drift",
                "Because Token Bucket algorithms require O(N) memory per request",
            ),
            correct_answers=["b"],
            explanation=(
                "Step 1: Fixed Window Counter resets its counter strictly at minute boundaries. "
                "Step 2: A client sending 100 requests at 00:59 and 100 at 01:01 passes both "
                "windows yet sends 200 requests within 2 seconds. Step 3: Sliding Window Log / "
                "Sliding Window Counter or Token Bucket mitigates boundary bursts."
            ),
            negative_marks=neg,
            tags=base_tags + ["rate-limiter", "lld"],
        ),
        _q(
            question_text=(
                "A mobile client times out after submitting a payment POST request and "
                "automatically retries. How should your backend API guarantee the customer "
                "is charged at most once?"
            ),
            question_type="single_choice",
            category="Technical Interviews",
            subtopic="Low-Level Design & API Trade-offs",
            difficulty="Advanced",
            options=_opts(
                "Return HTTP 202 and disable client retries altogether",
                "Require a client-generated Idempotency-Key stored with a unique constraint in the same transaction so retries return the stored result",
                "Rate-limit the user to one request per hour",
                "Deduplicate solely by checking whether the request timestamp matches within 1 second",
            ),
            correct_answers=["b"],
            explanation=(
                "Step 1: Network timeouts leave the client unsure whether the server committed "
                "the charge. Step 2: Persisting the client's Idempotency-Key atomically with "
                "the payment record ensures only the first execution mutates balance, while "
                "subsequent retries replay the exact original response."
            ),
            negative_marks=neg,
            tags=base_tags + ["idempotency", "api-design"],
        ),
        _q(
            question_text=(
                "For paginating a chronological feed table with 50 million rows, why is "
                "cursor (keyset) pagination preferred over SQL OFFSET/LIMIT?"
            ),
            question_type="single_choice",
            category="Technical Interviews",
            subtopic="Low-Level Design & API Trade-offs",
            difficulty="Advanced",
            options=_opts(
                "Because SQL OFFSET requires scanning and discarding all preceding offset rows (O(offset) work) and drifts when new items are inserted",
                "Because cursor pagination eliminates the need for indexes",
                "Because SQL LIMIT cannot return more than 10 rows",
                "Because OFFSET locks the entire table in read-committed mode",
            ),
            correct_answers=["a"],
            explanation=(
                "Step 1: OFFSET 1000000 forces the database to count and discard 1 million "
                "index entries on every page request, degrading latency linearly. Step 2: Also, "
                "new inserts shift page offsets causing duplicate/skipped rows. Step 3: Keyset "
                "pagination (WHERE (created_at, id) < (:ts, :id) LIMIT 20) seeks in O(log N)."
            ),
            negative_marks=neg,
            tags=base_tags + ["pagination", "databases"],
        ),
        _q(
            question_text=(
                "When designing an extensible notification dispatcher supporting Email, SMS, "
                "and Push channels, which applications follow SOLID principles cleanly? "
                "(Select all that apply.)"
            ),
            question_type="multiple_select",
            category="Technical Interviews",
            subtopic="Low-Level Design & API Trade-offs",
            difficulty="Advanced",
            options=_opts(
                "Depend on a small NotificationChannel abstraction rather than concrete SMTP or Twilio SDK classes (Dependency Inversion)",
                "Keep channel-specific configuration interfaces separate so SMS providers do not implement email attachment methods (Interface Segregation)",
                "Allow any NotificationChannel implementation to be swapped into the dispatcher without altering caller invariants (Liskov Substitution)",
                "Use a single 900-line if/elif chain inside OrderService so all channel payloads live in one function",
            ),
            correct_answers=["a", "b", "c"],
            explanation=(
                "Step 1: Depending on abstractions (a), splitting lean interfaces (b), and "
                "honoring behavioral substitutability (c) adhere to DIP, ISP, and LSP while "
                "enabling Open/Closed extension. Step 2: Centralizing all providers inside a "
                "monolithic conditional (d) violates SRP and OCP."
            ),
            negative_marks=neg,
            tags=base_tags + ["solid", "lld"],
        ),
        _q(
            question_text=(
                "Which design decisions are essential to implement an O(1)-per-operation "
                "thread-safe LRU Cache? (Select all that apply.)"
            ),
            question_type="multiple_select",
            category="Technical Interviews",
            subtopic="Low-Level Design & API Trade-offs",
            difficulty="Advanced",
            options=_opts(
                "Combine a hash map (key -> node reference) with a doubly linked list ordering recency",
                "Use sentinel dummy head and tail nodes to eliminate null-pointer edge cases on insert/unlink",
                "Protect both map and list mutations under synchronization (such as a mutex) because even get() mutates recency order",
                "Use a singly linked list so unlinking the least recently used node runs in O(1) without a previous pointer",
            ),
            correct_answers=["a", "b", "c"],
            explanation=(
                "Step 1: Hash map gives O(1) lookup while a doubly linked list gives O(1) node "
                "removal and promotion (a). Step 2: Sentinels simplify boundary checks (b). "
                "Step 3: Because get() moves the accessed node to the MRU end, reads mutate "
                "pointers and require mutual exclusion (c). Singly linked removal is O(N) (d)."
            ),
            negative_marks=neg,
            tags=base_tags + ["lru-cache", "lld"],
        ),
        _q(
            question_text=(
                "What single-line result list and remaining token count are printed by this "
                "Python Token Bucket rate limiter simulation?"
            ),
            question_type="code_output",
            category="Coding and Output Prediction",
            subtopic="Low-Level Design & API Trade-offs",
            difficulty="Advanced",
            options=_opts(
                "[True, False, True] 2",
                "[True, True, False] 0",
                "[True, False, False] 3",
                "[True, False, True] 3",
            ),
            correct_answers=["a"],
            explanation=(
                "Step 1: Start with tokens=5, cap=5, rate=2/s, last=0. At (t=0, cost=4): "
                "refill 0, tokens=5 >= 4 -> allowed (True), tokens becomes 1. "
                "Step 2: At (t=1, cost=4): refill 2 -> tokens=3 < 4 -> denied (False), tokens "
                "stays 3. Step 3: At (t=2, cost=3): refill 2 -> tokens=min(5, 5)=5 >= 3 -> "
                "allowed (True), tokens becomes 2. Prints [True, False, True] 2."
            ),
            code_snippet=(
                "cap, rate, tokens, last = 5, 2, 5, 0\n"
                "res = []\n"
                "for t, cost in [(0, 4), (1, 4), (2, 3)]:\n"
                "    tokens = min(cap, tokens + (t - last) * rate)\n"
                "    last = t\n"
                "    if tokens >= cost:\n"
                "        tokens -= cost\n"
                "        res.append(True)\n"
                "    else:\n"
                "        res.append(False)\n"
                "print(f'{res} {tokens}')"
            ),
            language="python",
            negative_marks=neg,
            tags=base_tags + ["rate-limiter", "python"],
        ),
        _q(
            question_text=(
                "What output is printed by this Python OrderedDict LRU Cache trace with "
                "capacity = 2?"
            ),
            question_type="code_output",
            category="Coding and Output Prediction",
            subtopic="Low-Level Design & API Trade-offs",
            difficulty="Advanced",
            options=_opts(
                "-1 [3, 4]",
                "20 [1, 4]",
                "-1 [1, 4]",
                "-1 [4, 3]",
            ),
            correct_answers=["a"],
            explanation=(
                "Step 1: put(1,10), put(2,20) -> order [1, 2]. Step 2: get(1) promotes 1 -> "
                "order [2, 1]. Step 3: put(3,30) evicts LRU key 2 -> order [1, 3]. "
                "Step 4: get(2) returns -1. Step 5: put(4,40) evicts LRU key 1 -> order [3, 4]. "
                "Prints -1 [3, 4]."
            ),
            code_snippet=(
                "from collections import OrderedDict\n"
                "c = OrderedDict()\n"
                "def put(k, v):\n"
                "    if k in c: c.move_to_end(k)\n"
                "    c[k] = v\n"
                "    if len(c) > 2: c.popitem(last=False)\n"
                "def get(k):\n"
                "    if k not in c: return -1\n"
                "    c.move_to_end(k)\n"
                "    return c[k]\n"
                "put(1, 10); put(2, 20); get(1); put(3, 30)\n"
                "x = get(2); put(4, 40)\n"
                "print(f'{x} {list(c.keys())}')"
            ),
            language="python",
            negative_marks=neg,
            tags=base_tags + ["lru-cache", "python"],
        ),
        # --- Subtopic B: Distributed & System Scalability (7 Qs: 3 SC, 3 MS, 1 SA) ---
        _q(
            question_text=(
                "In a distributed cache cluster using Consistent Hashing, why are virtual "
                "nodes (vnodes) assigned per physical server on the hash ring?"
            ),
            question_type="single_choice",
            category="Technical Interviews",
            subtopic="Distributed & System Scalability",
            difficulty="Advanced",
            options=_opts(
                "To encrypt keys before writing to memory",
                "To smooth key-range variance across servers and spread a failed node's load evenly across many surviving servers",
                "To force every request to broadcast to all nodes",
                "To replace TCP load balancers at the DNS layer",
            ),
            correct_answers=["b"],
            explanation=(
                "Step 1: With only 1 point per server on the ring, random hashing can produce "
                "skewed arc lengths, overloading one node, and a failure dumps 100% of that "
                "node's keys onto its single clockwise neighbor. Step 2: Placing K virtual "
                "nodes per server achieves uniform balance and distributes recovery evenly."
            ),
            negative_marks=neg,
            tags=base_tags + ["consistent-hashing", "distributed-systems"],
        ),
        _q(
            question_text=(
                "When a heavily requested Redis key expires and 20,000 concurrent requests "
                "miss cache simultaneously and stampede the backing SQL database, which "
                "pattern prevents the database collapse most directly?"
            ),
            question_type="single_choice",
            category="Technical Interviews",
            subtopic="Distributed & System Scalability",
            difficulty="Advanced",
            options=_opts(
                "Increasing the SQL connection pool to 20,000 connections",
                "Request coalescing (singleflight) so only one worker recomputes the value per key while concurrent callers await that result, paired with jittered TTL",
                "Setting TTL to zero so nothing is ever cached",
                "Retrying failed database queries immediately in a tight loop",
            ),
            correct_answers=["b"],
            explanation=(
                "Step 1: Raising DB pools or retrying amplifies load and worsens contention. "
                "Step 2: Singleflight coalescing deduplicates concurrent misses on the same "
                "key into 1 backend query and fans the result back to waiting callers, while "
                "TTL jitter prevents synchronized mass expiration."
            ),
            negative_marks=neg,
            tags=base_tags + ["caching", "scalability"],
        ),
        _q(
            question_text=(
                "A viral creator's user_id receives 500x more writes/reads than any other key, "
                "saturating a single database shard even though overall cluster CPU is 15%. "
                "What technique directly relieves this hot-key bottleneck?"
            ),
            question_type="single_choice",
            category="Technical Interviews",
            subtopic="Distributed & System Scalability",
            difficulty="Advanced",
            options=_opts(
                "Write-sharding / key salting (appending a random suffix 0..S-1 to spread the hot key across S shards, aggregating on read)",
                "Switching from consistent hashing to modulo N hashing",
                "Adding a composite index on the non-key timestamp column",
                "Disabling replication on that shard",
            ),
            correct_answers=["a"],
            explanation=(
                "Step 1: Any deterministic hash of an unsalted hot key always lands on one "
                "partition. Step 2: Salting the hot key into key#0 .. key#(S-1) distributes "
                "traffic across S shards at the modest cost of fan-out aggregation across S "
                "sub-keys on reads (or local in-memory caching for hot reads)."
            ),
            negative_marks=neg,
            tags=base_tags + ["sharding", "hot-key"],
        ),
        _q(
            question_text=(
                "According to the CAP and PACELC theorems for distributed data stores, which "
                "statements are true? (Select all that apply.)"
            ),
            question_type="multiple_select",
            category="Technical Interviews",
            subtopic="Distributed & System Scalability",
            difficulty="Advanced",
            options=_opts(
                "During a network partition (P), a distributed store must trade off between linearizable Consistency (C) and Availability (A)",
                "PACELC notes that even when Else (E) there is no partition, systems still trade off Latency (L) versus Consistency (C)",
                "Choosing synchronous cross-region quorum replication favors consistency at the cost of higher write latency",
                "CAP proves that during a network partition a system can simultaneously guarantee 100% availability and linearizable consistency",
            ),
            correct_answers=["a", "b", "c"],
            explanation=(
                "Step 1: CAP states that under a partition, nodes cannot both serve every "
                "request and stay linearizable (a), making (d) impossible. Step 2: PACELC "
                "extends CAP to normal operation: synchronous replication enforces consistency "
                "while adding network RTT latency (b, c)."
            ),
            negative_marks=neg,
            tags=base_tags + ["cap-theorem", "distributed-systems"],
        ),
        _q(
            question_text=(
                "Which properties accurately characterize a standard Bloom Filter? "
                "(Select all that apply.)"
            ),
            question_type="multiple_select",
            category="Technical Interviews",
            subtopic="Distributed & System Scalability",
            difficulty="Advanced",
            options=_opts(
                "Zero false negatives: if the filter reports an element is absent, it is guaranteed never to have been inserted",
                "Tunable false positives: an absent element may test positive if all k hashed bit positions were set by other keys",
                "Space efficiency: membership tests require only bits per item rather than storing full keys",
                "Exact element deletion is safely supported by clearing the k bit positions to 0",
            ),
            correct_answers=["a", "b", "c"],
            explanation=(
                "Step 1: Inserting sets k bits to 1, so any inserted key always finds all k "
                "bits set—zero false negatives (a)—while bit collisions cause false positives "
                "(b) using minimal memory (c). Step 2: Clearing bits on delete (d) corrupts "
                "overlapping keys (requiring a Counting Bloom Filter instead)."
            ),
            negative_marks=neg,
            tags=base_tags + ["bloom-filter", "probabilistic"],
        ),
        _q(
            question_text=(
                "Which resilience mechanisms prevent retry storms from cascading across "
                "microservices during a partial outage? (Select all that apply.)"
            ),
            question_type="multiple_select",
            category="Technical Interviews",
            subtopic="Distributed & System Scalability",
            difficulty="Advanced",
            options=_opts(
                "Exponential backoff with full random jitter to desynchronize client retries",
                "Circuit breakers that fail fast when downstream error rates breach a threshold",
                "Per-client retry budgets capping retries to a small fraction (e.g., 10%) of total requests",
                "Allowing every internal microservice hop to perform 5 synchronous retries on every timeout",
            ),
            correct_answers=["a", "b", "c"],
            explanation=(
                "Step 1: Exponential backoff with jitter prevents synchronized retry spikes "
                "(a). Step 2: Circuit breakers shed load so unhealthy services recover (b), "
                "and retry budgets cap amplification (c). Step 3: Cascading multi-hop retries "
                "(d) multiply traffic exponentially (5^k)."
            ),
            negative_marks=neg,
            tags=base_tags + ["resilience", "microservices"],
        ),
        _q(
            question_text=(
                "By Little's Law (L = lambda * W), if a stateless API gateway processes an "
                "average of 10,000 requests per second and each request takes an average of "
                "0.05 seconds (50 ms) end-to-end, what is the average number of concurrent "
                "in-flight requests? (Enter a single integer.)"
            ),
            question_type="short_answer",
            category="Technical Interviews",
            subtopic="Distributed & System Scalability",
            difficulty="Advanced",
            options=[],
            correct_answers=["500", "500 requests"],
            explanation=(
                "Step 1: Little's Law states average concurrency L = arrival_rate (lambda) * "
                "average_latency (W). Step 2: L = 10,000 req/s * 0.05 s = 500 concurrent "
                "in-flight requests."
            ),
            negative_marks=neg,
            tags=base_tags + ["littles-law", "capacity-planning"],
        ),
        # --- Subtopic C: Googliness, Ambiguity & Engineering Ethics (6 Qs: 4 SC, 1 MS, 1 SA) ---
        _q(
            question_text=(
                "You receive a vague feature request: 'Make the search bar smarter for power "
                "users.' There are no acceptance criteria or latency budgets yet. What is your "
                "best first engineering step?"
            ),
            question_type="single_choice",
            category="Company-Style Placement Preparation",
            subtopic="Googliness, Ambiguity & Engineering Ethics",
            difficulty="Advanced",
            options=_opts(
                "Train a large custom neural ranker immediately before talking to stakeholders",
                "Interview stakeholders/users, audit existing search telemetry, and draft 2-3 scoped proposals with clear latency, relevance, and effort trade-offs",
                "Close the issue as won't-fix due to incomplete specification",
                "Ship an experimental regex filter directly to 100% of production traffic",
            ),
            correct_answers=["b"],
            explanation=(
                "Step 1: Navigating ambiguity starts with defining measurable user problems "
                "and constraints. Step 2: Grounding options in telemetry (zero-result queries, "
                "p99 latency) and comparing simple vs advanced scopes lets stakeholders decide "
                "quickly with low wasted engineering effort."
            ),
            negative_marks=neg,
            tags=base_tags + ["googliness", "ambiguity"],
        ),
        _q(
            question_text=(
                "Thirty minutes after your PR is merged, canary telemetry shows p99 latency "
                "doubled on a critical endpoint, though median latency looks normal. What "
                "should you do immediately?"
            ),
            question_type="single_choice",
            category="Company-Style Placement Preparation",
            subtopic="Googliness, Ambiguity & Engineering Ethics",
            difficulty="Advanced",
            options=_opts(
                "Wait until tomorrow because median latency is unaffected",
                "Initiate a rollback or feature-flag disable right away, notify the on-call channel transparently, and then investigate the tail-latency cause",
                "Hide the dashboard panel and push a blind guess fix straight to prod",
                "Blame the canary load generator as noisy without checking logs",
            ),
            correct_answers=["b"],
            explanation=(
                "Step 1: User protection comes first—rolling back or toggling off the flag "
                "restores SLOs immediately instead of gambling with live tail latency. "
                "Step 2: Transparent communication and post-rollback profiling follow."
            ),
            negative_marks=neg,
            tags=base_tags + ["googliness", "ownership"],
        ),
        _q(
            question_text=(
                "Two senior engineers on your project have been deadlocked for a week over "
                "gRPC vs REST for a new internal service, stalling sprint progress. How can "
                "you help resolve the impasse constructively?"
            ),
            question_type="single_choice",
            category="Company-Style Placement Preparation",
            subtopic="Googliness, Ambiguity & Engineering Ethics",
            difficulty="Advanced",
            options=_opts(
                "Pick the technology you personally prefer and start coding secretly",
                "Facilitate a time-boxed decision doc comparing concrete criteria (schema evolution, streaming needs, team tooling, latency) with a clear decision owner and deadline",
                "Escalate both engineers to HR for disagreeing",
                "Implement the service twice using both protocols permanently",
            ),
            correct_answers=["b"],
            explanation=(
                "Step 1: Deadlocks persist when debates stay abstract. Step 2: Framing a "
                "criteria-driven comparison matrix with measurable team needs, a decision "
                "deadline, and explicit ownership moves the team to commitment cleanly."
            ),
            negative_marks=neg,
            tags=base_tags + ["googliness", "collaboration"],
        ),
        _q(
            question_text=(
                "A newly joined teammate submits a 600-line PR with strong intent, but it "
                "mixes architectural responsibilities, misses edge-case tests, and has minor "
                "formatting issues. How should you review it?"
            ),
            question_type="single_choice",
            category="Company-Style Placement Preparation",
            subtopic="Googliness, Ambiguity & Engineering Ethics",
            difficulty="Advanced",
            options=_opts(
                "Leave 45 terse one-word nitpicks and reject without guidance",
                "Focus feedback constructively on the core architectural split and missing edge-case tests, offer to pair or suggest smaller stacked PRs, and let automated formatters handle style",
                "Approve immediately with zero comments to seem welcoming",
                "Rewrite their branch completely and merge it under your own name",
            ),
            correct_answers=["b"],
            explanation=(
                "Step 1: High-signal mentoring prioritizes design clarity and correctness over "
                "formatting nits that linters catch automatically. Step 2: Pairing and "
                "suggesting smaller incremental PRs grows the teammate's confidence and skill."
            ),
            negative_marks=neg,
            tags=base_tags + ["googliness", "mentorship"],
        ),
        _q(
            question_text=(
                "When evaluating an engineering choice under uncertainty, which practices "
                "correctly distinguish reversible from irreversible decisions? "
                "(Select all that apply.)"
            ),
            question_type="multiple_select",
            category="Company-Style Placement Preparation",
            subtopic="Googliness, Ambiguity & Engineering Ethics",
            difficulty="Advanced",
            options=_opts(
                "Move quickly with feature flags and canary rollouts for reversible internal implementation changes",
                "Invest in thorough peer design review and migration planning for irreversible public API or persistent schema contracts",
                "Document assumptions and rollback triggers before launching reversible experiments",
                "Treat every internal refactor with the same multi-month approval process as a public protocol change",
            ),
            correct_answers=["a", "b", "c"],
            explanation=(
                "Step 1: Reversible choices benefit from fast iteration behind feature flags "
                "with clear rollback criteria (a, c). Step 2: Irreversible public contracts "
                "and data schemas justify deeper upfront scrutiny (b). Step 3: Applying heavy "
                "bureaucracy to easily reversible changes (d) kills engineering velocity."
            ),
            negative_marks=neg,
            tags=base_tags + ["googliness", "decision-making"],
        ),
        _q(
            question_text=(
                "A service promises a 99.9% availability SLO over a 10,000-minute "
                "measurement window. What is the exact error budget in minutes of allowed "
                "downtime? (Enter a single integer.)"
            ),
            question_type="short_answer",
            category="Company-Style Placement Preparation",
            subtopic="Googliness, Ambiguity & Engineering Ethics",
            difficulty="Advanced",
            options=[],
            correct_answers=["10", "10 minutes", "10 mins"],
            explanation=(
                "Step 1: Allowed unavailability = 100% - 99.9% = 0.1% = 0.001. "
                "Step 2: Multiply by the window: 10,000 * 0.001 = 10 minutes of error budget."
            ),
            negative_marks=neg,
            tags=base_tags + ["sre", "slo"],
        ),
    ]


def _amazon_round_1_questions() -> list[dict]:
    """Amazon Round 1: OA1 Code Debugging & Output Tracing (20 Qs: 6 SC, 2 MS, 10 CO, 2 SA)."""
    neg = 0.25
    base_tags = ["amazon", "amazon-test-suit", "round-1"]
    return [
        # --- Subtopic A: Off-by-One & Loop Boundary Bugs (7 Qs: 2 SC, 0 MS, 4 CO, 1 SA) ---
        _q(
            question_text=(
                "What integer is printed by this buggy Python binary search when searching "
                "for target = 8 in [2, 4, 6, 8]?"
            ),
            question_type="code_output",
            category="Coding and Output Prediction",
            subtopic="Off-by-One & Loop Boundary Bugs",
            difficulty="Intermediate",
            options=_opts("3", "-1", "2", "0"),
            correct_answers=["b"],
            explanation=(
                "Step 1: Initially lo = 0, hi = 3. Iteration 1: mid = 1, arr[1] = 4 < 8 -> "
                "lo = 2. Iteration 2: mid = 2, arr[2] = 6 < 8 -> lo = 3. "
                "Step 2: Now lo == hi == 3, so while lo < hi terminates without checking "
                "index 3 (arr[3] == 8). Step 3: Function returns -1."
            ),
            code_snippet=(
                "def find_idx(arr, target):\n"
                "    lo, hi = 0, len(arr) - 1\n"
                "    while lo < hi:\n"
                "        mid = (lo + hi) // 2\n"
                "        if arr[mid] == target:\n"
                "            return mid\n"
                "        elif arr[mid] < target:\n"
                "            lo = mid + 1\n"
                "        else:\n"
                "            hi = mid - 1\n"
                "    return -1\n"
                "print(find_idx([2, 4, 6, 8], 8))"
            ),
            language="python",
            negative_marks=neg,
            tags=base_tags + ["debugging", "binary-search", "python"],
        ),
        _q(
            question_text=(
                "A warehouse bin rotator intends to shift elements right by k = 2 positions "
                "using C++, but uses (i + k) % n instead. What space-separated sequence is "
                "printed?"
            ),
            question_type="code_output",
            category="Coding and Output Prediction",
            subtopic="Off-by-One & Loop Boundary Bugs",
            difficulty="Intermediate",
            options=_opts(
                "30 40 50 10 20",
                "40 50 10 20 30",
                "20 30 40 50 10",
                "50 10 20 30 40",
            ),
            correct_answers=["a"],
            explanation=(
                "Step 1: Reading arr[(i + 2) % 5] for i = 0..4 accesses indices 2, 3, 4, 0, 1. "
                "Step 2: Those values are 30, 40, 50, 10, 20 (which is a left rotation by 2, "
                "not a right rotation). Output: 30 40 50 10 20."
            ),
            code_snippet=(
                "#include <iostream>\n"
                "#include <vector>\n"
                "using namespace std;\n"
                "int main() {\n"
                "    vector<int> a = {10, 20, 30, 40, 50};\n"
                "    int n = 5, k = 2;\n"
                "    for (int i = 0; i < n; i++) {\n"
                "        if (i) cout << ' ';\n"
                "        cout << a[(i + k) % n];\n"
                "    }\n"
                "    return 0;\n"
                "}"
            ),
            language="cpp",
            negative_marks=neg,
            tags=base_tags + ["debugging", "arrays", "cpp"],
        ),
        _q(
            question_text=(
                "This Java sliding-window routine has a loop upper-bound off-by-one bug "
                "(i < n - 1). What integer maxSum does it print on {4, 1, 7, 2, 9} with k = 3?"
            ),
            question_type="code_output",
            category="Coding and Output Prediction",
            subtopic="Off-by-One & Loop Boundary Bugs",
            difficulty="Intermediate",
            options=_opts("12", "18", "10", "14"),
            correct_answers=["a"],
            explanation=(
                "Step 1: Initial window sum of first 3 elements is 4 + 1 + 7 = 12. "
                "Step 2: Loop runs only for i = 3 (since n - 1 = 4): sum becomes 12 + 2 - 4 = 10; "
                "best remains 12. Step 3: Index 4 (value 9, which would give 18) is skipped by "
                "i < n - 1. Printed value is 12."
            ),
            code_snippet=(
                "public class Main {\n"
                "    public static void main(String[] args) {\n"
                "        int[] a = {4, 1, 7, 2, 9};\n"
                "        int k = 3, n = a.length, sum = 0;\n"
                "        for (int i = 0; i < k; i++) sum += a[i];\n"
                "        int best = sum;\n"
                "        for (int i = k; i < n - 1; i++) {\n"
                "            sum += a[i] - a[i - k];\n"
                "            if (sum > best) best = sum;\n"
                "        }\n"
                "        System.out.print(best);\n"
                "    }\n"
                "}"
            ),
            language="java",
            negative_marks=neg,
            tags=base_tags + ["debugging", "sliding-window", "java"],
        ),
        _q(
            question_text=(
                "In this C insertion sort function, the inner loop guard j >= 0 was "
                "mistakenly written as j > 0. What space-separated array is printed for "
                "{5, 2, 4, 1}?"
            ),
            question_type="code_output",
            category="Coding and Output Prediction",
            subtopic="Off-by-One & Loop Boundary Bugs",
            difficulty="Intermediate",
            options=_opts(
                "5 1 2 4",
                "1 2 4 5",
                "2 4 1 5",
                "5 2 1 4",
            ),
            correct_answers=["a"],
            explanation=(
                "Step 1: Because j > 0 never compares or shifts index 0, a[0] = 5 stays fixed. "
                "Step 2: The remaining subarray a[1..3] = {2, 4, 1} gets sorted properly to "
                "{1, 2, 4}. Step 3: Final printed array is 5 1 2 4."
            ),
            code_snippet=(
                "#include <stdio.h>\n"
                "int main(void) {\n"
                "    int a[] = {5, 2, 4, 1}, n = 4;\n"
                "    for (int i = 1; i < n; i++) {\n"
                "        int key = a[i], j = i - 1;\n"
                "        while (j > 0 && a[j] > key) {\n"
                "            a[j + 1] = a[j];\n"
                "            j--;\n"
                "        }\n"
                "        a[j + 1] = key;\n"
                "    }\n"
                "    printf(\"%d %d %d %d\", a[0], a[1], a[2], a[3]);\n"
                "    return 0;\n"
                "}"
            ),
            language="c",
            negative_marks=neg,
            tags=base_tags + ["debugging", "sorting", "c"],
        ),
        _q(
            question_text=(
                "The Python function get_page(items, page, size) treats page as 1-indexed "
                "(page = 1 returns the first size items), but currently returns items starting "
                "at page * size. Which single-line replacement fixes the off-by-one bug?"
            ),
            question_type="single_choice",
            category="Coding and Output Prediction",
            subtopic="Off-by-One & Loop Boundary Bugs",
            difficulty="Intermediate",
            options=_opts(
                "start = (page + 1) * size; return items[start : start + size]",
                "start = (page - 1) * size; return items[start : start + size]",
                "start = page * (size - 1); return items[start : start + size]",
                "return items[page : page + size]",
            ),
            correct_answers=["b"],
            explanation=(
                "Step 1: For 1-indexed page = 1 and size = 10, the slice must be items[0:10]. "
                "Step 2: Using start = (page - 1) * size yields 0 for page 1, 10 for page 2, "
                "and slices [start : start + size] cleanly."
            ),
            code_snippet=(
                "def get_page(items, page, size):\n"
                "    # page >= 1 (1-indexed)\n"
                "    start = page * size\n"
                "    return items[start : start + size]"
            ),
            language="python",
            negative_marks=neg,
            tags=base_tags + ["debugging", "pagination", "python"],
        ),
        _q(
            question_text=(
                "This Java merge routine combines two sorted fulfillment manifests a and b. "
                "For which input case does it drop valid elements from the output?"
            ),
            question_type="single_choice",
            category="Coding and Output Prediction",
            subtopic="Off-by-One & Loop Boundary Bugs",
            difficulty="Intermediate",
            options=_opts(
                "Only when both arrays have identical lengths and identical elements",
                "Whenever one array finishes before the other, because the remaining tail elements of the non-empty array are never copied",
                "Only when array a contains negative numbers",
                "Whenever both arrays are empty",
            ),
            correct_answers=["b"],
            explanation=(
                "Step 1: The while (i < a.length && j < b.length) loop terminates as soon as "
                "either i or j reaches the end of its array. Step 2: Without trailing loops "
                "while (i < a.length) and while (j < b.length), any remaining elements in the "
                "longer or larger-valued tail are silently omitted."
            ),
            code_snippet=(
                "int[] merge(int[] a, int[] b) {\n"
                "    int[] out = new int[a.length + b.length];\n"
                "    int i = 0, j = 0, k = 0;\n"
                "    while (i < a.length && j < b.length) {\n"
                "        out[k++] = (a[i] <= b[j]) ? a[i++] : b[j++];\n"
                "    }\n"
                "    return out;\n"
                "}"
            ),
            language="java",
            negative_marks=neg,
            tags=base_tags + ["debugging", "merge", "java"],
        ),
        _q(
            question_text=(
                "What single integer is printed by this buggy Python script that mistakenly "
                "starts its loop at index 1 instead of 0 while summing even shipment weights? "
                "(Enter a single integer.)"
            ),
            question_type="short_answer",
            category="Coding and Output Prediction",
            subtopic="Off-by-One & Loop Boundary Bugs",
            difficulty="Intermediate",
            options=[],
            correct_answers=["50"],
            explanation=(
                "Step 1: range(1, len(weights)) iterates over indices 1, 2, 3, 4 with values "
                "15, 20, 25, 30 (skipping weights[0] = 10). Step 2: Filtering even values selects "
                "20 and 30. Step 3: Total = 20 + 30 = 50."
            ),
            code_snippet=(
                "weights = [10, 15, 20, 25, 30]\n"
                "total = 0\n"
                "for i in range(1, len(weights)):\n"
                "    if weights[i] % 2 == 0:\n"
                "        total += weights[i]\n"
                "print(total)"
            ),
            language="python",
            negative_marks=neg,
            tags=base_tags + ["debugging", "loops", "python"],
        ),
        # --- Subtopic B: State & Edge-Case Handling (6 Qs: 1 SC, 1 MS, 3 CO, 1 SA) ---
        _q(
            question_text=(
                "In this Python cart processor, the applied flag is initialized outside the "
                "order loop instead of inside it. What list of billed totals is printed?"
            ),
            question_type="code_output",
            category="Coding and Output Prediction",
            subtopic="State & Edge-Case Handling",
            difficulty="Intermediate",
            options=_opts(
                "[108, 150, 200]",
                "[108, 135, 180]",
                "[120, 150, 200]",
                "[108, 135, 200]",
            ),
            correct_answers=["a"],
            explanation=(
                "Step 1: For order 120 (> 100) with applied == False, 10% discount applies "
                "(120 - 12 = 108) and applied becomes True. Step 2: Because applied is never "
                "reset per iteration, orders 150 and 200 skip the discount, printing [108, 150, 200]."
            ),
            code_snippet=(
                "orders = [120, 150, 200]\n"
                "applied = False\n"
                "totals = []\n"
                "for amt in orders:\n"
                "    if amt > 100 and not applied:\n"
                "        amt = amt - amt // 10\n"
                "        applied = True\n"
                "    totals.append(amt)\n"
                "print(totals)"
            ),
            language="python",
            negative_marks=neg,
            tags=base_tags + ["debugging", "state", "python"],
        ),
        _q(
            question_text=(
                "What integer SLA uptime percentage is printed by this Java program due to "
                "premature integer division truncation?"
            ),
            question_type="code_output",
            category="Coding and Output Prediction",
            subtopic="State & Edge-Case Handling",
            difficulty="Intermediate",
            options=_opts("99", "0", "100", "98"),
            correct_answers=["b"],
            explanation=(
                "Step 1: Both success (99) and total (100) are Java int variables. "
                "Step 2: Integer division (99 / 100) evaluates to 0 before multiplying by 100. "
                "Step 3: 0 * 100 prints 0 (fixing it requires (success * 100) / total or double)."
            ),
            code_snippet=(
                "public class Main {\n"
                "    public static void main(String[] args) {\n"
                "        int success = 99;\n"
                "        int total = 100;\n"
                "        int pct = (success / total) * 100;\n"
                "        System.out.print(pct);\n"
                "    }\n"
                "}"
            ),
            language="java",
            negative_marks=neg,
            tags=base_tags + ["debugging", "arithmetic", "java"],
        ),
        _q(
            question_text=(
                "In C++, std::map::operator[] inserts a default-initialized entry if the key "
                "does not exist. What two space-separated sizes are printed by this snippet?"
            ),
            question_type="code_output",
            category="Coding and Output Prediction",
            subtopic="State & Edge-Case Handling",
            difficulty="Intermediate",
            options=_opts("1 1", "1 2", "2 2", "0 1"),
            correct_answers=["b"],
            explanation=(
                "Step 1: Initially inv contains 1 key ('skuA' -> 5), so inv.size() prints 1. "
                "Step 2: Checking inv['skuB'] > 0 evaluates operator[] on missing key 'skuB', "
                "side-effecting the map by inserting {'skuB': 0}. Step 3: inv.size() now prints 2."
            ),
            code_snippet=(
                "#include <iostream>\n"
                "#include <map>\n"
                "#include <string>\n"
                "using namespace std;\n"
                "int main() {\n"
                "    map<string, int> inv = {{\"skuA\", 5}};\n"
                "    cout << inv.size() << ' ';\n"
                "    if (inv[\"skuB\"] > 0) inv[\"skuB\"]--;\n"
                "    cout << inv.size();\n"
                "    return 0;\n"
                "}"
            ),
            language="cpp",
            negative_marks=neg,
            tags=base_tags + ["debugging", "stl", "cpp"],
        ),
        _q(
            question_text=(
                "This Python palindrome helper skips spaces with inner while loops, but "
                "crashes with IndexError on input '   ' (three spaces). What causes the crash?"
            ),
            question_type="single_choice",
            category="Coding and Output Prediction",
            subtopic="State & Edge-Case Handling",
            difficulty="Intermediate",
            options=_opts(
                "Strings in Python cannot be indexed inside while loops",
                "The inner loop while s[l] == ' ': lacks a boundary check l < r (or l < len(s)), causing l to increment past the end of the string",
                "Comparing s[l].lower() == s[r].lower() raises ValueError on spaces",
                "r -= 1 decrements r below -len(s) before l moves",
            ),
            correct_answers=["b"],
            explanation=(
                "Step 1: On '   ', the outer loop enters with l = 0, r = 2. Step 2: The inner "
                "loop increments l to 1, 2, and then 3 without re-checking l < r. "
                "Step 3: Accessing s[3] on a 3-character string raises IndexError."
            ),
            code_snippet=(
                "def is_pal(s):\n"
                "    l, r = 0, len(s) - 1\n"
                "    while l < r:\n"
                "        while s[l] == ' ':\n"
                "            l += 1\n"
                "        while s[r] == ' ':\n"
                "            r -= 1\n"
                "        if s[l].lower() != s[r].lower():\n"
                "            return False\n"
                "        l += 1; r -= 1\n"
                "    return True"
            ),
            language="python",
            negative_marks=neg,
            tags=base_tags + ["debugging", "two-pointers", "python"],
        ),
        _q(
            question_text=(
                "Inspect this Python rate-limiter refill function. Which bugs exist in the "
                "implementation? (Select all that apply.)"
            ),
            question_type="multiple_select",
            category="Coding and Output Prediction",
            subtopic="State & Edge-Case Handling",
            difficulty="Intermediate",
            options=_opts(
                "If clock skew makes now < last_ts, elapsed is negative and drains existing tokens",
                "Using integer floor division ((elapsed * rate) // 1000) drops sub-millisecond refills to 0 on frequent calls",
                "tokens is decremented unconditionally without checking if tokens >= cost first",
                "Using min(cap, ...) prevents tokens from ever dropping below 0",
            ),
            correct_answers=["a", "b", "c"],
            explanation=(
                "Step 1: Negative elapsed shrinks tokens instead of clamping max(0, now - last_ts) "
                "(a). Step 2: Truncating partial refill every call starves high-QPS traffic (b). "
                "Step 3: Missing if tokens >= cost: return False allows tokens to go negative (c). "
                "min(cap, ...) only caps the upper bound, not the lower bound (d)."
            ),
            code_snippet=(
                "def allow(state, now_ms, cost=1):\n"
                "    elapsed = now_ms - state['last_ts']\n"
                "    add_tok = (elapsed * state['rate']) // 1000\n"
                "    state['tokens'] = min(state['cap'], state['tokens'] + add_tok)\n"
                "    state['last_ts'] = now_ms\n"
                "    state['tokens'] -= cost\n"
                "    return True"
            ),
            language="python",
            negative_marks=neg,
            tags=base_tags + ["debugging", "rate-limiter", "python"],
        ),
        _q(
            question_text=(
                "This buggy Python exponential backoff helper accidentally calls max() "
                "instead of min() when applying max_delay = 10. What integer delay is printed? "
                "(Enter a single integer.)"
            ),
            question_type="short_answer",
            category="Coding and Output Prediction",
            subtopic="State & Edge-Case Handling",
            difficulty="Intermediate",
            options=[],
            correct_answers=["12", "12s", "12 s"],
            explanation=(
                "Step 1: For base = 3 and attempt = 2, raw = 3 * (2^2) = 3 * 4 = 12. "
                "Step 2: Because max(10, 12) is called instead of min(10, 12), the cap fails "
                "and returns 12."
            ),
            code_snippet=(
                "def backoff(base, attempt, max_delay=10):\n"
                "    raw = base * (2 ** attempt)\n"
                "    return max(max_delay, raw)\n"
                "print(backoff(3, 2))"
            ),
            language="python",
            negative_marks=neg,
            tags=base_tags + ["debugging", "backoff", "python"],
        ),
        # --- Subtopic C: Multi-Module Data Flow & Log Parsing (4 Qs: 2 SC, 1 MS, 1 CO) ---
        _q(
            question_text=(
                "What space-separated summary string is printed by this two-function Python "
                "log pipeline due to a case-mismatch key lookup?"
            ),
            question_type="code_output",
            category="Coding and Output Prediction",
            subtopic="Multi-Module Data Flow & Log Parsing",
            difficulty="Intermediate",
            options=_opts(
                "503:2 err:0",
                "503:2 err:2",
                "503:1 err:1",
                "503:0 err:2",
            ),
            correct_answers=["a"],
            explanation=(
                "Step 1: parse_logs splits three records: ('ERR', '503'), ('WARN', '200'), "
                "('ERR', '503'). Step 2: Code counts both '503' (value 2) and 'ERR' (value 2). "
                "Step 3: Summary reads counts.get('err', 0) in lowercase, missing uppercase "
                "'ERR' and returning 0 -> 503:2 err:0."
            ),
            code_snippet=(
                "def parse_logs(raw):\n"
                "    counts = {}\n"
                "    for row in raw.split('|'):\n"
                "        lvl, code, _ = row.split(':')\n"
                "        counts[lvl] = counts.get(lvl, 0) + 1\n"
                "        counts[code] = counts.get(code, 0) + 1\n"
                "    return counts\n"
                "c = parse_logs('ERR:503:timeout|WARN:200:ok|ERR:503:retry')\n"
                "print(f\"503:{c.get('503', 0)} err:{c.get('err', 0)}\")"
            ),
            language="python",
            negative_marks=neg,
            tags=base_tags + ["debugging", "parsing", "python"],
        ),
        _q(
            question_text=(
                "In this two-function inventory reservation pipeline, reserve_item() creates "
                "and returns a modified copy of stock, yet checkout() still sees stock['itemA'] "
                "== 5. Which fix resolves the stale state bug in checkout()?"
            ),
            question_type="single_choice",
            category="Coding and Output Prediction",
            subtopic="Multi-Module Data Flow & Log Parsing",
            difficulty="Intermediate",
            options=_opts(
                "Pass qty as a float instead of an integer",
                "Capture the returned dictionary in checkout() via stock = reserve_item(stock, 'itemA', 2)",
                "Change dict(stock) inside reserve_item() to stock.copy()",
                "Wrap print(stock['itemA']) in a try/except KeyError block",
            ),
            correct_answers=["b"],
            explanation=(
                "Step 1: reserve_item() constructs a shallow copy updated = dict(stock) and "
                "modifies updated without mutating the caller's stock dict. Step 2: Because "
                "checkout() ignores the return value, stock remains unchanged at 5. "
                "Step 3: Reassigning stock = reserve_item(...) captures the updated state."
            ),
            code_snippet=(
                "def reserve_item(stock, sku, qty):\n"
                "    updated = dict(stock)\n"
                "    updated[sku] = updated.get(sku, 0) - qty\n"
                "    return updated\n\n"
                "def checkout():\n"
                "    stock = {'itemA': 5}\n"
                "    reserve_item(stock, 'itemA', 2)\n"
                "    return stock['itemA']"
            ),
            language="python",
            negative_marks=neg,
            tags=base_tags + ["debugging", "data-flow", "python"],
        ),
        _q(
            question_text=(
                "Billing rules state that a flat 100 INR promotional coupon must be deducted "
                "from subtotal BEFORE applying 18% GST tax (and clamped at 0). Which line "
                "order error exists in this Python billing pipeline?"
            ),
            question_type="single_choice",
            category="Coding and Output Prediction",
            subtopic="Multi-Module Data Flow & Log Parsing",
            difficulty="Intermediate",
            options=_opts(
                "The tax rate 0.18 should be 18",
                "Tax is computed on the pre-coupon subtotal and the coupon is subtracted afterward, overcharging tax by 18 INR",
                "round() should be replaced by int()",
                "subtotal must be converted to a string before subtraction",
            ),
            correct_answers=["b"],
            explanation=(
                "Step 1: Applying 18% tax to 1000 gives 1180, then subtracting 100 gives 1080. "
                "Step 2: Applying the 100 coupon first gives taxable amount 900, and 900 * 1.18 "
                "= 1062. Step 3: Ordering tax before discount overcharges the customer by 18."
            ),
            code_snippet=(
                "def compute_invoice(subtotal, coupon=100):\n"
                "    taxed = round(subtotal * 1.18, 2)\n"
                "    final_total = max(0.0, taxed - coupon)\n"
                "    return final_total"
            ),
            language="python",
            negative_marks=neg,
            tags=base_tags + ["debugging", "business-logic", "python"],
        ),
        _q(
            question_text=(
                "Inspect this Python JSON manifest aggregator. Which realistic malformed or "
                "optional payload inputs will raise KeyError or TypeError? (Select all that apply.)"
            ),
            question_type="multiple_select",
            category="Coding and Output Prediction",
            subtopic="Multi-Module Data Flow & Log Parsing",
            difficulty="Intermediate",
            options=_opts(
                "An item dict omitting the optional 'weight' key (raises KeyError)",
                "A manifest dict where 'items' is JSON null -> None (raises TypeError iterating None)",
                "An item dict where 'qty' is serialized as string '3' (raises TypeError multiplying string by float)",
                "A manifest dict with 'items': [] (empty list)",
            ),
            correct_answers=["a", "b", "c"],
            explanation=(
                "Step 1: Direct indexing item['weight'] fails with KeyError if absent (a). "
                "Step 2: payload.get('items', []) returns None when key 'items' exists with "
                "value null (b). Step 3: Multiplying string '3' by float weight raises TypeError "
                "if weight is float (c). An empty list [] simply returns 0.0 safely (d)."
            ),
            code_snippet=(
                "def total_weight(payload):\n"
                "    total = 0.0\n"
                "    for item in payload.get('items', []):\n"
                "        total += item['qty'] * float(item['weight'])\n"
                "    return total"
            ),
            language="python",
            negative_marks=neg,
            tags=base_tags + ["debugging", "json", "python"],
        ),
        # --- Subtopic D: Recursion & Reference Bugs (3 Qs: 1 SC, 0 MS, 2 CO) ---
        _q(
            question_text=(
                "What list is printed by this Python recursive subset collector that appends "
                "path directly without copying (res.append(path)) before backtracking?"
            ),
            question_type="code_output",
            category="Coding and Output Prediction",
            subtopic="Recursion & Reference Bugs",
            difficulty="Intermediate",
            options=_opts(
                "[[], []]",
                "[[1], []]",
                "[[1, 2], [1], [2], []]",
                "[[1], [1]]",
            ),
            correct_answers=["a"],
            explanation=(
                "Step 1: res.append(path) stores a reference to the single mutable list object "
                "path, not a snapshot copy. Step 2: As backtracking executes path.pop(), all "
                "stored references mutate together. Step 3: When dfs(0) finishes, path is [], "
                "so both entries in res point to [] -> [[], []]."
            ),
            code_snippet=(
                "nums = [1]\n"
                "res, path = [], []\n"
                "def dfs(i):\n"
                "    if i == len(nums):\n"
                "        res.append(path)\n"
                "        return\n"
                "    path.append(nums[i])\n"
                "    dfs(i + 1)\n"
                "    path.pop()\n"
                "    dfs(i + 1)\n"
                "dfs(0)\n"
                "print(res)"
            ),
            language="python",
            negative_marks=neg,
            tags=base_tags + ["debugging", "recursion", "python"],
        ),
        _q(
            question_text=(
                "What two space-separated integers are printed by this Python recursive helper "
                "whose mutable default memo dict caches only n instead of (n, mult)?"
            ),
            question_type="code_output",
            category="Coding and Output Prediction",
            subtopic="Recursion & Reference Bugs",
            difficulty="Intermediate",
            options=_opts("6 6", "6 60", "3 30", "6 18"),
            correct_answers=["a"],
            explanation=(
                "Step 1: Calling calc(3, 1) computes calc(1,1)=1, calc(2,1)=3, calc(3,1)=6, "
                "storing {1: 1, 2: 3, 3: 6} inside the shared default memo dict. "
                "Step 2: Calling calc(3, 10) checks if n in memo -> finds key 3 and returns "
                "the stale cached value 6 instead of 60. Prints 6 6."
            ),
            code_snippet=(
                "def calc(n, mult, memo={}):\n"
                "    if n <= 0:\n"
                "        return 0\n"
                "    if n in memo:\n"
                "        return memo[n]\n"
                "    memo[n] = n * mult + calc(n - 1, mult)\n"
                "    return memo[n]\n"
                "print(calc(3, 1), calc(3, 10))"
            ),
            language="python",
            negative_marks=neg,
            tags=base_tags + ["debugging", "memoization", "python"],
        ),
        _q(
            question_text=(
                "A specification defines the height of a single-node binary tree as 0 (edge "
                "count), yet this Java method returns 1 for a single-node tree. What base "
                "case return value for null fixes it?"
            ),
            question_type="single_choice",
            category="Coding and Output Prediction",
            subtopic="Recursion & Reference Bugs",
            difficulty="Intermediate",
            options=_opts(
                "Return -1 when node == null",
                "Return Integer.MAX_VALUE when node == null",
                "Return 1 when node == null",
                "Change 1 + Math.max(...) to Math.max(...) only",
            ),
            correct_answers=["a"],
            explanation=(
                "Step 1: A leaf node has left == null and right == null. Step 2: If null "
                "returns -1, then 1 + max(-1, -1) = 0 for a single-node leaf, matching the "
                "edge-count definition while keeping 1 + max(left, right) accurate for all ancestors."
            ),
            code_snippet=(
                "int edgeHeight(Node node) {\n"
                "    if (node == null) return 0;\n"
                "    return 1 + Math.max(edgeHeight(node.left), edgeHeight(node.right));\n"
                "}"
            ),
            language="java",
            negative_marks=neg,
            tags=base_tags + ["debugging", "trees", "java"],
        ),
    ]


def _amazon_round_2_questions() -> list[dict]:
    """Amazon Round 2: OA2 DSA — Sliding Window, Heaps & Grid Traversal (25 Qs: 10 SC, 4 MS, 7 CO, 4 SA)."""
    neg = 0.25
    base_tags = ["amazon", "amazon-test-suit", "round-2"]
    return [
        # --- Subtopic A: Arrays, Hash Maps & Sliding Window (7 Qs: 3 SC, 1 MS, 2 CO, 1 SA) ---
        _q(
            question_text=(
                "In an Amazon fulfillment center, you must find two distinct package slots "
                "in an unsorted array of N weights whose sum equals a truck capacity target. "
                "What are the optimal time and auxiliary space complexities using a single-pass "
                "hash map?"
            ),
            question_type="single_choice",
            category="Data Structures and Algorithms",
            subtopic="Arrays, Hash Maps & Sliding Window",
            difficulty="Intermediate",
            options=_opts(
                "O(N log N) time and O(1) space",
                "O(N) average time and O(N) space",
                "O(N^2) time and O(1) space",
                "O(N) time and O(1) space",
            ),
            correct_answers=["b"],
            explanation=(
                "Step 1: Iterating once from left to right, check if (target - weight[i]) "
                "exists in a hash map in O(1) average time, then insert weight[i] -> i. "
                "Step 2: Single pass takes O(N) expected time and stores up to N keys in O(N) space."
            ),
            negative_marks=neg,
            tags=base_tags + ["hashing", "arrays"],
        ),
        _q(
            question_text=(
                "To find the maximum sum among all contiguous subarrays of length k whose "
                "elements are ALL distinct (Amazon Stock Price Monitor), why does a fixed "
                "sliding window with a frequency map outperform recomputing sets per window?"
            ),
            question_type="single_choice",
            category="Data Structures and Algorithms",
            subtopic="Arrays, Hash Maps & Sliding Window",
            difficulty="Intermediate",
            options=_opts(
                "Because sliding window updates only 1 entering and 1 leaving element in O(1) per step, reducing total time from O(N * k) to O(N)",
                "Because frequency maps automatically sort elements inside the window",
                "Because sliding window requires zero auxiliary memory",
                "Because Python sets cannot hold more than k integers",
            ),
            correct_answers=["a"],
            explanation=(
                "Step 1: Rebuilding a set of k elements at each of the (N - k + 1) positions "
                "takes O(N * k) time. Step 2: Incrementing freq[in] and decrementing freq[out] "
                "(deleting when count reaches 0) maintains len(freq) == k distinctness and "
                "running sum in O(1) per slide, achieving O(N) total time."
            ),
            negative_marks=neg,
            tags=base_tags + ["sliding-window", "hashing"],
        ),
        _q(
            question_text=(
                "In the O(N) Minimum Window Substring algorithm finding the shortest slice of "
                "stream S containing all required SKU counts in T, when is it valid to advance "
                "the left pointer to shrink the window?"
            ),
            question_type="single_choice",
            category="Data Structures and Algorithms",
            subtopic="Arrays, Hash Maps & Sliding Window",
            difficulty="Intermediate",
            options=_opts(
                "Only when the window length exceeds len(T) * 2",
                "While formed_required_skus == total_required_unique_skus, advancing left and recording shorter valid windows until validity breaks",
                "Immediately whenever S[left] appears in T",
                "Only after right reaches the end of string S",
            ),
            correct_answers=["b"],
            explanation=(
                "Step 1: Track how many distinct required characters have met their target "
                "frequency (formed == required). Step 2: As long as all requirements stay "
                "satisfied, shrinking from left tightens the window to find the shortest "
                "valid span ending at right before expanding right again."
            ),
            negative_marks=neg,
            tags=base_tags + ["sliding-window", "strings"],
        ),
        _q(
            question_text=(
                "Which conditions allow a variable-size sliding window [left, right] to run "
                "in O(N) amortized time without resetting left back to an earlier position? "
                "(Select all that apply.)"
            ),
            question_type="multiple_select",
            category="Data Structures and Algorithms",
            subtopic="Arrays, Hash Maps & Sliding Window",
            difficulty="Intermediate",
            options=_opts(
                "Window validity is monotonic: if [left, right] is valid (or invalid), shrinking left preserves that monotonicity predictably",
                "Both left and right pointers move strictly monotonically forward from 0 to N - 1",
                "Incremental add(right) and remove(left) state updates execute in O(1) time",
                "The array contains arbitrary positive and negative integers in a sum <= K window problem",
            ),
            correct_answers=["a", "b", "c"],
            explanation=(
                "Step 1: O(N) sliding window holds because each element enters via right once "
                "and leaves via left once (b) with O(1) updates (c). Step 2: This is valid "
                "only when validity changes monotonically (a). Negative integers break sum "
                "monotonicity (d)."
            ),
            negative_marks=neg,
            tags=base_tags + ["sliding-window", "invariants"],
        ),
        _q(
            question_text=(
                "What integer length is printed by this Python sliding window script finding "
                "the longest substring with at most 2 distinct warehouse zone codes in 'abaccc'?"
            ),
            question_type="code_output",
            category="Coding and Output Prediction",
            subtopic="Arrays, Hash Maps & Sliding Window",
            difficulty="Intermediate",
            options=_opts("3", "4", "5", "2"),
            correct_answers=["b"],
            explanation=(
                "Step 1: 'aba' has 2 distinct chars (len 3). Step 2: Adding 'c' at index 3 "
                "gives 3 distinct chars; shrinking removes 'a' then 'b' -> window 'ac' (len 2). "
                "Step 3: Extending through 'ccc' yields 'accc' with 2 distinct chars and length 4."
            ),
            code_snippet=(
                "s = 'abaccc'\n"
                "freq = {}\n"
                "left = best = 0\n"
                "for right, ch in enumerate(s):\n"
                "    freq[ch] = freq.get(ch, 0) + 1\n"
                "    while len(freq) > 2:\n"
                "        lc = s[left]\n"
                "        freq[lc] -= 1\n"
                "        if freq[lc] == 0:\n"
                "            del freq[lc]\n"
                "        left += 1\n"
                "    best = max(best, right - left + 1)\n"
                "print(best)"
            ),
            language="python",
            negative_marks=neg,
            tags=base_tags + ["sliding-window", "python"],
        ),
        _q(
            question_text=(
                "What integer subarray count is printed by this Python prefix-sum hash map "
                "trace for nums = [1, 2, 3, -1, 5] and target k = 5?"
            ),
            question_type="code_output",
            category="Coding and Output Prediction",
            subtopic="Arrays, Hash Maps & Sliding Window",
            difficulty="Intermediate",
            options=_opts("2", "3", "4", "1"),
            correct_answers=["b"],
            explanation=(
                "Step 1: Prefix sums are 1, 3, 6, 5, 10 with seen = {0: 1}. "
                "Step 2: At prefix 6 -> need 1 (found 1: [2, 3]). At prefix 5 -> need 0 (found 1: "
                "[1, 2, 3, -1]). At prefix 10 -> need 5 (found 1: [5]). "
                "Step 3: Total printed count is 3."
            ),
            code_snippet=(
                "nums = [1, 2, 3, -1, 5]\n"
                "seen = {0: 1}\n"
                "pref = ans = 0\n"
                "for x in nums:\n"
                "    pref += x\n"
                "    ans += seen.get(pref - 5, 0)\n"
                "    seen[pref] = seen.get(pref, 0) + 1\n"
                "print(ans)"
            ),
            language="python",
            negative_marks=neg,
            tags=base_tags + ["prefix-sum", "python"],
        ),
        _q(
            question_text=(
                "Given the delivery latency array [4, 2, 1, 7, 8, 1, 2, 8, 1, 0] and window "
                "size k = 3, what is the maximum sum of any contiguous subarray of length 3? "
                "(Enter a single integer.)"
            ),
            question_type="short_answer",
            category="Data Structures and Algorithms",
            subtopic="Arrays, Hash Maps & Sliding Window",
            difficulty="Intermediate",
            options=[],
            correct_answers=["16"],
            explanation=(
                "Step 1: Evaluate all windows of length 3: [4,2,1]=7, [2,1,7]=10, [1,7,8]=16, "
                "[7,8,1]=16, [8,1,2]=11, [1,2,8]=11, [2,8,1]=11, [8,1,0]=9. "
                "Step 2: The maximum contiguous window sum is 16."
            ),
            negative_marks=neg,
            tags=base_tags + ["sliding-window", "arrays"],
        ),
        # --- Subtopic B: Heaps & Priority Queues (Top-K) (6 Qs: 2 SC, 1 MS, 2 CO, 1 SA) ---
        _q(
            question_text=(
                "To find the K closest fulfillment centers to a customer among N total centers "
                "(where N = 1,000,000 and K = 10), why is maintaining a Max-Heap of size K "
                "better than pushing all N centers into a Min-Heap?"
            ),
            question_type="single_choice",
            category="Data Structures and Algorithms",
            subtopic="Heaps & Priority Queues (Top-K)",
            difficulty="Intermediate",
            options=_opts(
                "A Max-Heap of size K uses O(K) space and O(N log K) time, discarding farther centers as it streams rather than storing all N items in O(N) memory",
                "A Min-Heap cannot compare floating-point Euclidean distances",
                "A Max-Heap sorts all N centers in O(N) time",
                "A Min-Heap always requires O(N^2) build time",
            ),
            correct_answers=["a"],
            explanation=(
                "Step 1: Keeping a bounded Max-Heap of size K exposes the farthest among the K "
                "best candidates at the root. Step 2: Any new center closer than the root pops "
                "the root and inserts the new center in O(log K), bounding memory to O(K) and "
                "time to O(N log K) instead of O(N) space and O(N + K log N) time."
            ),
            negative_marks=neg,
            tags=base_tags + ["heaps", "top-k"],
        ),
        _q(
            question_text=(
                "What is the optimal time complexity to merge K sorted delivery log streams "
                "containing N records in total using a min-heap of size K?"
            ),
            question_type="single_choice",
            category="Data Structures and Algorithms",
            subtopic="Heaps & Priority Queues (Top-K)",
            difficulty="Intermediate",
            options=_opts("O(N * K)", "O(N log K)", "O(K log N)", "O(N log N)"),
            correct_answers=["b"],
            explanation=(
                "Step 1: The min-heap holds at most 1 active head element from each of the K "
                "streams (size <= K). Step 2: Each of the N total records is pushed once and "
                "popped once, costing O(log K) per record -> O(N log K) total time."
            ),
            negative_marks=neg,
            tags=base_tags + ["heaps", "k-way-merge"],
        ),
        _q(
            question_text=(
                "Which invariants hold for a Two-Heap Running Median structure using a "
                "lower max-heap and an upper min-heap? (Select all that apply.)"
            ),
            question_type="multiple_select",
            category="Data Structures and Algorithms",
            subtopic="Heaps & Priority Queues (Top-K)",
            difficulty="Intermediate",
            options=_opts(
                "Every value in lower_max_heap is less than or equal to every value in upper_min_heap",
                "The size difference |len(lower) - len(upper)| is kept <= 1 after every insertion",
                "Reading the current median takes O(1) time without modifying either heap",
                "Both heaps must be merged into one sorted array on every query",
            ),
            correct_answers=["a", "b", "c"],
            explanation=(
                "Step 1: Partitioning lower <= upper (a) and rebalancing sizes within 1 (b) "
                "keeps the middle element(s) directly at the heap tops for O(1) median reads "
                "(c). Merging on every query (d) would degrade queries to O(N)."
            ),
            negative_marks=neg,
            tags=base_tags + ["heaps", "streaming"],
        ),
        _q(
            question_text=(
                "What minimum total merge cost is printed by this Python heapq implementation "
                "of Connect Ropes (Optimal Merge Pattern) on lengths [4, 3, 2, 6]?"
            ),
            question_type="code_output",
            category="Coding and Output Prediction",
            subtopic="Heaps & Priority Queues (Top-K)",
            difficulty="Intermediate",
            options=_opts("26", "29", "31", "34"),
            correct_answers=["b"],
            explanation=(
                "Step 1: Heap starts [2, 3, 4, 6]. Pop 2 and 3 -> merge cost 5, push 5 -> [4, 5, 6]. "
                "Step 2: Pop 4 and 5 -> merge cost 9, push 9 -> [6, 9]. Step 3: Pop 6 and 9 -> "
                "merge cost 15. Total cost = 5 + 9 + 15 = 29."
            ),
            code_snippet=(
                "import heapq\n"
                "ropes = [4, 3, 2, 6]\n"
                "heapq.heapify(ropes)\n"
                "cost = 0\n"
                "while len(ropes) > 1:\n"
                "    s = heapq.heappop(ropes) + heapq.heappop(ropes)\n"
                "    cost += s\n"
                "    heapq.heappush(ropes, s)\n"
                "print(cost)"
            ),
            language="python",
            negative_marks=neg,
            tags=base_tags + ["heaps", "greedy", "python"],
        ),
        _q(
            question_text=(
                "What Python list of top-2 error codes (ordered by highest frequency, breaking "
                "ties alphabetically ascending) is printed by this heapq.nsmallest snippet?"
            ),
            question_type="code_output",
            category="Coding and Output Prediction",
            subtopic="Heaps & Priority Queues (Top-K)",
            difficulty="Intermediate",
            options=_opts(
                "['e1', 'e2']",
                "['e2', 'e1']",
                "['e1', 'e3']",
                "['e2', 'e3']",
            ),
            correct_answers=["a"],
            explanation=(
                "Step 1: Frequencies are e1: 3, e2: 3, e3: 1. Step 2: Key (-freq, code) produces "
                "(-3, 'e1'), (-3, 'e2'), (-1, 'e3'). Step 3: Comparing tuples, (-3, 'e1') < "
                "(-3, 'e2') < (-1, 'e3'), so top 2 codes printed are ['e1', 'e2']."
            ),
            code_snippet=(
                "import heapq\n"
                "from collections import Counter\n"
                "logs = ['e2', 'e1', 'e2', 'e3', 'e1', 'e2', 'e1']\n"
                "cnt = Counter(logs)\n"
                "top = heapq.nsmallest(2, cnt.items(), key=lambda x: (-x[1], x[0]))\n"
                "print([k for k, _ in top])"
            ),
            language="python",
            negative_marks=neg,
            tags=base_tags + ["heaps", "top-k", "python"],
        ),
        _q(
            question_text=(
                "Suppose merging two parcel piles of sizes a and b incurs cost (a + b). "
                "What is the minimum total cost to merge all four piles [5, 8, 3, 10] into "
                "one single pile? (Enter a single integer.)"
            ),
            question_type="short_answer",
            category="Data Structures and Algorithms",
            subtopic="Heaps & Priority Queues (Top-K)",
            difficulty="Intermediate",
            options=[],
            correct_answers=["50"],
            explanation=(
                "Step 1: Always merge the two smallest piles via a min-heap: merge 3 and 5 "
                "(cost 8) -> piles [8, 8, 10]. Step 2: Merge 8 and 8 (cost 16) -> piles [10, 16]. "
                "Step 3: Merge 10 and 16 (cost 26). Total minimum cost = 8 + 16 + 26 = 50."
            ),
            negative_marks=neg,
            tags=base_tags + ["heaps", "greedy"],
        ),
        # --- Subtopic C: Grid BFS/DFS & Shortest Path (6 Qs: 2 SC, 1 MS, 2 CO, 1 SA) ---
        _q(
            question_text=(
                "An Amazon warehouse robot must reach a target shelf in an unweighted R x C "
                "grid with obstacle cells. Why is Breadth-First Search (BFS) preferred over "
                "Depth-First Search (DFS) to find the shortest path?"
            ),
            question_type="single_choice",
            category="Data Structures and Algorithms",
            subtopic="Grid BFS/DFS & Shortest Path",
            difficulty="Intermediate",
            options=_opts(
                "Because BFS explores cells in non-decreasing distance waves, guaranteeing the first time the target is reached is a shortest path",
                "Because DFS cannot traverse 4-directional grid neighbors",
                "Because BFS uses O(1) memory on arbitrary grids",
                "Because DFS always runs in O((R * C)^2) time",
            ),
            correct_answers=["a"],
            explanation=(
                "Step 1: In an unweighted graph, path length equals hop count. Step 2: BFS "
                "processes all cells at distance d before any cell at distance d + 1, so the "
                "very first visit to the target is provably minimum-length. DFS can wander "
                "along a longer winding path first."
            ),
            negative_marks=neg,
            tags=base_tags + ["bfs", "grid"],
        ),
        _q(
            question_text=(
                "In Grid BFS, why must you mark a neighbor cell as visited immediately when "
                "enqueuing it rather than waiting until it is dequeued?"
            ),
            question_type="single_choice",
            category="Data Structures and Algorithms",
            subtopic="Grid BFS/DFS & Shortest Path",
            difficulty="Intermediate",
            options=_opts(
                "Because Python deque refuses duplicate tuples",
                "Because otherwise multiple neighbors in the current frontier can enqueue the same cell repeatedly before it is popped, causing exponential queue blow-up",
                "Because marking on dequeue reverses the shortest-path distance",
                "Because BFS queues must remain sorted by row index",
            ),
            correct_answers=["b"],
            explanation=(
                "Step 1: On a 2D grid, cell (r, c) can be reached from two diagonal paths "
                "(r-1, c) and (r, c-1) at the same wave. Step 2: If neither marks (r, c) upon "
                "enqueue, both push (r, c), which then pushes its neighbors twice, blowing up "
                "time and memory exponentially."
            ),
            negative_marks=neg,
            tags=base_tags + ["bfs", "grid"],
        ),
        _q(
            question_text=(
                "Which statements accurately describe 0-1 BFS (using a double-ended queue) "
                "and Dijkstra's algorithm on a grid with edge weights in {0, 1}? "
                "(Select all that apply.)"
            ),
            question_type="multiple_select",
            category="Data Structures and Algorithms",
            subtopic="Grid BFS/DFS & Shortest Path",
            difficulty="Intermediate",
            options=_opts(
                "0-1 BFS pushes 0-weight transitions to the front of the deque and 1-weight transitions to the back",
                "0-1 BFS computes shortest paths on an R x C grid with {0, 1} weights in O(R * C) time",
                "Dijkstra's algorithm also solves {0, 1}-weighted grids accurately in O(R * C * log(R * C)) time",
                "0-1 BFS handles negative edge weights like -2 accurately without extra passes",
            ),
            correct_answers=["a", "b", "c"],
            explanation=(
                "Step 1: Pushing 0-cost edges to front and 1-cost edges to back keeps deque "
                "distances monotonic (a) in O(V + E) = O(R * C) time (b). Step 2: Standard "
                "Dijkstra also handles non-negative weights (c), while negative weights break "
                "both 0-1 BFS and Dijkstra (d)."
            ),
            negative_marks=neg,
            tags=base_tags + ["bfs", "dijkstra", "graphs"],
        ),
        _q(
            question_text=(
                "What integer number of minutes until all reachable warehouse zones receive "
                "an alert is printed by this Python multi-source BFS trace?"
            ),
            question_type="code_output",
            category="Coding and Output Prediction",
            subtopic="Grid BFS/DFS & Shortest Path",
            difficulty="Intermediate",
            options=_opts("3", "4", "5", "-1"),
            correct_answers=["b"],
            explanation=(
                "Step 1: Start with alert (2) at (0,0) and fresh zones (1) at 6 cells. "
                "Step 2: Wave 1 marks (0,1) and (1,0); Wave 2 marks (0,2) and (1,1); "
                "Wave 3 marks (2,1); Wave 4 marks (2,2). Step 3: Remaining fresh == 0, "
                "printing 4 minutes."
            ),
            code_snippet=(
                "from collections import deque\n"
                "g = [[2, 1, 1], [1, 1, 0], [0, 1, 1]]\n"
                "q = deque()\n"
                "fresh = 0\n"
                "for r in range(3):\n"
                "    for c in range(3):\n"
                "        if g[r][c] == 2: q.append((r, c))\n"
                "        elif g[r][c] == 1: fresh += 1\n"
                "mins = 0\n"
                "while q and fresh > 0:\n"
                "    for _ in range(len(q)):\n"
                "        r, c = q.popleft()\n"
                "        for dr, dc in ((1,0),(-1,0),(0,1),(0,-1)):\n"
                "            nr, nc = r + dr, c + dc\n"
                "            if 0 <= nr < 3 and 0 <= nc < 3 and g[nr][nc] == 1:\n"
                "                g[nr][nc] = 2; fresh -= 1; q.append((nr, nc))\n"
                "    mins += 1\n"
                "print(mins if fresh == 0 else -1)"
            ),
            language="python",
            negative_marks=neg,
            tags=base_tags + ["bfs", "grid", "python"],
        ),
        _q(
            question_text=(
                "What integer number of 4-directionally connected warehouse clusters (islands "
                "of 1s) is printed by this Python grid DFS script?"
            ),
            question_type="code_output",
            category="Coding and Output Prediction",
            subtopic="Grid BFS/DFS & Shortest Path",
            difficulty="Intermediate",
            options=_opts("1", "2", "3", "4"),
            correct_answers=["b"],
            explanation=(
                "Step 1: Top-left cells (0,0), (0,1), and (1,0) form 1 connected cluster. "
                "Step 2: Bottom-right cells (1,3), (2,2), and (2,3) form a second separate "
                "cluster (diagonal neighbors (0,1) and (1,3) do not touch orthogonally). "
                "Step 3: Printed count is 2."
            ),
            code_snippet=(
                "g = [[1, 1, 0, 0], [1, 0, 0, 1], [0, 0, 1, 1]]\n"
                "def sink(r, c):\n"
                "    if not (0 <= r < 3 and 0 <= c < 4 and g[r][c] == 1):\n"
                "        return\n"
                "    g[r][c] = 0\n"
                "    for dr, dc in ((1,0),(-1,0),(0,1),(0,-1)):\n"
                "        sink(r + dr, c + dc)\n"
                "cnt = 0\n"
                "for r in range(3):\n"
                "    for c in range(4):\n"
                "        if g[r][c] == 1:\n"
                "            cnt += 1\n"
                "            sink(r, c)\n"
                "print(cnt)"
            ),
            language="python",
            negative_marks=neg,
            tags=base_tags + ["dfs", "grid", "python"],
        ),
        _q(
            question_text=(
                "What is the worst-case time complexity of standard Breadth-First Search on "
                "an R x C grid where each cell connects to at most 4 orthogonal neighbors? "
                "(Express in Big-O in terms of R and C, e.g., O(R*C).)"
            ),
            question_type="short_answer",
            category="Data Structures and Algorithms",
            subtopic="Grid BFS/DFS & Shortest Path",
            difficulty="Intermediate",
            options=[],
            correct_answers=["O(R*C)", "O(R * C)", "O(RC)", "O(C*R)", "O(C * R)", "O(CR)"],
            explanation=(
                "Step 1: The grid graph has V = R * C vertices and at most E <= 4 * R * C "
                "edges. Step 2: BFS visits each cell at most once and inspects at most 4 "
                "neighbors per cell, giving O(V + E) = O(R * C)."
            ),
            negative_marks=neg,
            tags=base_tags + ["bfs", "complexity"],
        ),
        # --- Subtopic D: Intervals, Greedy & Dynamic Programming (6 Qs: 3 SC, 1 MS, 1 CO, 1 SA) ---
        _q(
            question_text=(
                "When using a Min-Heap to compute the minimum number of delivery docks needed "
                "for N scheduled truck arrival/departure intervals, what does the heap store?"
            ),
            question_type="single_choice",
            category="Data Structures and Algorithms",
            subtopic="Intervals, Greedy & Dynamic Programming",
            difficulty="Intermediate",
            options=_opts(
                "The start times of all intervals sorted in descending order",
                "The end (departure) times of currently occupied docks so the earliest-freeing dock is checked in O(1) at the heap top",
                "The duration (end - start) of each truck",
                "The truck IDs ordered alphabetically",
            ),
            correct_answers=["b"],
            explanation=(
                "Step 1: Sort intervals by start time ascending. Step 2: Store occupied dock "
                "departure times in a min-heap so the earliest-available dock is heap[0]. "
                "Step 3: If next.start >= heap[0], pop and reuse that dock; otherwise allocate "
                "a new dock. Heap size at the end equals minimum docks required in O(N log N)."
            ),
            negative_marks=neg,
            tags=base_tags + ["intervals", "heaps"],
        ),
        _q(
            question_text=(
                "To merge all overlapping closed maintenance windows [start, end] in O(N log N) "
                "time, how must you sort the intervals first and when do two consecutive "
                "intervals prev and curr overlap?"
            ),
            question_type="single_choice",
            category="Data Structures and Algorithms",
            subtopic="Intervals, Greedy & Dynamic Programming",
            difficulty="Intermediate",
            options=_opts(
                "Sort by duration ascending; overlap when curr.end > prev.start",
                "Sort by start time ascending; overlap when curr.start <= prev.end",
                "Sort by end time descending; overlap when curr.start < prev.start",
                "Sorting is unnecessary; compare every adjacent pair in the input",
            ),
            correct_answers=["b"],
            explanation=(
                "Step 1: Sorting by start ascending guarantees any interval overlapping prev "
                "appears immediately with curr.start >= prev.start. Step 2: For closed intervals, "
                "curr overlaps prev iff curr.start <= prev.end, in which case prev.end updates "
                "to max(prev.end, curr.end)."
            ),
            negative_marks=neg,
            tags=base_tags + ["intervals", "sorting"],
        ),
        _q(
            question_text=(
                "Why does a greedy largest-coin-first strategy fail to find the minimum number "
                "of boxes needed to pack 6 items using box capacities [1, 3, 4]?"
            ),
            question_type="single_choice",
            category="Data Structures and Algorithms",
            subtopic="Intervals, Greedy & Dynamic Programming",
            difficulty="Intermediate",
            options=_opts(
                "Because greedy picks capacity 4 first and needs 4 + 1 + 1 = 3 boxes, whereas Dynamic Programming finds 3 + 3 = 2 boxes",
                "Because 6 is not divisible by 4",
                "Because greedy cannot handle odd numbers like 3",
                "Because Dynamic Programming always runs in O(1) space",
            ),
            correct_answers=["a"],
            explanation=(
                "Step 1: Non-canonical denominations [1, 3, 4] violate the greedy choice "
                "property. Step 2: Greedy takes 4 leaving remainder 2 -> 1 + 1 (3 boxes total). "
                "Step 3: Bottom-up DP evaluates all subproblems and finds 3 + 3 = 2 boxes."
            ),
            negative_marks=neg,
            tags=base_tags + ["dp", "greedy"],
        ),
        _q(
            question_text=(
                "Which problems satisfy both Optimal Substructure and Overlapping Subproblems, "
                "making them classic candidates for Dynamic Programming? (Select all that apply.)"
            ),
            question_type="multiple_select",
            category="Data Structures and Algorithms",
            subtopic="Intervals, Greedy & Dynamic Programming",
            difficulty="Intermediate",
            options=_opts(
                "0/1 Knapsack capacity optimization",
                "Levenshtein Edit Distance between two strings",
                "Longest Increasing Subsequence length",
                "Standard Merge Sort of an array of distinct integers",
            ),
            correct_answers=["a", "b", "c"],
            explanation=(
                "Step 1: 0/1 Knapsack (a), Edit Distance (b), and LIS (c) decompose into "
                "recurring subproblems whose results are reused multiple times. "
                "Step 2: Merge Sort splits an array into disjoint halves with zero overlapping "
                "subproblems, so it is Divide-and-Conquer rather than DP (d)."
            ),
            negative_marks=neg,
            tags=base_tags + ["dp", "algorithms"],
        ),
        _q(
            question_text=(
                "What maximum non-adjacent shipment total is printed by this Python 1D "
                "House Robber DP trace on values [3, 2, 5, 10, 7]?"
            ),
            question_type="code_output",
            category="Coding and Output Prediction",
            subtopic="Intervals, Greedy & Dynamic Programming",
            difficulty="Intermediate",
            options=_opts("13", "15", "17", "12"),
            correct_answers=["b"],
            explanation=(
                "Step 1: At 3 -> prev1=3. At 2 -> max(3, 0+2)=3. At 5 -> max(3, 3+5)=8. "
                "Step 2: At 10 -> max(8, 3+10)=13. At 7 -> max(13, 8+7)=15 (picking 3 + 5 + 7). "
                "Printed value is 15."
            ),
            code_snippet=(
                "vals = [3, 2, 5, 10, 7]\n"
                "prev2 = prev1 = 0\n"
                "for v in vals:\n"
                "    prev2, prev1 = prev1, max(prev1, prev2 + v)\n"
                "print(prev1)"
            ),
            language="python",
            negative_marks=neg,
            tags=base_tags + ["dp", "python"],
        ),
        _q(
            question_text=(
                "What is the maximum number of mutually non-overlapping delivery slots "
                "(touching endpoints like [1, 3] and [3, 5] are allowed) you can select from "
                "[[1, 3], [2, 4], [3, 5], [0, 6], [5, 7]]? (Enter a single integer.)"
            ),
            question_type="short_answer",
            category="Data Structures and Algorithms",
            subtopic="Intervals, Greedy & Dynamic Programming",
            difficulty="Intermediate",
            options=[],
            correct_answers=["3"],
            explanation=(
                "Step 1: Sort by finish time ascending: [1, 3], [2, 4], [3, 5], [0, 6], [5, 7]. "
                "Step 2: Pick [1, 3] (end=3); skip [2, 4] (2 < 3); pick [3, 5] (3 >= 3, end=5); "
                "skip [0, 6] (0 < 5); pick [5, 7] (5 >= 5). Total selected = 3."
            ),
            negative_marks=neg,
            tags=base_tags + ["greedy", "intervals"],
        ),
    ]


def _amazon_round_3_questions() -> list[dict]:
    """Amazon Round 3: Work Simulation & 16 Leadership Principles (SJT) (25 Qs: 17 SC, 6 MS, 0 CO, 2 SA)."""
    neg = 0.0
    base_tags = ["amazon", "amazon-test-suit", "round-3"]
    return [
        # --- Subtopic A: Work Simulation Triage (10 Qs: 7 SC, 2 MS, 1 SA) ---
        _q(
            question_text=(
                "During a peak sale event, checkout p99 latency spikes to 4 seconds immediately "
                "after a routine feature-config push, causing cart abandonment. What should "
                "your on-call action be first?"
            ),
            question_type="single_choice",
            category="Company-Style Placement Preparation",
            subtopic="Work Simulation Triage",
            difficulty="Intermediate",
            options=_opts(
                "Leave the config live for two hours while manually attaching a profiler in production",
                "Immediately roll back the config change to restore customer checkout, then perform root-cause analysis in staging",
                "Restart random database nodes to see if latency drops",
                "Mute the PagerDuty alert until the sale ends",
            ),
            correct_answers=["b"],
            explanation=(
                "Step 1: Customer Obsession prioritizes restoring customer experience immediately "
                "when a recent change correlates with a live outage. Step 2: Rolling back the "
                "config stops customer impact in seconds, after which Dive Deep investigation "
                "in staging identifies the underlying defect safely."
            ),
            negative_marks=neg,
            tags=base_tags + ["work-simulation", "incident-response"],
        ),
        _q(
            question_text=(
                "Two partner teams request urgent API changes before a release freeze, and "
                "you only have capacity to ship one safely: Team A needs a fix unblocking "
                "10,000 delayed customer refunds; Team B wants an internal metrics filter. "
                "What is the best decision?"
            ),
            question_type="single_choice",
            category="Company-Style Placement Preparation",
            subtopic="Work Simulation Triage",
            difficulty="Intermediate",
            options=_opts(
                "Ship Team B's filter because it requires fewer lines of code",
                "Prioritize Team A's customer-refund blocker first, and transparently communicate the revised delivery timeline and workaround to Team B",
                "Merge both changes without integration tests to satisfy both teams",
                "Ask both teams to wait until next month so you do not have to choose",
            ),
            correct_answers=["b"],
            explanation=(
                "Step 1: Evaluating blast radius and direct customer harm places 10,000 blocked "
                "refunds above an internal dashboard enhancement. Step 2: Communicating clearly "
                "with Team B earns trust while keeping engineering standards intact."
            ),
            negative_marks=neg,
            tags=base_tags + ["work-simulation", "prioritization"],
        ),
        _q(
            question_text=(
                "A teammate asks you to approve their PR while skipping unit tests and canary "
                "deployment so the team can hit a Friday sprint demo goal. How should you respond?"
            ),
            question_type="single_choice",
            category="Company-Style Placement Preparation",
            subtopic="Work Simulation Triage",
            difficulty="Intermediate",
            options=_opts(
                "Approve the PR immediately so the sprint velocity chart looks green",
                "Decline bypassing the quality gate, offer to pair on fast targeted tests and canary verification, and escalate scope risk if the deadline cannot hold",
                "Merge it directly to main without reviewing",
                "Delete the failing test suite temporarily so CI passes",
            ),
            correct_answers=["b"],
            explanation=(
                "Step 1: Insisting on the Highest Standards protects production from regressions "
                "even under schedule pressure. Step 2: Offering hands-on pairing helps unblock "
                "the teammate constructively without compromising deployment safety."
            ),
            negative_marks=neg,
            tags=base_tags + ["work-simulation", "quality-standards"],
        ),
        _q(
            question_text=(
                "Your service dashboard shows median (p50) latency is steady at 40 ms, yet p99 "
                "latency spikes to 3.2 seconds at the top of every hour (:00). What is the "
                "most effective diagnostic next step?"
            ),
            question_type="single_choice",
            category="Company-Style Placement Preparation",
            subtopic="Work Simulation Triage",
            difficulty="Intermediate",
            options=_opts(
                "Ignore p99 because median latency meets the 50 ms target",
                "Correlate the :00 spikes against scheduled hourly cron jobs, cache TTL expirations, or garbage-collection/compaction events in traces and logs",
                "Double the number of frontend CSS stylesheets",
                "Assume network cables overheat once per hour",
            ),
            correct_answers=["b"],
            explanation=(
                "Step 1: Periodic hourly p99 spikes point strongly to synchronized background "
                "work or mass cache expiration at :00. Step 2: Diving deep into aligned traces, "
                "GC logs, and cron schedules isolates the exact tail-latency trigger."
            ),
            negative_marks=neg,
            tags=base_tags + ["work-simulation", "dive-deep"],
        ),
        _q(
            question_text=(
                "Your team can ship a reversible feature-flagged checkout improvement in 3 days "
                "to gather real user data, or spend 6 weeks building a generic multi-region "
                "plugin framework before validating demand. Which approach aligns best with "
                "Amazon engineering judgment?"
            ),
            question_type="single_choice",
            category="Company-Style Placement Preparation",
            subtopic="Work Simulation Triage",
            difficulty="Intermediate",
            options=_opts(
                "Spend 6 weeks building the speculative abstraction first",
                "Ship the reversible feature-flagged solution quickly (Bias for Action) and iterate using real customer metrics",
                "Cancel the feature completely until all regions adopt identical schemas",
                "Hardcode the feature with no rollback switch or monitoring",
            ),
            correct_answers=["b"],
            explanation=(
                "Step 1: A feature-flagged release is a low-cost reversible two-way door. "
                "Step 2: Shipping fast validates customer value early and avoids over-engineering "
                "speculative abstractions."
            ),
            negative_marks=neg,
            tags=base_tags + ["work-simulation", "bias-for-action"],
        ),
        _q(
            question_text=(
                "Chronic technical debt in an order-retry worker causes intermittent duplicate "
                "email alerts, generating 200 support tickets weekly, while product management "
                "pushes solely for new UI widgets. How should you advocate for fixing the debt?"
            ),
            question_type="single_choice",
            category="Company-Style Placement Preparation",
            subtopic="Work Simulation Triage",
            difficulty="Intermediate",
            options=_opts(
                "Refuse to work on any product features until the entire codebase is rewritten",
                "Quantify the customer pain, support ticket cost, and engineering on-call hours lost, and propose a scoped sprint allocation to fix the retry idempotency",
                "Quietly turn off all customer notification emails",
                "Hide the support ticket metrics from leadership",
            ),
            correct_answers=["b"],
            explanation=(
                "Step 1: Translating technical debt into measurable customer friction and support "
                "cost turns an abstract engineering complaint into a clear business priority. "
                "Step 2: Scoped remediation earns stakeholder buy-in."
            ),
            negative_marks=neg,
            tags=base_tags + ["work-simulation", "ownership"],
        ),
        _q(
            question_text=(
                "During an Amazon Correction of Error (COE) review after a SEV-2 outage, which "
                "practices reflect Amazon's operational culture? (Select all that apply.)"
            ),
            question_type="multiple_select",
            category="Company-Style Placement Preparation",
            subtopic="Work Simulation Triage",
            difficulty="Intermediate",
            options=_opts(
                "Use blameless Five Whys analysis to trace root causes down to missing systemic guardrails",
                "Assign concrete preventative action items with explicit owners and target dates",
                "Document exact customer impact and detection-to-mitigation timeline objectively",
                "Issue a formal reprimand naming the junior on-call engineer as the sole root cause",
            ),
            correct_answers=["a", "b", "c"],
            explanation=(
                "Step 1: COEs focus on systemic improvement via 5 Whys (a), accountable "
                "engineering action items (b), and factual customer-impact timelines (c). "
                "Step 2: Blaming an individual (d) masks process gaps and chills incident honesty."
            ),
            negative_marks=neg,
            tags=base_tags + ["work-simulation", "coe"],
        ),
        _q(
            question_text=(
                "Three days before launch, an upstream dependency warns that their new API "
                "endpoint might miss your reliability SLA. Which actions should you take right "
                "away? (Select all that apply.)"
            ),
            question_type="multiple_select",
            category="Company-Style Placement Preparation",
            subtopic="Work Simulation Triage",
            difficulty="Intermediate",
            options=_opts(
                "Sync immediately with the dependency owner to clarify concrete fallback or rate-limit bounds",
                "Evaluate graceful degradation options such as cached responses or a circuit breaker",
                "Escalate transparently with quantified launch options and trade-offs rather than waiting until launch morning",
                "Stay silent and hope the upstream latency stabilizes on its own",
            ),
            correct_answers=["a", "b", "c"],
            explanation=(
                "Step 1: Early technical coordination (a), defensive resilience like caching or "
                "circuit breakers (b), and option-backed escalation (c) protect the launch. "
                "Step 2: Passive silence (d) turns a manageable risk into a launch outage."
            ),
            negative_marks=neg,
            tags=base_tags + ["work-simulation", "risk-management"],
        ),
        _q(
            question_text=(
                "A newly launched marketing banner shows a 4% conversion lift on your analytics "
                "dashboard, yet the authoritative backend order database reports flat completed "
                "revenue. What should you do before announcing success?"
            ),
            question_type="single_choice",
            category="Company-Style Placement Preparation",
            subtopic="Work Simulation Triage",
            difficulty="Intermediate",
            options=_opts(
                "Present only the 4% dashboard screenshot to leadership immediately",
                "Dive Deep by auditing event instrumentation, bot traffic filtering, and order reconciliation to explain the discrepancy first",
                "Delete the backend order query from the report",
                "Assume the backend database lost 4% of committed transactions without checking",
            ),
            correct_answers=["b"],
            explanation=(
                "Step 1: When high-level metrics disagree with authoritative transactional data, "
                "leaders Dive Deep and stay skeptical of anecdotes or dashboards. "
                "Step 2: Verifying telemetry accuracy prevents celebrating a broken metric."
            ),
            negative_marks=neg,
            tags=base_tags + ["work-simulation", "dive-deep"],
        ),
        _q(
            question_text=(
                "In Amazon's decision-making framework, reversible low-cost decisions that "
                "small teams should execute quickly without heavy committee approval are known "
                "as what type of door? (Enter 1-3 words, e.g., Two-way door.)"
            ),
            question_type="short_answer",
            category="Company-Style Placement Preparation",
            subtopic="Work Simulation Triage",
            difficulty="Intermediate",
            options=[],
            correct_answers=[
                "two-way",
                "two way",
                "two-way door",
                "two way door",
                "type 2",
                "type-2",
                "type 2 door",
            ],
            explanation=(
                "Step 1: Amazon distinguishes Type 1 (one-way door) decisions, which are "
                "nearly irreversible and demand deliberate scrutiny, from Type 2 (two-way door) "
                "decisions, which are easily reversible and favor rapid iteration."
            ),
            negative_marks=neg,
            tags=base_tags + ["work-simulation", "decision-making"],
        ),
        # --- Subtopic B: Amazon 16 Leadership Principles (15 Qs: 10 SC, 4 MS, 1 SA) ---
        _q(
            question_text=(
                "Which workflow best exemplifies Amazon's 'Customer Obsession' Leadership "
                "Principle when planning a new developer tool?"
            ),
            question_type="single_choice",
            category="Company-Style Placement Preparation",
            subtopic="Amazon 16 Leadership Principles",
            difficulty="Intermediate",
            options=_opts(
                "Copying a competitor's exact UI layout without talking to users",
                "Starting from real customer pain points (Working Backwards via PR/FAQ) and designing technology around their unmet needs",
                "Building around whichever database is easiest for the engineering team to operate",
                "Optimizing exclusively for internal quarterly headcount metrics",
            ),
            correct_answers=["b"],
            explanation=(
                "Step 1: Customer Obsession means leaders start with the customer and work "
                "backwards rather than obsessing over competitors or internal convenience. "
                "Step 2: Working Backwards anchors every architectural trade-off in user value."
            ),
            negative_marks=neg,
            tags=base_tags + ["leadership-principles", "customer-obsession"],
        ),
        _q(
            question_text=(
                "While integrating with an adjacent team's shared authentication library, you "
                "discover a null-pointer bug breaking staging builds for multiple teams. Which "
                "action demonstrates 'Ownership'?"
            ),
            question_type="single_choice",
            category="Company-Style Placement Preparation",
            subtopic="Amazon 16 Leadership Principles",
            difficulty="Intermediate",
            options=_opts(
                "Ignore it and declare 'that is not my team's codebase'",
                "Investigate the root cause, submit a clean fix + unit test (or minimal workaround), and alert the owning team",
                "Hardcode mock responses locally and leave staging broken for everyone else",
                "Wait two weeks until the other team notices on their own",
            ),
            correct_answers=["b"],
            explanation=(
                "Step 1: Ownership means acting on behalf of the entire company rather than "
                "hiding behind org boundaries ('that's not my job'). Step 2: Fixing or isolating "
                "the defect and coordinating with the owning team protects all customers."
            ),
            negative_marks=neg,
            tags=base_tags + ["leadership-principles", "ownership"],
        ),
        _q(
            question_text=(
                "Your team spends four hours every release running a fragile 14-step manual "
                "deployment checklist. Which action best reflects 'Invent and Simplify'?"
            ),
            question_type="single_choice",
            category="Company-Style Placement Preparation",
            subtopic="Amazon 16 Leadership Principles",
            difficulty="Intermediate",
            options=_opts(
                "Add six more manual sign-off steps to the document",
                "Eliminate manual steps by building an automated, idempotent CI/CD pipeline with pre-flight verification",
                "Keep the manual checklist forever because senior engineers are used to it",
                "Deploy only once a year to avoid running the checklist",
            ),
            correct_answers=["b"],
            explanation=(
                "Step 1: Invent and Simplify pushes teams to eliminate unnecessary complexity "
                "and look for simpler, scalable solutions. Step 2: Automating an idempotent "
                "pipeline removes human toil and deployment errors permanently."
            ),
            negative_marks=neg,
            tags=base_tags + ["leadership-principles", "invent-and-simplify"],
        ),
        _q(
            question_text=(
                "Which behaviors reflect Amazon's 'Are Right, A Lot' Leadership Principle "
                "when making critical technical decisions? (Select all that apply.)"
            ),
            question_type="multiple_select",
            category="Company-Style Placement Preparation",
            subtopic="Amazon 16 Leadership Principles",
            difficulty="Intermediate",
            options=_opts(
                "Actively seeking disconfirming evidence and diverse viewpoints that challenge your initial hypothesis",
                "Changing your architecture promptly when benchmark data disproves your assumptions",
                "Combining strong judgment with empirical prototypes before committing to a one-way door",
                "Refusing to reconsider a flawed design simply because you authored the first draft",
            ),
            correct_answers=["a", "b", "c"],
            explanation=(
                "Step 1: Leaders who are right a lot seek diverse perspectives (a), update "
                "beliefs on new evidence (b), and validate assumptions early (c). "
                "Step 2: Defending a disproven idea out of ego (d) directly violates the principle."
            ),
            negative_marks=neg,
            tags=base_tags + ["leadership-principles", "are-right-a-lot"],
        ),
        _q(
            question_text=(
                "A newly hired SDE-1 struggles to debug an unfamiliar async memory leak. Which "
                "response best combines 'Hire and Develop the Best' with 'Learn and Be Curious'?"
            ),
            question_type="single_choice",
            category="Company-Style Placement Preparation",
            subtopic="Amazon 16 Leadership Principles",
            difficulty="Intermediate",
            options=_opts(
                "Quietly fix the bug yourself at midnight without telling the SDE-1 how",
                "Pair with the SDE-1 to walk through heap-profiling tools, guide them to isolate the root cause, and share resources for future mastery",
                "Reassign all debugging tickets away from junior engineers permanently",
                "Tell them to figure it out completely alone with zero pointers",
            ),
            correct_answers=["b"],
            explanation=(
                "Step 1: Coaching teammates through diagnostic methodology multiplies long-term "
                "team capability. Step 2: Guided pairing builds curiosity and independence far "
                "better than silently fixing it or leaving them stranded."
            ),
            negative_marks=neg,
            tags=base_tags + ["leadership-principles", "develop-the-best"],
        ),
        _q(
            question_text=(
                "Each regional warehouse currently maintains its own ad-hoc CSV sync script, "
                "causing constant schema drift. Which proposal demonstrates 'Think Big'?"
            ),
            question_type="single_choice",
            category="Company-Style Placement Preparation",
            subtopic="Amazon 16 Leadership Principles",
            difficulty="Intermediate",
            options=_opts(
                "Copy-paste one more regional CSV script for the next warehouse launch",
                "Design a unified, schema-validated event-driven inventory platform serving all current and future regions seamlessly",
                "Limit expansion to warehouses that already use the oldest CSV script",
                "Ask warehouse managers to email spreadsheets daily instead",
            ),
            correct_answers=["b"],
            explanation=(
                "Step 1: Thinking small patches symptoms locally with brittle scripts. "
                "Step 2: Think Big creates a bold, scalable platform vision that unlocks "
                "global consistency and future regional growth."
            ),
            negative_marks=neg,
            tags=base_tags + ["leadership-principles", "think-big"],
        ),
        _q(
            question_text=(
                "Cloud compute costs on your team's notification service doubled without a "
                "matching traffic spike. Which engineering response demonstrates 'Frugality'?"
            ),
            question_type="single_choice",
            category="Company-Style Placement Preparation",
            subtopic="Amazon 16 Leadership Principles",
            difficulty="Intermediate",
            options=_opts(
                "Request double the budget immediately without profiling resource usage",
                "Profile worker utilization, introduce message batching and smarter caching/TTL, and right-size instances to do more with less",
                "Disable monitoring metrics to reduce log ingestion bills",
                "Provision 10x larger instances just in case traffic grows next year",
            ),
            correct_answers=["b"],
            explanation=(
                "Step 1: Frugality means accomplishing more with less—constraints breed "
                "resourcefulness and efficiency. Step 2: Profiling waste, batching payloads, "
                "and right-sizing capacity cuts cost while preserving or improving performance."
            ),
            negative_marks=neg,
            tags=base_tags + ["leadership-principles", "frugality"],
        ),
        _q(
            question_text=(
                "Which behaviors build credibility under Amazon's 'Earn Trust' Leadership "
                "Principle? (Select all that apply.)"
            ),
            question_type="multiple_select",
            category="Company-Style Placement Preparation",
            subtopic="Amazon 16 Leadership Principles",
            difficulty="Intermediate",
            options=_opts(
                "Admitting mistakes or schedule slips early and vocally, paired with a concrete mitigation plan",
                "Listening attentively to peers' concerns and treating everyone respectfully",
                "Benchmarking your team's claims honestly against objective metrics rather than cherry-picking numbers",
                "Hiding bad news until the launch date hoping nobody checks the dashboard",
            ),
            correct_answers=["a", "b", "c"],
            explanation=(
                "Step 1: Earn Trust requires transparent communication when things go wrong (a), "
                "respectful listening (b), and candid self-criticism backed by honest data (c). "
                "Step 2: Concealing risks (d) destroys cross-team trust."
            ),
            negative_marks=neg,
            tags=base_tags + ["leadership-principles", "earn-trust"],
        ),
        _q(
            question_text=(
                "You present benchmark evidence favoring PostgreSQL over a document store, "
                "but after thorough debate the tech lead and team decide to adopt the document "
                "store. How does 'Have Backbone; Disagree and Commit' guide your next step?"
            ),
            question_type="single_choice",
            category="Company-Style Placement Preparation",
            subtopic="Amazon 16 Leadership Principles",
            difficulty="Intermediate",
            options=_opts(
                "Slow down your deliverables passively so the chosen database fails and proves you right",
                "Once the decision is finalized, commit wholly to making the chosen architecture succeed and execute with full energy",
                "Keep reopening the exact same database debate in every daily standup",
                "Build a secret shadow PostgreSQL cluster on the side",
            ),
            correct_answers=["b"],
            explanation=(
                "Step 1: Having backbone means respectfully challenging decisions with data "
                "while the decision is open. Step 2: Once decided, 'Disagree and Commit' "
                "requires full, wholehearted alignment—never passive resistance."
            ),
            negative_marks=neg,
            tags=base_tags + ["leadership-principles", "disagree-and-commit"],
        ),
        _q(
            question_text=(
                "Four days before a committed customer launch, an external shipping partner "
                "deprecates a non-essential tracking webhook. How do you uphold 'Deliver Results'?"
            ),
            question_type="single_choice",
            category="Company-Style Placement Preparation",
            subtopic="Amazon 16 Leadership Principles",
            difficulty="Intermediate",
            options=_opts(
                "Delay the entire launch by a month without exploring alternatives",
                "Rise to the challenge by switching to polling fallback / scoping out the non-critical polish so the core customer launch ships on time with high quality",
                "Ship broken webhook calls that throw unhandled 500 errors to users",
                "Blame the external partner in an email and stop work",
            ),
            correct_answers=["b"],
            explanation=(
                "Step 1: Deliver Results means focusing on key inputs and overcoming unexpected "
                "setbacks without sacrificing quality. Step 2: Implementing a clean fallback and "
                "protecting the core customer promise hits the committed milestone reliably."
            ),
            negative_marks=neg,
            tags=base_tags + ["leadership-principles", "deliver-results"],
        ),
        _q(
            question_text=(
                "Your team's on-call rotation suffers 40 noisy, non-actionable alerts every "
                "night, leading to engineer burnout. Which action aligns with 'Strive to be "
                "Earth's Best Employer'?"
            ),
            question_type="single_choice",
            category="Company-Style Placement Preparation",
            subtopic="Amazon 16 Leadership Principles",
            difficulty="Intermediate",
            options=_opts(
                "Tell engineers that sleepless nights are simply normal for software roles",
                "Prioritize engineering work to eliminate false alarms, automate self-healing remediation, and build a sustainable, healthy on-call rotation",
                "Rotate junior engineers into 100% of night shifts to shield seniors",
                "Delete all production alarms completely",
            ),
            correct_answers=["b"],
            explanation=(
                "Step 1: Creating a safer, healthier, more productive work environment requires "
                "fixing chronic operational toil rather than normalizing burnout. "
                "Step 2: Eliminating noisy pages and automating recovery helps both engineers and uptime."
            ),
            negative_marks=neg,
            tags=base_tags + ["leadership-principles", "best-employer"],
        ),
        _q(
            question_text=(
                "A logistics optimization algorithm saves 2% fuel, but a side effect causes "
                "excessive single-use plastic packaging unless box-fit constraints are added. "
                "Which Principle specifically demands factoring in broader environmental and "
                "societal impact?"
            ),
            question_type="single_choice",
            category="Company-Style Placement Preparation",
            subtopic="Amazon 16 Leadership Principles",
            difficulty="Intermediate",
            options=_opts(
                "Success and Scale Bring Broad Responsibility",
                "Frugality only",
                "Bias for Action only",
                "Invent and Simplify only",
            ),
            correct_answers=["a"],
            explanation=(
                "Step 1: 'Success and Scale Bring Broad Responsibility' recognizes that large "
                "platforms have magnified impacts on communities and the planet. "
                "Step 2: Designing sustainability and safety safeguards into algorithms directly "
                "reflects leaving the world better than we found it."
            ),
            negative_marks=neg,
            tags=base_tags + ["leadership-principles", "broad-responsibility"],
        ),
        _q(
            question_text=(
                "In which situations must 'Bias for Action' be carefully balanced with "
                "'Dive Deep' before executing a change? (Select all that apply.)"
            ),
            question_type="multiple_select",
            category="Company-Style Placement Preparation",
            subtopic="Amazon 16 Leadership Principles",
            difficulty="Intermediate",
            options=_opts(
                "Irreversible database schema migrations affecting billions of historical customer records",
                "Authentication or authorization policy changes exposing sensitive PII endpoints",
                "Payment ledger rounding and tax settlement logic changes",
                "Renaming a local private helper variable inside an isolated unit test",
            ),
            correct_answers=["a", "b", "c"],
            explanation=(
                "Step 1: Irreversible data migrations (a), security boundaries (b), and "
                "financial billing logic (c) are high-impact/one-way-door domains where rushing "
                "without deep analysis creates severe risk. Step 2: A local test variable "
                "rename (d) is trivially reversible."
            ),
            negative_marks=neg,
            tags=base_tags + ["leadership-principles", "bias-for-action"],
        ),
        _q(
            question_text=(
                "Which software engineering habits consistently demonstrate 'Insist on the "
                "Highest Standards'? (Select all that apply.)"
            ),
            question_type="multiple_select",
            category="Company-Style Placement Preparation",
            subtopic="Amazon 16 Leadership Principles",
            difficulty="Intermediate",
            options=_opts(
                "Refusing to suppress or ignore flaky integration tests and instead fixing the underlying race condition",
                "Refactoring brittle error handling and adding clear observability metrics before release",
                "Writing clear operational runbooks so any on-call engineer can diagnose failures cleanly",
                "Shipping known security bugs as long as the happy-path demo passes",
            ),
            correct_answers=["a", "b", "c"],
            explanation=(
                "Step 1: Fixing root causes of flaky tests (a), hardening error paths (b), and "
                "writing clear runbooks (c) continuously raise the bar so defects do not travel "
                "downstream. Step 2: Shipping known defects (d) lowers standards."
            ),
            negative_marks=neg,
            tags=base_tags + ["leadership-principles", "highest-standards"],
        ),
        _q(
            question_text=(
                "Which two-word Amazon Leadership Principle states that leaders 'start with "
                "the customer and work backwards' and 'work vigorously to earn and keep "
                "customer trust'? (Enter the two-word principle name.)"
            ),
            question_type="short_answer",
            category="Company-Style Placement Preparation",
            subtopic="Amazon 16 Leadership Principles",
            difficulty="Intermediate",
            options=[],
            correct_answers=["Customer Obsession", "customer obsession"],
            explanation=(
                "Step 1: Customer Obsession is Amazon's foundational Leadership Principle, "
                "explicitly anchored on starting with the customer, working backwards, and "
                "continuously earning customer trust."
            ),
            negative_marks=neg,
            tags=base_tags + ["leadership-principles", "customer-obsession"],
        ),
    ]


def _amazon_round_4_questions() -> list[dict]:
    """Amazon Round 4: Core CS Fundamentals — OOPs, OS, DBMS & Networks (20 Qs: 9 SC, 4 MS, 4 CO, 3 SA)."""
    neg = 0.25
    base_tags = ["amazon", "amazon-test-suit", "round-4"]
    return [
        # --- Subtopic A: OOPs & Virtual Dispatch (5 Qs: 2 SC, 1 MS, 2 CO) ---
        _q(
            question_text=(
                "What space-separated output sequence is printed by this C++ program "
                "demonstrating constructor, virtual override, and virtual destructor order?"
            ),
            question_type="code_output",
            category="Coding and Output Prediction",
            subtopic="OOPs & Virtual Dispatch",
            difficulty="Intermediate",
            options=_opts(
                "B+ D+ Dr D- B-",
                "B+ D+ Br D- B-",
                "D+ B+ Dr B- D-",
                "B+ D+ Dr B-",
            ),
            correct_answers=["a"],
            explanation=(
                "Step 1: Constructing Derived invokes Base() first (B+) then Derived() (D+). "
                "Step 2: p->run() dispatches dynamically via vptr to Derived::run() (Dr). "
                "Step 3: Because ~Base() is virtual, delete p calls ~Derived() (D-) then "
                "~Base() (B-). Output: B+ D+ Dr D- B-."
            ),
            code_snippet=(
                "#include <iostream>\n"
                "using namespace std;\n"
                "struct Base {\n"
                "    Base() { cout << \"B+ \"; }\n"
                "    virtual void run() { cout << \"Br \"; }\n"
                "    virtual ~Base() { cout << \"B-\"; }\n"
                "};\n"
                "struct Derived : Base {\n"
                "    Derived() { cout << \"D+ \"; }\n"
                "    void run() override { cout << \"Dr \"; }\n"
                "    ~Derived() override { cout << \"D- \"; }\n"
                "};\n"
                "int main() {\n"
                "    Base* p = new Derived();\n"
                "    p->run();\n"
                "    delete p;\n"
                "    return 0;\n"
                "}"
            ),
            language="cpp",
            negative_marks=neg,
            tags=base_tags + ["cpp", "oop"],
        ),
        _q(
            question_text=(
                "In Java, instance methods use dynamic dispatch while static methods use "
                "compile-time hiding based on reference type. What space-separated output is "
                "printed by this Java snippet?"
            ),
            question_type="code_output",
            category="Coding and Output Prediction",
            subtopic="OOPs & Virtual Dispatch",
            difficulty="Intermediate",
            options=_opts(
                "Child Parent",
                "Child Child",
                "Parent Parent",
                "Parent Child",
            ),
            correct_answers=["a"],
            explanation=(
                "Step 1: ref has declared type Parent and runtime object Child. "
                "Step 2: ref.inst() is an instance method resolved dynamically on Child, "
                "printing Child. Step 3: ref.stat() is static and resolved at compile time on "
                "declared type Parent, printing Parent. Output: Child Parent."
            ),
            code_snippet=(
                "class Parent {\n"
                "    String inst() { return \"Parent\"; }\n"
                "    static String stat() { return \"Parent\"; }\n"
                "}\n"
                "class Child extends Parent {\n"
                "    @Override String inst() { return \"Child\"; }\n"
                "    static String stat() { return \"Child\"; }\n"
                "}\n"
                "public class Main {\n"
                "    public static void main(String[] args) {\n"
                "        Parent ref = new Child();\n"
                "        System.out.print(ref.inst() + \" \" + ref.stat());\n"
                "    }\n"
                "}"
            ),
            language="java",
            negative_marks=neg,
            tags=base_tags + ["java", "oop"],
        ),
        _q(
            question_text=(
                "Why is runtime polymorphism (virtual method dispatch) in C++ and Java "
                "implemented via a vtable / method table rather than resolving every call "
                "purely at compile time?"
            ),
            question_type="single_choice",
            category="Computer Science Fundamentals",
            subtopic="OOPs & Virtual Dispatch",
            difficulty="Intermediate",
            options=_opts(
                "Because the exact concrete subclass pointed to by a base reference may only be known at runtime",
                "Because compilers cannot parse class inheritance hierarchies",
                "Because static methods require dynamic heap lookup",
                "Because constructors are always virtual in C++",
            ),
            correct_answers=["a"],
            explanation=(
                "Step 1: A function taking Base* or Parent reference can receive different "
                "subclasses depending on runtime inputs or plugin loading. Step 2: Each object "
                "carries a pointer to its concrete class's vtable so virtual calls dispatch in "
                "O(1) indirection to the actual runtime override."
            ),
            negative_marks=neg,
            tags=base_tags + ["oop", "polymorphism"],
        ),
        _q(
            question_text=(
                "Comparing Abstract Classes and Interfaces in modern Java OOP, which "
                "statements are accurate? (Select all that apply.)"
            ),
            question_type="multiple_select",
            category="Computer Science Fundamentals",
            subtopic="OOPs & Virtual Dispatch",
            difficulty="Intermediate",
            options=_opts(
                "A class can implement multiple interfaces, whereas in Java it can extend at most one abstract or concrete class",
                "Abstract classes can declare constructors and mutable instance fields, while interface fields are implicitly public static final",
                "Interfaces define behavioral contracts that unrelated classes across different hierarchies can implement",
                "Abstract classes cannot contain any concrete (non-abstract) methods",
            ),
            correct_answers=["a", "b", "c"],
            explanation=(
                "Step 1: Java supports multiple interface implementation (a) for cross-cutting "
                "contracts (c). Step 2: Abstract classes hold shared state and constructors (b) "
                "and CAN include concrete template methods—making (d) false."
            ),
            negative_marks=neg,
            tags=base_tags + ["oop", "java"],
        ),
        _q(
            question_text=(
                "In C++, what does Object Slicing cause when a Derived object containing extra "
                "fields and overridden virtual methods is passed BY VALUE to a function taking "
                "a Base parameter?"
            ),
            question_type="single_choice",
            category="Computer Science Fundamentals",
            subtopic="OOPs & Virtual Dispatch",
            difficulty="Intermediate",
            options=_opts(
                "The Derived fields are copied into Base's extra hidden buffer automatically",
                "Only the Base subobject is copy-constructed into the parameter, discarding Derived's extra members and resetting vptr to Base",
                "The C++ compiler automatically converts pass-by-value into a smart pointer",
                "The program throws std::bad_cast at runtime",
            ),
            correct_answers=["b"],
            explanation=(
                "Step 1: A by-value parameter Base obj allocates exact sizeof(Base) stack space "
                "and invokes Base's copy constructor. Step 2: Derived-specific members are "
                "truncated ('sliced off') and polymorphic calls on obj invoke Base methods. "
                "Step 3: Passing by const Base& or Base* preserves polymorphism."
            ),
            negative_marks=neg,
            tags=base_tags + ["cpp", "oop"],
        ),
        # --- Subtopic B: Operating Systems (5 Qs: 3 SC, 1 MS, 1 SA) ---
        _q(
            question_text=(
                "What is the fundamental semantic difference between a Mutex and a Binary "
                "Semaphore in Operating Systems?"
            ),
            question_type="single_choice",
            category="Computer Science Fundamentals",
            subtopic="Operating Systems",
            difficulty="Intermediate",
            options=_opts(
                "A mutex enforces thread ownership (only the thread that acquired it should release it), whereas a semaphore is a signaling counter any thread or ISR can signal",
                "A semaphore supports priority inheritance while a mutex never can",
                "A mutex allows up to 10 threads inside a critical section simultaneously",
                "A semaphore cannot synchronize producer-consumer queues",
            ),
            correct_answers=["a"],
            explanation=(
                "Step 1: Mutexes implement locking with strict ownership (enabling priority "
                "inheritance and preventing accidental unlock by unrelated threads). "
                "Step 2: Semaphores are generalized synchronization counters used for signaling "
                "between producers and consumers without ownership."
            ),
            negative_marks=neg,
            tags=base_tags + ["os", "concurrency"],
        ),
        _q(
            question_text=(
                "Which page replacement algorithm can exhibit Belady's Anomaly—suffering MORE "
                "page faults when allocated MORE physical memory frames?"
            ),
            question_type="single_choice",
            category="Computer Science Fundamentals",
            subtopic="Operating Systems",
            difficulty="Intermediate",
            options=_opts(
                "Least Recently Used (LRU)",
                "Optimal (Belady's MIN)",
                "First-In, First-Out (FIFO)",
                "Least Frequently Used with stack property",
            ),
            correct_answers=["c"],
            explanation=(
                "Step 1: Stack algorithms like LRU and Optimal satisfy the inclusion property: "
                "the pages in k frames are always a subset of the pages in k + 1 frames. "
                "Step 2: FIFO violates the inclusion property, so certain reference strings "
                "actually trigger more faults with 4 frames than with 3 frames."
            ),
            negative_marks=neg,
            tags=base_tags + ["os", "virtual-memory"],
        ),
        _q(
            question_text=(
                "Which four Coffman conditions must ALL hold simultaneously for a resource "
                "deadlock to occur in an Operating System? (Select all that apply.)"
            ),
            question_type="multiple_select",
            category="Computer Science Fundamentals",
            subtopic="Operating Systems",
            difficulty="Intermediate",
            options=_opts(
                "Mutual Exclusion (at least one resource is held in non-shareable mode)",
                "Hold and Wait (a process holds at least one resource while waiting for additional ones)",
                "No Preemption (resources cannot be forcibly taken away before voluntary release)",
                "Circular Wait (a closed chain of processes each waits for a resource held by the next)",
            ),
            correct_answers=["a", "b", "c", "d"],
            explanation=(
                "Step 1: Coffman's theorem proves deadlock occurs only when Mutual Exclusion "
                "(a), Hold and Wait (b), No Preemption (c), and Circular Wait (d) all hold "
                "together. Breaking any single one prevents deadlock."
            ),
            negative_marks=neg,
            tags=base_tags + ["os", "deadlock"],
        ),
        _q(
            question_text=(
                "Given the page reference string [1, 2, 3, 4, 1, 2, 5, 1, 2, 3] and 3 "
                "initially empty physical memory frames using Least Recently Used (LRU) "
                "replacement, how many total page faults occur? (Enter a single integer.)"
            ),
            question_type="short_answer",
            category="Computer Science Fundamentals",
            subtopic="Operating Systems",
            difficulty="Intermediate",
            options=[],
            correct_answers=["8", "8 faults", "8 page faults"],
            explanation=(
                "Step 1: 1(F), 2(F), 3(F) fill frames [1,2,3] -> 3 faults. Step 2: 4 evicts 1 "
                "-> [2,3,4] (F4); 1 evicts 2 -> [3,4,1] (F5); 2 evicts 3 -> [4,1,2] (F6); "
                "5 evicts 4 -> [1,2,5] (F7). Step 3: 1(Hit -> [2,5,1]), 2(Hit -> [5,1,2]), "
                "3 evicts 5 -> [1,2,3] (F8). Total = 8 page faults."
            ),
            negative_marks=neg,
            tags=base_tags + ["os", "paging"],
        ),
        _q(
            question_text=(
                "What causes Thrashing in a virtual-memory operating system, and what is the "
                "most effective direct remedy?"
            ),
            question_type="single_choice",
            category="Computer Science Fundamentals",
            subtopic="Operating Systems",
            difficulty="Intermediate",
            options=_opts(
                "CPU clock speed exceeds L1 cache speed; fix by disabling virtual memory",
                "Combined working sets of runnable processes exceed physical RAM, causing constant page swapping and near-zero CPU progress; fix by reducing degree of multiprogramming / suspending processes",
                "Too many idle processes sleep on disk; fix by spawning more threads",
                "Page table entries are too small; fix by lowering page size to 64 bytes",
            ),
            correct_answers=["b"],
            explanation=(
                "Step 1: When active working sets exceed RAM, every process constantly steals "
                "frames from others, spending almost all wall time on disk paging I/O. "
                "Step 2: Swapping out a subset of runnable processes (working-set admission "
                "control) lets remaining processes fit cleanly in RAM."
            ),
            negative_marks=neg,
            tags=base_tags + ["os", "virtual-memory"],
        ),
        # --- Subtopic C: DBMS & SQL (5 Qs: 1 SC, 1 MS, 2 CO, 1 SA) ---
        _q(
            question_text=(
                "What comma-separated sequence of DENSE_RANK values is returned by this "
                "SQLite query ordering four warehouse scores descending?"
            ),
            question_type="code_output",
            category="Database and SQL",
            subtopic="DBMS & SQL",
            difficulty="Intermediate",
            options=_opts("1, 1, 2, 3", "1, 1, 3, 4", "1, 2, 3, 4", "1, 1, 2, 2"),
            correct_answers=["a"],
            explanation=(
                "Step 1: Ordered scores are 90, 90, 80, 70. Step 2: The two 90s share rank 1; "
                "DENSE_RANK does not skip numbers after ties, so 80 receives rank 2 and 70 "
                "receives rank 3 -> 1, 1, 2, 3."
            ),
            code_snippet=(
                "CREATE TABLE scores (id INT, pts INT);\n"
                "INSERT INTO scores VALUES (1, 90), (2, 80), (3, 90), (4, 70);\n"
                "SELECT DENSE_RANK() OVER (ORDER BY pts DESC)\n"
                "FROM scores ORDER BY pts DESC, id ASC;"
            ),
            language="sql",
            negative_marks=neg,
            tags=base_tags + ["sql", "window-functions"],
        ),
        _q(
            question_text=(
                "What single scalar integer is returned by this SQLite LEFT JOIN query that "
                "places the right-table predicate inside the WHERE clause?"
            ),
            question_type="code_output",
            category="Database and SQL",
            subtopic="DBMS & SQL",
            difficulty="Intermediate",
            options=_opts("1", "2", "3", "0"),
            correct_answers=["a"],
            explanation=(
                "Step 1: LEFT JOIN initially keeps customers 1 (SHIPPED), 2 (PENDING), and 3 "
                "(NULL). Step 2: Applying WHERE s.status = 'SHIPPED' afterward filters out both "
                "PENDING and NULL rows, effectively converting the LEFT JOIN into an INNER JOIN. "
                "Step 3: COUNT(*) returns 1."
            ),
            code_snippet=(
                "CREATE TABLE customers (id INT);\n"
                "CREATE TABLE shipments (id INT, cust_id INT, status TEXT);\n"
                "INSERT INTO customers VALUES (1), (2), (3);\n"
                "INSERT INTO shipments VALUES (10, 1, 'SHIPPED'), (11, 2, 'PENDING');\n"
                "SELECT COUNT(*) FROM customers c LEFT JOIN shipments s\n"
                "ON c.id = s.cust_id WHERE s.status = 'SHIPPED';"
            ),
            language="sql",
            negative_marks=neg,
            tags=base_tags + ["sql", "joins"],
        ),
        _q(
            question_text=(
                "Why do relational databases like PostgreSQL and MySQL InnoDB use B+ Trees "
                "rather than plain Hash Indexes for primary storage and general indexing?"
            ),
            question_type="single_choice",
            category="Database and SQL",
            subtopic="DBMS & SQL",
            difficulty="Intermediate",
            options=_opts(
                "B+ Trees have high fanout keeping tree height shallow (3-4 disk pages for millions of rows) and linked leaf nodes for fast range scans and sorted ORDER BY",
                "Hash indexes cannot answer equality queries WHERE id = 5 in O(1)",
                "B+ Trees store every row duplicated at every internal node",
                "Hash indexes always support BETWEEN and LIKE 'abc%' range scans efficiently",
            ),
            correct_answers=["a"],
            explanation=(
                "Step 1: Storing only keys and child pointers in internal nodes gives B+ Trees "
                "very high branching factor and minimal page I/Os. Step 2: Doubly linked leaf "
                "pages enable fast sequential range scans (BETWEEN, >, ORDER BY), which hash "
                "indexes cannot accelerate."
            ),
            negative_marks=neg,
            tags=base_tags + ["dbms", "b-plus-tree"],
        ),
        _q(
            question_text=(
                "Under standard SQL-92 isolation levels and MVCC Snapshot Isolation, which "
                "statements are true? (Select all that apply.)"
            ),
            question_type="multiple_select",
            category="Database and SQL",
            subtopic="DBMS & SQL",
            difficulty="Intermediate",
            options=_opts(
                "Dirty Reads occur when a transaction reads uncommitted changes from another transaction that later rolls back",
                "Read Committed prevents Dirty Reads but still allows Non-Repeatable Reads within the same transaction",
                "Under SQL-92, Repeatable Read prevents Non-Repeatable Reads on already-read rows, though Phantom Reads from newly inserted rows can still occur unless gap locks or MVCC snapshots prevent them",
                "Serializable is the weakest isolation level and permits Dirty Reads by default",
            ),
            correct_answers=["a", "b", "c"],
            explanation=(
                "Step 1: Dirty Reads read uncommitted data (a), prevented starting at Read "
                "Committed (b). Step 2: SQL-92 Repeatable Read prevents row-value drift on "
                "re-reads while Phantom Reads require Serializable/MVCC range locks (c). "
                "Serializable is the strongest level, making (d) false."
            ),
            negative_marks=neg,
            tags=base_tags + ["dbms", "transactions"],
        ),
        _q(
            question_text=(
                "In SQL, which two-word JOIN clause returns every row from the left table "
                "along with matching rows from the right table, filling unmatched right "
                "columns with NULL? (Enter the SQL join keyword, e.g., INNER JOIN.)"
            ),
            question_type="short_answer",
            category="Database and SQL",
            subtopic="DBMS & SQL",
            difficulty="Intermediate",
            options=[],
            correct_answers=["LEFT JOIN", "LEFT OUTER JOIN"],
            explanation=(
                "Step 1: LEFT JOIN (synonym LEFT OUTER JOIN) preserves all rows of the left "
                "table regardless of whether a matching row exists in the right table, "
                "populating unmatched right attributes with NULL."
            ),
            negative_marks=neg,
            tags=base_tags + ["sql", "joins"],
        ),
        # --- Subtopic D: Computer Networks (5 Qs: 3 SC, 1 MS, 1 SA) ---
        _q(
            question_text=(
                "Why does TCP require a 3-way handshake (SYN, SYN-ACK, ACK) rather than a "
                "2-way handshake to establish a reliable bidirectional connection?"
            ),
            question_type="single_choice",
            category="Computer Science Fundamentals",
            subtopic="Computer Networks",
            difficulty="Intermediate",
            options=_opts(
                "To exchange SSL/TLS certificates inside the TCP header",
                "So both client and server synchronize and acknowledge each other's initial sequence numbers, preventing delayed duplicate SYNs from opening stale half-open connections",
                "Because IPv4 headers require three packets to discover the MAC address",
                "To compress the HTTP payload before transmission",
            ),
            correct_answers=["b"],
            explanation=(
                "Step 1: Both sides must prove they can send AND receive and agree on initial "
                "sequence numbers (ISNs). Step 2: The 3rd ACK lets the client reject a stale "
                "delayed SYN-ACK with RST rather than letting the server allocate resources "
                "on an orphan connection."
            ),
            negative_marks=neg,
            tags=base_tags + ["networking", "tcp"],
        ),
        _q(
            question_text=(
                "During an HTTPS (TLS) handshake, why do client and server use asymmetric "
                "cryptography initially and then switch to symmetric encryption for application data?"
            ),
            question_type="single_choice",
            category="Computer Science Fundamentals",
            subtopic="Computer Networks",
            difficulty="Intermediate",
            options=_opts(
                "Asymmetric crypto authenticates the server and negotiates a shared secret safely over an untrusted network, while symmetric crypto (AES/ChaCha20) encrypts bulk traffic orders of magnitude faster",
                "Symmetric cryptography cannot encrypt HTTP headers",
                "Asymmetric cryptography requires zero CPU cycles",
                "Browsers only support RSA for bulk video streaming",
            ),
            correct_answers=["a"],
            explanation=(
                "Step 1: Asymmetric PKI/ECDHE solves authentication and key agreement without "
                "a pre-shared secret. Step 2: Symmetric AEAD ciphers like AES-GCM run at "
                "gigabits per second with hardware acceleration, avoiding public-key overhead "
                "on every packet."
            ),
            negative_marks=neg,
            tags=base_tags + ["networking", "tls", "security"],
        ),
        _q(
            question_text=(
                "Why is UDP often chosen over TCP for low-latency live audio/video calls or "
                "real-time game state updates?"
            ),
            question_type="single_choice",
            category="Computer Science Fundamentals",
            subtopic="Computer Networks",
            difficulty="Intermediate",
            options=_opts(
                "UDP avoids connection setup delays and TCP's head-of-line blocking where one lost packet stalls delivery of newer real-time frames",
                "UDP guarantees 100% in-order delivery without retransmissions",
                "UDP packets bypass routers and never experience congestion",
                "UDP automatically encrypts payloads by default",
            ),
            correct_answers=["a"],
            explanation=(
                "Step 1: In TCP, a single dropped segment forces the receiver to buffer later "
                "segments until retransmission completes (head-of-line blocking). "
                "Step 2: For live media, a 200 ms old audio frame is useless, so UDP lets the "
                "application drop stale packets and render current frames immediately."
            ),
            negative_marks=neg,
            tags=base_tags + ["networking", "udp", "tcp"],
        ),
        _q(
            question_text=(
                "When a browser opens https://www.amazon.in for the very first time on a "
                "fresh machine, which steps occur before the encrypted HTTP response begins "
                "streaming back? (Select all that apply.)"
            ),
            question_type="multiple_select",
            category="Computer Science Fundamentals",
            subtopic="Computer Networks",
            difficulty="Intermediate",
            options=_opts(
                "DNS resolution translates www.amazon.in into an IP address",
                "TCP 3-way handshake establishes a reliable byte stream to port 443",
                "TLS handshake verifies the server certificate and establishes session encryption keys",
                "The browser sends the HTTP GET request encrypted inside the TLS session",
            ),
            correct_answers=["a", "b", "c", "d"],
            explanation=(
                "Step 1: First DNS resolves the domain to an IP (a). Step 2: TCP connects to "
                "port 443 (b), then TLS authenticates and negotiates keys (c). Step 3: Only "
                "after TLS finishes does the browser transmit the encrypted HTTP GET request (d)."
            ),
            negative_marks=neg,
            tags=base_tags + ["networking", "http", "dns"],
        ),
        _q(
            question_text=(
                "Which 3-digit HTTP status code specifically indicates that a client has sent "
                "too many requests in a given amount of time (rate limiting)? (Enter the "
                "3-digit integer only.)"
            ),
            question_type="short_answer",
            category="Computer Science Fundamentals",
            subtopic="Computer Networks",
            difficulty="Intermediate",
            options=[],
            correct_answers=["429", "429 Too Many Requests"],
            explanation=(
                "Step 1: RFC 6585 defines HTTP 429 Too Many Requests for rate-limiting responses "
                "(often paired with a Retry-After header), distinct from 403 Forbidden or 503 "
                "Service Unavailable."
            ),
            negative_marks=neg,
            tags=base_tags + ["networking", "http"],
        ),
    ]


def _amazon_round_5_questions() -> list[dict]:
    """Amazon Round 5: SDE Loop — LLD, Scalable Architecture & Bar Raiser (20 Qs: 10 SC, 5 MS, 2 CO, 3 SA)."""
    neg = 0.25
    base_tags = ["amazon", "amazon-test-suit", "round-5"]
    return [
        # --- Subtopic A: Object-Oriented LLD & Design Patterns (7 Qs: 3 SC, 1 MS, 2 CO, 1 SA) ---
        _q(
            question_text=(
                "When designing an Amazon Locker system supporting Small, Medium, and Large "
                "compartments with pluggable slot-allocation rules (e.g., exact-fit vs "
                "allow-upsize), which pattern cleanly models allocation rules and slot lifecycle?"
            ),
            question_type="single_choice",
            category="Technical Interviews",
            subtopic="Object-Oriented LLD & Design Patterns",
            difficulty="Advanced",
            options=_opts(
                "Strategy pattern for LockerAllocationStrategy paired with an explicit LockerSlot state machine (AVAILABLE, RESERVED, OCCUPIED)",
                "A single global static array of strings mutated directly by UI controllers",
                "Deep multiple inheritance creating SmallReservedOccupiedLocker subclasses",
                "Hardcoding if/else chains inside the DeliveryTruck class for every locker size",
            ),
            correct_answers=["a"],
            explanation=(
                "Step 1: Encapsulating allocation rules behind a LockerAllocationStrategy "
                "interface lets new policies swap in without modifying locker management logic. "
                "Step 2: An explicit slot state machine prevents invalid transitions like "
                "double-reserving an occupied locker."
            ),
            negative_marks=neg,
            tags=base_tags + ["lld", "design-patterns"],
        ),
        _q(
            question_text=(
                "Why is the Strategy Pattern favored in Low-Level Design interviews for "
                "systems like Parking Lot fee calculation or Shipping Cost calculators?"
            ),
            question_type="single_choice",
            category="Technical Interviews",
            subtopic="Object-Oriented LLD & Design Patterns",
            difficulty="Advanced",
            options=_opts(
                "It allows pricing algorithms to vary independently and be added without modifying the core Ticket/Checkout service (Open/Closed Principle)",
                "It guarantees O(1) network latency across regions",
                "It eliminates the need for unit tests on pricing rules",
                "It forces all subclasses to share one mutable singleton global state",
            ),
            correct_answers=["a"],
            explanation=(
                "Step 1: Strategy extracts an algorithm family (e.g., HourlyPricing, "
                "WeekendFlatPricing) behind a clean interface. Step 2: Adding a new pricing "
                "tier requires adding one new strategy class rather than editing existing "
                "checkout conditionals, honoring OCP and SRP."
            ),
            negative_marks=neg,
            tags=base_tags + ["lld", "strategy-pattern"],
        ),
        _q(
            question_text=(
                "Suppose base class Bird declares fly(), and subclass Penguin overrides fly() "
                "to throw UnsupportedOperationException, crashing a generic migrate(List<Bird>) "
                "function. Which SOLID principle is violated?"
            ),
            question_type="single_choice",
            category="Technical Interviews",
            subtopic="Object-Oriented LLD & Design Patterns",
            difficulty="Advanced",
            options=_opts(
                "Liskov Substitution Principle (LSP)",
                "Dependency Inversion Principle (DIP) only",
                "Singleton Pattern",
                "Don't Repeat Yourself (DRY) only",
            ),
            correct_answers=["a"],
            explanation=(
                "Step 1: LSP requires that objects of a subtype be substitutable for objects "
                "of the supertype without breaking expected program correctness. "
                "Step 2: Throwing an unexpected exception in Penguin.fly() breaks callers "
                "relying on Bird's contract; separating Flyable into a capability interface fixes it."
            ),
            negative_marks=neg,
            tags=base_tags + ["solid", "lld"],
        ),
        _q(
            question_text=(
                "Which components are required to design a clean, thread-safe LRU Cache LLD "
                "with O(1) get() and put() under concurrent requests? (Select all that apply.)"
            ),
            question_type="multiple_select",
            category="Technical Interviews",
            subtopic="Object-Oriented LLD & Design Patterns",
            difficulty="Advanced",
            options=_opts(
                "A HashMap mapping keys to Doubly Linked List nodes for O(1) lookup",
                "A Doubly Linked List supporting O(1) node promotion and tail eviction",
                "A mutual exclusion lock (such as ReentrantLock or striped locks) guarding both map and list updates",
                "Running an O(N) linear scan over all cached items on every put() eviction",
            ),
            correct_answers=["a", "b", "c"],
            explanation=(
                "Step 1: HashMap + Doubly Linked List delivers O(1) lookup, promotion, and "
                "eviction (a, b). Step 2: Locking guarantees list pointers are never corrupted "
                "by concurrent get()/put() mutations (c). Linear scanning (d) breaks O(1)."
            ),
            negative_marks=neg,
            tags=base_tags + ["lld", "lru-cache"],
        ),
        _q(
            question_text=(
                "What Python list of event notifications is printed by this Observer / EventBus "
                "implementation after subscriber 'a' unsubscribes before notify('SHIPPED')?"
            ),
            question_type="code_output",
            category="Coding and Output Prediction",
            subtopic="Object-Oriented LLD & Design Patterns",
            difficulty="Advanced",
            options=_opts(
                "['b:SHIPPED']",
                "['a:SHIPPED', 'b:SHIPPED']",
                "['a:SHIPPED']",
                "[]",
            ),
            correct_answers=["a"],
            explanation=(
                "Step 1: Both 'a' and 'b' callbacks register on EventBus. Step 2: Calling "
                "unsubscribe('a') removes 'a' while keeping 'b'. Step 3: notify('SHIPPED') "
                "invokes only 'b', appending 'b:SHIPPED' -> ['b:SHIPPED']."
            ),
            code_snippet=(
                "class EventBus:\n"
                "    def __init__(self):\n"
                "        self.subs = {}\n"
                "    def subscribe(self, name, fn):\n"
                "        self.subs[name] = fn\n"
                "    def unsubscribe(self, name):\n"
                "        self.subs.pop(name, None)\n"
                "    def notify(self, event):\n"
                "        return [fn(event) for fn in self.subs.values()]\n"
                "bus = EventBus()\n"
                "bus.subscribe('a', lambda e: f'a:{e}')\n"
                "bus.subscribe('b', lambda e: f'b:{e}')\n"
                "bus.unsubscribe('a')\n"
                "print(bus.notify('SHIPPED'))"
            ),
            language="python",
            negative_marks=neg,
            tags=base_tags + ["lld", "observer", "python"],
        ),
        _q(
            question_text=(
                "What list of (key, value) pairs is printed by this Python OrderedDict LRU "
                "Cache of capacity 2 after put(1,10), put(2,20), get(1), and put(3,30)?"
            ),
            question_type="code_output",
            category="Coding and Output Prediction",
            subtopic="Object-Oriented LLD & Design Patterns",
            difficulty="Advanced",
            options=_opts(
                "[(1, 10), (3, 30)]",
                "[(2, 20), (3, 30)]",
                "[(3, 30), (1, 10)]",
                "[(1, 10), (2, 20)]",
            ),
            correct_answers=["a"],
            explanation=(
                "Step 1: put(1,10), put(2,20) -> [(1,10), (2,20)]. Step 2: get(1) moves key 1 "
                "to most-recently-used end -> [(2,20), (1,10)]. Step 3: put(3,30) exceeds "
                "capacity 2, popping oldest item (2,20) at front and inserting (3,30) at back "
                "-> [(1, 10), (3, 30)]."
            ),
            code_snippet=(
                "from collections import OrderedDict\n"
                "cache = OrderedDict()\n"
                "def put(k, v):\n"
                "    if k in cache: cache.move_to_end(k)\n"
                "    cache[k] = v\n"
                "    if len(cache) > 2: cache.popitem(last=False)\n"
                "def get(k):\n"
                "    if k in cache: cache.move_to_end(k)\n"
                "    return cache.get(k, -1)\n"
                "put(1, 10); put(2, 20); get(1); put(3, 30)\n"
                "print(list(cache.items()))"
            ),
            language="python",
            negative_marks=neg,
            tags=base_tags + ["lld", "lru-cache", "python"],
        ),
        _q(
            question_text=(
                "Which SOLID principle states that 'clients should not be forced to depend "
                "upon interfaces that they do not use'? (Enter the 3-word principle name or "
                "its 3-letter acronym.)"
            ),
            question_type="short_answer",
            category="Technical Interviews",
            subtopic="Object-Oriented LLD & Design Patterns",
            difficulty="Advanced",
            options=[],
            correct_answers=["Interface Segregation Principle", "ISP"],
            explanation=(
                "Step 1: The Interface Segregation Principle (ISP) advocates splitting bloated "
                "interfaces into cohesive role-specific interfaces so implementing classes are "
                "not forced to stub irrelevant methods."
            ),
            negative_marks=neg,
            tags=base_tags + ["solid", "lld"],
        ),
        # --- Subtopic B: High-Level Scalability (8 Qs: 5 SC, 2 MS, 1 SA) ---
        _q(
            question_text=(
                "In Dynamo-style distributed key-value stores, why does Consistent Hashing "
                "drastically outperform simple hash(key) % N partitioning when scaling a cluster?"
            ),
            question_type="single_choice",
            category="Technical Interviews",
            subtopic="High-Level Scalability",
            difficulty="Advanced",
            options=_opts(
                "Adding or removing a node with Consistent Hashing remaps only ~K/N keys on average instead of reshuffling nearly all keys when N changes",
                "Consistent Hashing eliminates the need for network sockets",
                "hash(key) % N takes O(N) time per lookup",
                "Consistent Hashing guarantees zero replication lag automatically",
            ),
            correct_answers=["a"],
            explanation=(
                "Step 1: Changing N in hash(key) % N invalidates almost every key-to-shard "
                "mapping, triggering a massive cache miss storm or data migration. "
                "Step 2: Consistent hashing places nodes on a ring so adding/removing 1 node "
                "moves only the adjacent 1/(N+1) fraction of keys."
            ),
            negative_marks=neg,
            tags=base_tags + ["system-design", "consistent-hashing"],
        ),
        _q(
            question_text=(
                "When comparing Write-Through vs Write-Back (Write-Behind) caching for an "
                "Amazon Order Payment Ledger, why is pure un-replicated Write-Back risky?"
            ),
            question_type="single_choice",
            category="Technical Interviews",
            subtopic="High-Level Scalability",
            difficulty="Advanced",
            options=_opts(
                "Write-Back acks the client after writing only to volatile cache memory, risking permanent loss of committed payment updates if that cache node crashes before flushing to durable DB",
                "Write-Back forces every read to hit disk twice",
                "Write-Through cannot be used with relational databases",
                "Write-Back cannot cache integer IDs",
            ),
            correct_answers=["a"],
            explanation=(
                "Step 1: Write-Through persists to both cache and durable database before "
                "returning success, trading write latency for durability. Step 2: Write-Back "
                "defers DB persistence asynchronously, so a cache crash loses acknowledged "
                "financial writes unless backed by a replicated durable WAL."
            ),
            negative_marks=neg,
            tags=base_tags + ["system-design", "caching"],
        ),
        _q(
            question_text=(
                "Why must an order checkout API require a client-generated Idempotency-Key "
                "header on POST /orders?"
            ),
            question_type="single_choice",
            category="Technical Interviews",
            subtopic="High-Level Scalability",
            difficulty="Advanced",
            options=_opts(
                "To encrypt credit card numbers inside URL query strings",
                "So safe client retries after network timeouts return the original order result without creating duplicate orders or double charges",
                "To bypass database ACID transactions",
                "To compress JSON payloads automatically",
            ),
            correct_answers=["b"],
            explanation=(
                "Step 1: Mobile networks frequently drop HTTP responses after the server has "
                "already committed the transaction. Step 2: Atomically recording the "
                "Idempotency-Key alongside the order lets the server recognize retries and "
                "replay the initial response safely."
            ),
            negative_marks=neg,
            tags=base_tags + ["system-design", "idempotency"],
        ),
        _q(
            question_text=(
                "During an Amazon flash sale, a single viral product SKU receives 100,000 "
                "inventory decrement/read requests per second, saturating one database shard. "
                "How do you mitigate this hot-partition skew?"
            ),
            question_type="single_choice",
            category="Technical Interviews",
            subtopic="High-Level Scalability",
            difficulty="Advanced",
            options=_opts(
                "Split the hot SKU's stock across S sub-buckets (e.g., sku#0 .. sku#9) across shards for writes and serve product metadata from edge/read caches",
                "Remove all indexes from the inventory table",
                "Force all 100,000 users onto a single serialized Python thread",
                "Lower TCP MTU to 64 bytes",
            ),
            correct_answers=["a"],
            explanation=(
                "Step 1: Splitting a hot SKU's inventory budget into S salted sub-keys "
                "distributes atomic decrement contention across S independent partitions. "
                "Step 2: Read-heavy catalog metadata is offloaded to CDN and distributed read caches."
            ),
            negative_marks=neg,
            tags=base_tags + ["system-design", "sharding"],
        ),
        _q(
            question_text=(
                "In an asynchronous SQS/Kafka order fulfillment pipeline, why are Dead-Letter "
                "Queues (DLQs) paired with bounded retries and backoff? (Select all that apply.)"
            ),
            question_type="multiple_select",
            category="Technical Interviews",
            subtopic="High-Level Scalability",
            difficulty="Advanced",
            options=_opts(
                "To isolate malformed 'poison-pill' messages after N failures so they do not block healthy orders forever",
                "To prevent tight-loop retries from hammering a degraded downstream payment provider",
                "To preserve failed payloads for inspection, alerting, and controlled replay after bug fixes",
                "To delete failed customer orders silently without any record or alert",
            ),
            correct_answers=["a", "b", "c"],
            explanation=(
                "Step 1: Unbounded retries on a malformed message stall consumer partitions "
                "indefinitely; moving it to a DLQ isolates the poison pill (a) and enables "
                "post-fix replay (c). Step 2: Backoff protects downstream services (b). "
                "Silent deletion (d) causes data loss."
            ),
            negative_marks=neg,
            tags=base_tags + ["system-design", "messaging"],
        ),
        _q(
            question_text=(
                "In a multi-AZ Dynamo-style shopping cart system configured for AP "
                "(Availability + Partition Tolerance) over CP, which trade-offs apply? "
                "(Select all that apply.)"
            ),
            question_type="multiple_select",
            category="Technical Interviews",
            subtopic="High-Level Scalability",
            difficulty="Advanced",
            options=_opts(
                "Users can continue adding items to carts even during cross-AZ network splits",
                "Temporary stale reads or divergent concurrent cart versions can occur across partitions",
                "Conflict resolution mechanisms such as vector clocks or CRDT / union-merge semantics are required on reconciliation",
                "Every single read is guaranteed to be strictly linearizable across all regions during a partition",
            ),
            correct_answers=["a", "b", "c"],
            explanation=(
                "Step 1: Favoring AP keeps shopping carts writable during partitions (a) at the "
                "cost of eventual consistency (b) and explicit reconciliation via vector clocks "
                "or semantic merges (c). Step 2: Linearizability during a partition (d) is CP."
            ),
            negative_marks=neg,
            tags=base_tags + ["system-design", "cap-theorem"],
        ),
        _q(
            question_text=(
                "For an e-commerce Product Detail Page serving millions of viewers, how should "
                "you combine CDN edge caching with dynamic inventory/pricing data?"
            ),
            question_type="single_choice",
            category="Technical Interviews",
            subtopic="High-Level Scalability",
            difficulty="Advanced",
            options=_opts(
                "Disable CDN caching for the entire page including product images and descriptions",
                "Cache static assets and stable catalog descriptions/HTML fragments at the CDN edge, while fetching personalized pricing and live stock from lightweight dynamic APIs",
                "Cache personalized user shopping carts publicly on CDN edge nodes for 24 hours",
                "Serve all product images directly from the primary transactional SQL database",
            ),
            correct_answers=["b"],
            explanation=(
                "Step 1: Product images and static specs change rarely and offload 90%+ of "
                "bandwidth cleanly to CDN edges. Step 2: Volatile per-user pricing and exact "
                "inventory must bypass shared CDN cache via dedicated dynamic API calls."
            ),
            negative_marks=neg,
            tags=base_tags + ["system-design", "cdn"],
        ),
        _q(
            question_text=(
                "A microservice processes 86.4 million requests uniformly over 1 day "
                "(86,400 seconds). What is its average throughput in requests per second (QPS)? "
                "(Enter a single integer.)"
            ),
            question_type="short_answer",
            category="Technical Interviews",
            subtopic="High-Level Scalability",
            difficulty="Advanced",
            options=[],
            correct_answers=["1000", "1,000", "1000 qps", "1000 rps"],
            explanation=(
                "Step 1: 86.4 million = 86,400,000 requests. Step 2: Divide by 86,400 seconds "
                "per day: 86,400,000 / 86,400 = 1,000 requests per second (QPS)."
            ),
            negative_marks=neg,
            tags=base_tags + ["system-design", "capacity-planning"],
        ),
        # --- Subtopic C: Bar Raiser Trade-off & Root-Cause Analysis (5 Qs: 2 SC, 2 MS, 1 SA) ---
        _q(
            question_text=(
                "A popular homepage Redis key expires simultaneously across 50,000 concurrent "
                "web workers, sending 50,000 identical heavy SQL queries to the primary DB. "
                "Which combination best eliminates this Cache Stampede?"
            ),
            question_type="single_choice",
            category="Technical Interviews",
            subtopic="Bar Raiser Trade-off & Root-Cause Analysis",
            difficulty="Advanced",
            options=_opts(
                "Singleflight request coalescing (one recomputation per missed key) combined with jittered TTL / probabilistic early refresh",
                "Setting Redis maxmemory-policy to noeviction and removing TTLs",
                "Retrying timed-out SQL queries 10 times per worker",
                "Moving the SQL table to a single unindexed CSV file",
            ),
            correct_answers=["a"],
            explanation=(
                "Step 1: Request coalescing collapses 50,000 concurrent misses on the same key "
                "into 1 database query. Step 2: Adding jitter or early background refresh "
                "prevents keys inserted together from expiring in lockstep."
            ),
            negative_marks=neg,
            tags=base_tags + ["bar-raiser", "caching"],
        ),
        _q(
            question_text=(
                "A downstream inventory service briefly slows down. Three upstream service "
                "layers each have synchronous 3x retries enabled, amplifying load by 3^3 = 27x "
                "and preventing recovery. Which Bar Raiser architecture change stops the collapse?"
            ),
            question_type="single_choice",
            category="Technical Interviews",
            subtopic="Bar Raiser Trade-off & Root-Cause Analysis",
            difficulty="Advanced",
            options=_opts(
                "Increase every layer's retry count from 3 to 10",
                "Enforce circuit breakers, strict deadline propagation, and single-hop edge retries with retry budgets instead of nested retries at every hop",
                "Remove all request timeouts so calls wait forever",
                "Double synchronous thread pools at every intermediate tier",
            ),
            correct_answers=["b"],
            explanation=(
                "Step 1: Multiplicative nested retries turn minor slowdowns into catastrophic "
                "27x traffic storms. Step 2: Retrying only at one boundary with a retry budget, "
                "propagating remaining request deadlines, and tripping circuit breakers stops amplification."
            ),
            negative_marks=neg,
            tags=base_tags + ["bar-raiser", "resilience"],
        ),
        _q(
            question_text=(
                "A customer updates their shipping address, refreshes Checkout 200 ms later, "
                "and sees their old address due to async read-replica replication lag. Which "
                "architectural fixes provide Read-Your-Own-Writes consistency? "
                "(Select all that apply.)"
            ),
            question_type="multiple_select",
            category="Technical Interviews",
            subtopic="Bar Raiser Trade-off & Root-Cause Analysis",
            difficulty="Advanced",
            options=_opts(
                "Route the user's reads to the primary writer for a short window after they perform a write",
                "Attach a causal LSN / version token to the user's session so replicas wait or redirect to primary until caught up",
                "Perform checkout-critical address reads directly against the primary or strongly consistent quorum",
                "Increase read-replica cache TTL to 1 hour so fewer database reads happen",
            ),
            correct_answers=["a", "b", "c"],
            explanation=(
                "Step 1: Short-lived primary pinning after a mutation (a), causal version/LSN "
                "checks (b), and reading checkout-critical state from primary (c) all guarantee "
                "a user immediately sees their own committed write. Step 2: Increasing cache TTL "
                "(d) makes stale reads worse."
            ),
            negative_marks=neg,
            tags=base_tags + ["bar-raiser", "consistency"],
        ),
        _q(
            question_text=(
                "You need to add a mandatory NOT NULL column (backfilled from an existing "
                "field) to a 500-million-row live orders table with zero downtime or write "
                "locks. Which steps belong to a safe Expand-Contract migration? "
                "(Select all that apply.)"
            ),
            question_type="multiple_select",
            category="Technical Interviews",
            subtopic="Bar Raiser Trade-off & Root-Cause Analysis",
            difficulty="Advanced",
            options=_opts(
                "Add the new column as NULLABLE first (instant metadata-only DDL in modern engines)",
                "Deploy application code that dual-writes both old and new columns on all new inserts/updates",
                "Backfill historical rows in small throttled batches to avoid replication lag and I/O spikes",
                "Run a single blocking ALTER TABLE ... SET NOT NULL DEFAULT ... across all 500M rows during peak traffic",
            ),
            correct_answers=["a", "b", "c"],
            explanation=(
                "Step 1: Expand-Contract adds a nullable column non-blockingly (a), turns on "
                "dual-writes (b), throttles historical backfills (c), and only enforces NOT NULL "
                "(e.g. NOT VALID + VALIDATE CONSTRAINT) once backfill completes. Blocking full-table "
                "rewrites (d) cause outages."
            ),
            negative_marks=neg,
            tags=base_tags + ["bar-raiser", "migrations"],
        ),
        _q(
            question_text=(
                "In a Dynamo-style quorum database with N = 5 replicas and write quorum "
                "W = 3, what is the minimum read quorum R required to guarantee strong "
                "read-after-write overlap (R + W > N)? (Enter a single integer.)"
            ),
            question_type="short_answer",
            category="Technical Interviews",
            subtopic="Bar Raiser Trade-off & Root-Cause Analysis",
            difficulty="Advanced",
            options=[],
            correct_answers=["3"],
            explanation=(
                "Step 1: Strong quorum consistency requires R + W > N so the read set and "
                "latest write set share at least one up-to-date replica. Step 2: With N = 5 "
                "and W = 3, R + 3 > 5 requires R > 2. Step 3: Minimum integer R = 3."
            ),
            negative_marks=neg,
            tags=base_tags + ["bar-raiser", "quorum"],
        ),
    ]


def _build_google_suite_spec() -> dict:
    r1 = _google_round_1_questions()
    r2 = _google_round_2_questions()
    r3 = _google_round_3_questions()
    r4 = _google_round_4_questions()
    r5 = _google_round_5_questions()
    return {
        "pack": {
            "title": "Google Test Suit",
            "slug": "google-test-suit",
            "short_description": (
                "5-round Google SWE/STEP placement & interview suite: GHA behavioral logic, "
                "coding OA, Trees/Graphs/DP, CS fundamentals, and LLD + Googliness "
                "(110 verified questions)."
            ),
            "description": (
                "Free, full-cycle Google placement preparation suite modeled on the Google "
                "Hiring Assessment (GHA), SWE/STEP Coding Online Assessment, technical coding "
                "loops (Trees, Graphs, Dynamic Programming), core CS fundamentals (complexity, "
                "OS concurrency, databases), and Low-Level Design + Googliness."
            ),
            "price_inr": 0,
            "price": 0.0,
            "is_free": True,
            "is_paid": False,
            "badge_text": "Free Company Suite",
            "features": [
                "5 Timed Rounds Mirroring Google GHA, OA & SWE/STEP Loop",
                "110 Verified Questions Across All 4 SkillRock Question Types",
                "Step-by-Step Complexity Proofs, Code Traces & Decision Rubrics",
                "Server-Timed & 4-Strike Focus-Loss Anti-Cheating Enabled",
                "Instant Scorecards, Topic Breakdown & Free Unlimited Access",
            ],
            "status": "published",
            "display_order": 5,
        },
        "rounds": [
            {
                "title": "Google Round 1: Hiring Assessment (GHA) & Analytical Logic",
                "slug": "google-round-1-gha-analytical-logic",
                "description": (
                    "Evaluates Google Hiring Assessment (GHA) engineering judgment, "
                    "blameless reliability mindset, algorithmic loop invariants, and "
                    "combinatorial/probabilistic reasoning."
                ),
                "category": "Company-Style Placement Preparation",
                "difficulty": "Beginner",
                "duration_minutes": 30,
                "passing_percentage": 60.0,
                "company": "Google",
                "round_number": 1,
                "round_label": "Round 1 · GHA & Analytical Logic",
                "display_order": 4,
                "questions": r1,
            },
            {
                "title": "Google Round 2: SWE/STEP Online Assessment — Arrays, Strings & Sliding Window",
                "slug": "google-round-2-oa-arrays-strings-sliding-window",
                "description": (
                    "Timed SWE/STEP coding OA round covering variable sliding windows, "
                    "prefix-sum hashing, interval scheduling, binary search on answer, and "
                    "KMP/Rabin-Karp string matching."
                ),
                "category": "Data Structures and Algorithms",
                "difficulty": "Intermediate",
                "duration_minutes": 45,
                "passing_percentage": 55.0,
                "company": "Google",
                "round_number": 2,
                "round_label": "Round 2 · SWE/STEP Coding OA",
                "display_order": 5,
                "questions": r2,
            },
            {
                "title": "Google Round 3: Technical Coding — Trees, Graphs & Dynamic Programming",
                "slug": "google-round-3-trees-graphs-dp",
                "description": (
                    "Advanced algorithmic interview round testing multi-source BFS, "
                    "topological sort, DSU, LCA/trees, 0/1 Knapsack & LIS DP, and "
                    "monotonic stacks."
                ),
                "category": "Data Structures and Algorithms",
                "difficulty": "Advanced",
                "duration_minutes": 45,
                "passing_percentage": 50.0,
                "company": "Google",
                "round_number": 3,
                "round_label": "Round 3 · Trees, Graphs & DP",
                "display_order": 6,
                "questions": r3,
            },
            {
                "title": "Google Round 4: CS Fundamentals — Complexity, Concurrency & Databases",
                "slug": "google-round-4-cs-fundamentals",
                "description": (
                    "Core CS round examining Master Theorem & amortized analysis, OS "
                    "concurrency & false sharing, B+/LSM storage & SQL window queries, and "
                    "Python/C++/Java internals."
                ),
                "category": "Computer Science Fundamentals",
                "difficulty": "Intermediate",
                "duration_minutes": 30,
                "passing_percentage": 55.0,
                "company": "Google",
                "round_number": 4,
                "round_label": "Round 4 · CS Fundamentals",
                "display_order": 7,
                "questions": r4,
            },
            {
                "title": "Google Round 5: Engineering Problem Solving, LLD & Googliness",
                "slug": "google-round-5-lld-googliness",
                "description": (
                    "Final interview simulation testing rate limiters, idempotency, LRU "
                    "caching, consistent hashing, Bloom filters, SLO math, and Googliness "
                    "under ambiguity."
                ),
                "category": "Technical Interviews",
                "difficulty": "Advanced",
                "duration_minutes": 35,
                "passing_percentage": 55.0,
                "company": "Google",
                "round_number": 5,
                "round_label": "Round 5 · LLD, Scale & Googliness",
                "display_order": 8,
                "questions": r5,
            },
        ],
    }


def _build_amazon_suite_spec() -> dict:
    r1 = _amazon_round_1_questions()
    r2 = _amazon_round_2_questions()
    r3 = _amazon_round_3_questions()
    r4 = _amazon_round_4_questions()
    r5 = _amazon_round_5_questions()
    return {
        "pack": {
            "title": "Amazon Test Suit",
            "slug": "amazon-test-suit",
            "short_description": (
                "5-round Amazon SDE & Campus placement simulator covering OA1 debugging, "
                "OA2 DSA, Work Simulation & 16 Leadership Principles, Core CS, and "
                "LLD/Bar Raiser rounds."
            ),
            "description": (
                "Free 110-question company-aligned preparation suite modeled on Amazon's "
                "actual hiring funnel: OA1 Code Debugging & Output Tracing, OA2 Coding DSA "
                "(Sliding Window, Heaps, Grid BFS/DFS, Intervals), Workplace Simulation & "
                "16 Leadership Principles (SJT), Core CS Fundamentals (OOPs, OS, DBMS, "
                "Networks), and SDE Loop LLD/Scalability & Bar Raiser evaluation."
            ),
            "price_inr": 0,
            "price": 0.0,
            "is_free": True,
            "is_paid": False,
            "badge_text": "Free Company Suite",
            "features": [
                "5 Timed Amazon Hiring Funnel Rounds (165 Mins Total)",
                "110 Verified Questions Across All 4 Question Types",
                "OA1 Debugging + OA2 Story-Wrapped DSA Patterns",
                "Work Simulation & All 16 Leadership Principles (SJT)",
                "Server-Timed Engine with 4-Strike Anti-Cheat & Step-by-Step Solutions",
            ],
            "status": "published",
            "display_order": 6,
        },
        "rounds": [
            {
                "title": "Amazon Round 1: OA1 Code Debugging & Output Tracing",
                "slug": "amazon-round-1-oa1-debugging-output",
                "description": (
                    "Replicates Amazon OA1 debugging by isolating off-by-one loop bounds, "
                    "state leakage, multi-module data flow defects, and recursion/reference "
                    "bugs across Python, C++, Java, and C."
                ),
                "category": "Coding and Output Prediction",
                "difficulty": "Intermediate",
                "duration_minutes": 25,
                "passing_percentage": 60.0,
                "company": "Amazon",
                "round_number": 1,
                "round_label": "Round 1 · OA1 Debugging",
                "display_order": 9,
                "questions": r1,
            },
            {
                "title": "Amazon Round 2: OA2 DSA — Sliding Window, Heaps & Grid Traversal",
                "slug": "amazon-round-2-oa2-dsa",
                "description": (
                    "Amazon OA2 coding assessment round focused on fulfillment-style "
                    "sliding window, Top-K heaps, warehouse grid BFS/DFS, and interval/DP "
                    "optimization."
                ),
                "category": "Data Structures and Algorithms",
                "difficulty": "Intermediate",
                "duration_minutes": 45,
                "passing_percentage": 55.0,
                "company": "Amazon",
                "round_number": 2,
                "round_label": "Round 2 · OA2 DSA",
                "display_order": 10,
                "questions": r2,
            },
            {
                "title": "Amazon Round 3: Work Simulation & 16 Leadership Principles (SJT)",
                "slug": "amazon-round-3-work-simulation-lp",
                "description": (
                    "Situational Judgment Test (SJT) modeling Amazon SDE Work Simulation "
                    "outage/backlog triage and all 16 Amazon Leadership Principles."
                ),
                "category": "Company-Style Placement Preparation",
                "difficulty": "Intermediate",
                "duration_minutes": 30,
                "passing_percentage": 60.0,
                "company": "Amazon",
                "round_number": 3,
                "round_label": "Round 3 · Work Sim & LPs",
                "display_order": 11,
                "questions": r3,
            },
            {
                "title": "Amazon Round 4: Core CS Fundamentals — OOPs, OS, DBMS & Networks",
                "slug": "amazon-round-4-cs-fundamentals",
                "description": (
                    "Technical fundamentals round covering C++/Java virtual dispatch, "
                    "mutexes/paging/deadlocks, SQL joins & window ranks, and TCP/TLS/HTTP."
                ),
                "category": "Computer Science Fundamentals",
                "difficulty": "Intermediate",
                "duration_minutes": 30,
                "passing_percentage": 55.0,
                "company": "Amazon",
                "round_number": 4,
                "round_label": "Round 4 · Core CS",
                "display_order": 12,
                "questions": r4,
            },
            {
                "title": "Amazon Round 5: SDE Loop — LLD, Scalable Architecture & Bar Raiser",
                "slug": "amazon-round-5-lld-system-design",
                "description": (
                    "Senior SDE Loop & Bar Raiser round assessing SOLID/LRU/Observer LLD, "
                    "consistent hashing, hot-key sharding, DLQs, expand-contract migrations, "
                    "and Dynamo quorums."
                ),
                "category": "Technical Interviews",
                "difficulty": "Advanced",
                "duration_minutes": 35,
                "passing_percentage": 55.0,
                "company": "Amazon",
                "round_number": 5,
                "round_label": "Round 5 · SDE Loop & Bar Raiser",
                "display_order": 13,
                "questions": r5,
            },
        ],
    }


def get_google_amazon_suite_specs() -> list[dict]:
    """Return fresh deep-constructed Google & Amazon company test suite specifications."""
    return [_build_google_suite_spec(), _build_amazon_suite_spec()]
