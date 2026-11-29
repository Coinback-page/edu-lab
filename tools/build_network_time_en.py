"""Build and execute the English notebook for the Edu article 'What time is it on a crypto network?' (clocks, median, ordering).

Usage: python tools/build_network_time_en.py [repo-root]
The code cells are shared with the other languages (tools/nt_core.py); this file holds the English text.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import nt_core
from nt_core import UTM

ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent
OUT = ROOT / "en/networks/01-time-in-networks-python.ipynb"
ART = f"https://coinback.page/intl/blog/edu/time-in-crypto-networks/?{UTM}"
SERIES = f"https://coinback.page/intl/blog/edu/?{UTM}"

L = {
    "lang": "en",
    "check": ["4.88", "0.0864", "4.3200", "15.75", "True", "14.4 ms", "2.6 ms", "-40.8 ms", "1542.879", "3599.963", "19 of 55"],

    "md_intro": f"""
# What time is it on a network? Clocks, median and order: the lab

This is the lab for the article **["What time is it on a crypto network?"]({ART})** from CoinBack Edu.
The article explains why a network does not need to know *what time it is*, only to agree on *what came first*, and it tells of Hedera's median of times and Lamport's idea from 1978.
We do not repeat the explanations here: **we put them to the test with small simulations**, with new numbers, and the computer does the work.

A short map of the terms (you will meet each one defined as we go):

- **drift**: a clock that runs a little too fast or too slow. It is measured in **ppm** (*parts per million*): 1 ppm means 1 second of error for every million seconds;
- **offset**: how far ahead or behind a clock is compared with the true time, at a given moment;
- **median**: the value in the middle when you line the numbers up from smallest to largest;
- **logical clock**: a simple counter that does not measure time but counts *events* and respects the before/after order.

We will run four experiments:

1. five clocks that nobody corrects, and how far apart they drift in a day;
2. how two computers, exchanging messages that travel at unpredictable speeds, estimate how much their clocks differ;
3. why the **median** withstands a few wrong or lying clocks and the mean does not;
4. how to put a conversation in order **without using clocks**, with Lamport's logical clocks.

To run a cell: click it and press **Shift + Enter**. You can change any number, you will not break anything.
""",
    "md_s0": """
## 0. Setup

We import two libraries: **numpy** (calculations on lists of numbers) and **matplotlib** (charts). The **seed** makes the "random" numbers always the same: whoever reruns the notebook sees the same results.
""",
    "md_s1": """
## 1. The clocks of a network do not stay in agreement

Every computer has a quartz clock, and no quartz is perfect. For each clock two numbers matter:

- the initial **offset**: how many seconds it is ahead or behind at the start;
- the **drift**: for every million true seconds, a clock with +20 ppm shows 1,000,020. In one day it gains about 1.7 seconds.

We simulate five clocks with offsets and drifts chosen at random (but always the same ones, thanks to the seed) and watch how they move apart over 24 hours. A clock's **error** is what it shows minus the true time; the **spread** between clocks is the difference between the one furthest ahead and the one furthest behind.
""",
    "md_s1b": """
Nobody touched the clocks, yet in one day the spread between the furthest ahead and the furthest behind went from under half a second to almost five. The chart on the right is almost a straight line: drift is an error that **accumulates**.

How much is 1 ppm worth? Let us do the sum, and see after how many hours the network has two clocks that differ by more than 3 seconds.
""",
    "md_s1c": """
At 50 ppm a clock is wrong by 4.32 seconds a day: not much, but enough to make two computers argue about who paid first, if each trusted its own clock. This is why networks need a way to **measure and compare** clocks (experiment 2) and a way of **not trusting any single one too much** (experiment 3).
""",
    "md_s2": """
## 2. How far ahead is your clock? Four timestamps and one message

How does a computer (the *client*) estimate how much its clock differs from another's (the *server*)? It exchanges a message with it and writes down **four instants**:

- **T1**: the time on the client when the request leaves;
- **T2**: the time on the server when the request arrives;
- **T3**: the time on the server when the reply leaves;
- **T4**: the time on the client when the reply arrives.

Now, T2 − T1 mixes two things: how far ahead the server is *and* the travel time. T3 − T4 mixes them too, but with the travel time of opposite sign. Take the average of the two quantities and the travel time cancels (if the trip out and the trip back last equally), leaving the offset. The formula is the one of the **NTP** protocol (*Network Time Protocol*, RFC 5905, section 8):

- estimated offset = ((T2 − T1) + (T3 − T4)) / 2;
- round-trip delay = (T4 − T1) − (T3 − T2): the total time minus the time the server spent answering.

We simulate 200 exchanges in which the server is exactly 0.250 seconds ahead of the client, and the trips out and back last different random times (from 10 to 150 milliseconds).
""",
    "md_s2b": """
The estimate is often close to 0.250 but never perfect: it is wrong by half the difference between the trip out and the trip back. That is why the error never exceeds **half the round-trip delay**, and the dots in the chart stay inside the red "wedge". It follows that exchanges with a small delay are the most reliable: the fastest exchange was wrong by 2.6 ms, the first one by 14.4 ms.

Averaging many exchanges works (here the average error is only 0.3 ms), because the random delays are "fair" on average. But what if the road back were always slower than the road out, say by 80 milliseconds? Let us try.
""",
    "md_s2c": """
Now the error **no longer cancels**: all the estimates are shifted by about −40 ms (half of the extra 80 ms), and neither the average nor the fastest exchange fixes it. The formula assumed that the trip out and the trip back last the same on average: if that is not true, no calculation on these four numbers can find out. It is a real limit for anyone measuring time from inside a network, and one more reason not to trust a single clock.
""",
    "md_s3": """
## 3. The median: a few lying clocks do not move it

In the article, Hedera decides the official time of an event by taking the **median** of the moments at which the computers of the network say they received it; Hedera's documentation says that even if a few clocks are off, or a few nodes give times that are far off, the consensus timestamp is not significantly impacted. Here we see it with numbers, in a very simplified version (the real network has a consensus algorithm that we do not simulate). The threshold differs too: Hedera's documentation asks for more than two thirds of the nodes to be honest, with reliable clocks, while here, looking only at the median, the limit we will find is "fewer than half".

Seven computers record the instant at which they received the same event. The honest ones are wrong by a few hundredths of a second. Then we make 0, 1, 2, … 6 computers lie (or fail), all in the same direction, by **one hour** (3600 seconds), which is the worst case for the median. We compare the error of the **mean** (the sum divided by how many there are) with that of the **median**.
""",
    "md_s3b": """
Up to 3 lying clocks out of 7 the median is wrong by a few hundredths of a second (the error of the honest ones), while the mean is already wrong by over 1500 seconds. At the fourth liar, that is when the liars are the **majority**, the median too ends up on their side: it is wrong by 3599.963 seconds. The rule is simple: **the median stays between two honest values as long as the liars are fewer than half**.

Bitcoin uses the median in another way, for the timestamps of blocks. According to the Bitcoin Wiki (the *Block timestamp* page, cited in the article), a block's timestamp is valid if it is greater than the **median of the timestamps of the previous 11 blocks**. To avoid confusion: here the timestamp is written by the miner who creates the block, and the median gives a floor below which the timestamps of new blocks cannot fall. We simulate a chain of 30 blocks, one about every 10 minutes, with some "noise" (real timestamps are not precise). Then, in the window of the last 11, we alter the timestamps of 0, 1, … 6 blocks, moving them two hours ahead.
""",
    "md_s3c": """
With up to 5 tampered timestamps out of 11 the median moves (the tampered ones take the top places in the ranking and the median slides a little upwards), but it stays **inside the range of the honest timestamps**. With 6, the majority, it leaves that range. It is the same pattern as before, with a different measure.

The last three lines show the actual rule: a new block with a timestamp equal to or lower than the median is rejected, only one **strictly greater** passes. The Bitcoin Wiki points out that block timestamps are not exact and do not need to be: they are enough to give the order, with an accuracy of an hour or two.
""",
    "md_s4": """
## 4. Putting things in order without clocks: Lamport

The article recalls that in 1978 Leslie Lamport showed that in a distributed system there is no single time for everyone, but a relation "**happened before**". Here we build it on an invented conversation between three computers. Lamport's rules for the **logical clock** are two, and each computer has a counter that starts at 0:

- for every event (even a purely "internal" one, like doing a calculation) the computer increases its counter by 1;
- when a computer sends a message, it attaches its counter; whoever receives it sets its own counter to **one more than the larger** of its own and the message's.

An event *a* is "**before**" *b* if they are on the same computer and *a* comes first, or if *a* is the sending of a message and *b* its receipt, or through a chain of these two things. Two events with no chain linking them are **concurrent**: neither can have influenced the other.

Below are 11 events, written in the order in which they really happened; we number them with Lamport's rules and check that they respect the chain.
""",
    "md_s4b": """
The check gives `True`: if *x* is before *y*, the number of *x* is always smaller than that of *y*. The opposite, however, does **not** hold: there are concurrent events (19 pairs out of 55) and for some of them the numbers differ anyway, because the counters simply count. So Lamport numbers alone are not enough to recognise concurrent events: they serve to give an order, not to say who is linked to whom.

Now let us put real clocks into the story. Suppose each event happens one second after the previous one, but the clocks of the three computers are out of sync: the second is 5 seconds behind, the third 2 seconds ahead.
""",
    "md_s4c": """
By the wall clock, message **m1 arrived 3 seconds before it was sent**, and m3 also arrives "before" it is sent. Lamport numbers, on the other hand, always put the receipt after the sending, as in the article's story ("if I write to you and you reply, the reply comes after the message, whatever our clocks say").

Sorting by Lamport number, and for equal numbers by computer, gives a **total order** that all the computers can agree on without a clock: concurrent events are lined up arbitrarily but identically for everyone, and linked ones stay in the right order. Let us draw the conversation: one line per computer, the red arrows are the messages, and next to each event its Lamport number.
""",
    "md_s4d": """
### What to take home

| Question | Tool | What we saw |
|---|---|---|
| Do the clocks of a network stay in agreement by themselves? | drift and offset | no: the error accumulates (experiment 1) |
| How do you estimate the difference between two clocks? | four timestamps (NTP) | network delay limits the accuracy, an asymmetric road ruins it (experiment 2) |
| How do you protect yourself from wrong clocks? | the median | it holds as long as the liars are fewer than half (experiment 3) |
| How do you order without clocks? | Lamport's logical clock | the "before/after" order can exist without any time of day (experiment 4) |

### Try it yourself

- In experiment 1 set `N_CLOCKS = 20`: does the spread between clocks grow or stay similar?
- In experiment 2 change `EXTRA_BACK_DELAY` to `0.0`: does the error disappear?
- In experiment 3 change `LIE` to `10.0` (ten seconds): with 4 liars, how wrong is the median?
- In experiment 4 change `WALL_OFFSETS`: which messages seem to arrive before they leave? Do the Lamport numbers change?
""",
    "md_end": f"""
## To go further

- The full explanation (the post-office queue, the blockchain as a clock, Hedera's DAG and the consensus timestamp) is in the **[article]({ART})**.
- All the Edu parts: **[CoinBack Edu]({SERIES})**.

*Text and code: CoinBack Edu. Code under the MIT licence, text CC BY 4.0. All the data in this notebook is simulated, with fixed seeds. Sources: the four-timestamp formulas, RFC 5905, "Network Time Protocol Version 4" (IETF, 2010), section 8; Leslie Lamport, "Time, Clocks, and the Ordering of Events in a Distributed System", Communications of the ACM 21(7), 1978; Bitcoin Wiki, "Block timestamp" page (median of the previous 11 blocks); Hedera documentation, "Hashgraph consensus algorithms" (consensus timestamp as the median of the receipt times).*
""",

    "c_seed": "the seed: the same \"random\" numbers on every run",
    "c_sph": "seconds in an hour",
    "c_ppm": "1 ppm = 1 part per million = 0.000001",
    "c_nclocks": "how many clocks we simulate",
    "d_clock_reading": "True time (seconds) -> time shown by a clock with the given offset and drift.",
    "c_clock_reading": "a clock with +20 ppm drift shows 1.000020 seconds for every true second; the offset is the error it already had at time zero",
    "c_rng": "random number generator: seed + 1 makes it independent of the other experiments",
    "c_offsets": "initial offset of each clock: a random number between -0.5 and +0.5 seconds",
    "c_drifts": "drift of each clock: a random number between -50 and +50 ppm",
    "c_time_axis": "one sample every 15 minutes (4 per hour), from 0 to 24 hours, in seconds",
    "c_errors": "one row per clock: what it shows minus the true time (zip pairs up the offset and drift of the same clock)",
    "c_spread": "for each instant: the clock furthest ahead minus the one furthest behind (axis=0 = compare across the rows)",
    "l_clock": "Clock", "l_offset": "offset", "l_drift": "drift", "l_after": "after", "l_hours": "hours",
    "l_spread": "spread between clocks",
    "l_x_hours": "hours elapsed", "l_y_error": "clock error (s)", "l_t_errors": "Error of each clock",
    "l_y_spread": "furthest ahead - furthest behind (s)", "l_t_spread": "Spread between clocks",
    "c_perday": "1 ppm = 1 second per million seconds, so over one day (86,400 seconds)",
    "l_s_per_day": "seconds per day",
    "c_threshold": "the threshold: two clocks differing by more than 3 seconds",
    "c_over": "a list of true/false: for each instant, does the spread exceed the threshold?",
    "c_argmax": "argmax on true/false gives the position of the first \"true\"",
    "l_over_1": "The spread between the first and last clock exceeds", "l_over_2": "after", "l_never": "The spread never exceeds",

    "c_true_offset": "the server is 0.250 seconds ahead: this is what the client wants to find out",
    "c_delays": "a message trip lasts between 10 and 150 milliseconds (in seconds)",
    "c_processing": "the server takes 2 milliseconds to answer",
    "c_start": "an arbitrary time shown by the client's clock at departure",
    "d_exchange": "One request and one reply -> the four instants (T1, T2, T3, T4).",
    "c_out": "duration of the trip out (client -> server), random",
    "c_back": "duration of the trip back, random (plus any extra delay)",
    "c_t1": "client clock at departure",
    "c_t2": "server clock on arrival: the trip, plus how far ahead the server is",
    "c_t3": "server clock when the reply leaves",
    "c_t4": "client clock on arrival: only the client, so no offset here",
    "d_estimate": "The four instants -> (estimated offset, round-trip delay), in seconds.",
    "c_offset_formula": "the average of the two offsets \"polluted by travel\": the travel cancels if out = back",
    "c_delay_formula": "total time minus the time spent inside the server",
    "c_nex": "number of simulated exchanges",
    "c_results": "one pair (estimated offset, delay) for each exchange",
    "c_estimates": "from a list of pairs to two numpy vectors: the estimates and the delays",
    "c_error": "error = estimate minus true value; in numpy the subtraction is done on all the values at once",
    "l_header_ntp": "no.  estimated offset (s)  delay (s)  error (ms)",
    "c_bound": "check: is the error always within ± half the delay?",
    "l_bound": "Error always within half the delay?",
    "c_tol": "the tiny tolerance avoids false \"no\" answers caused by rounding of decimals",
    "c_argmin": "position of the exchange with the smallest delay",
    "l_mean": "Average error of all exchanges:",
    "l_single": "Error of the first exchange:",
    "l_best": "Error of the fastest exchange (delay",
    "l_worst": "Worst error:",
    "c_grid": "a grid of values to draw the two lines of the wedge",
    "c_envelope": "the theoretical limit: error = ± delay / 2 (×1000 for milliseconds, /2 = ×500)",
    "l_x_delay": "round-trip delay (ms)", "l_y_error_ms": "error of the estimate (ms)",
    "l_t_ntp": "The slower the trip, the less certain the estimate",
    "c_extra": "the road back is always 80 milliseconds slower",
    "c_biased": "the same exchanges as before, but with the trip back always slower",
    "c_expected": "the expected error: half the difference between out and back, with a minus sign",
    "l_b_expected": "Expected error:", "l_b_mean": "Average error:", "l_b_best": "Error of the fastest exchange:",

    "c_rows": "how many rows of the table we show",
    "c_maxbad": "at most 6 tampered blocks (we try 0 to 6)",
    "c_noise_block": "largest noise on an honest timestamp: ±120 seconds",
    "c_faultrange": "from 0 to 6 liars: range(7) gives 0, 1, … 6",
    "c_nnodes": "seven computers in the network",
    "c_event_time": "the true instant at which the event arrives (seconds)",
    "c_noise": "the honest ones are off by about 50 milliseconds (standard deviation)",
    "c_lie": "by how much the liars lie: one hour",
    "c_honest_noise": "the error of each computer, the same in all the trials (rng.normal: bell-curve values)",
    "l_header_median": "liars  error of the MEAN (s)  error of the MEDIAN (s)",
    "c_reported": "the time declared by each computer: true + a small error",
    "c_faulty": "the first \"faulty\" computers all lie in the same direction (the worst case)",
    "c_median": "np.median: the value in the middle after lining the numbers up",
    "c_semilogy": "logarithmic scale on the vertical axis: so both tiny and huge errors are visible",
    "l_mean_name": "mean", "l_median_name": "median",
    "c_half": "beyond this line the liars are the majority (4 out of 7)",
    "l_x_faulty": "lying computers out of 7", "l_y_abs_error": "absolute error (s, log scale)",
    "l_t_median": "Mean and median with lying clocks",

    "c_interval": "one block every 600 seconds (10 minutes), on average",
    "c_window": "the window of Bitcoin's rule: the last 11 blocks",
    "c_nblocks": "blocks in the simulated chain",
    "c_two_hours": "how far ahead the tampered blocks are moved: two hours (7200 seconds)",
    "d_mtp": "List of timestamps -> median of the last 11 (the \"median time past\").",
    "c_mtp": "timestamps[-11:] = the last 11; np.median takes the value in the middle",
    "c_chain": "one block every 10 minutes, with some noise (from -120 to +120 seconds): real timestamps are not precise",
    "l_clean_mtp": "Median of the honest chain (s):",
    "l_header_mtp": "tampered  median (s)  shift (s)  inside the honest range?",
    "c_wstart": "where the window of the last 11 blocks begins",
    "c_copy": "copy of the honest chain: so every trial starts from scratch",
    "c_bad": "the tampered block shows two hours more",
    "c_inside": "is the median between the smallest and the largest honest timestamp?",
    "l_candidate": "New block with timestamp",
    "c_strict": "the rule: valid only if STRICTLY greater than the median",

    "l_procs": '"Alice", "Ben", "Chloe"',
    "c_procs": "the three computers (or people) in the conversation",
    "c_events": "each event: (name, who does it, type, message). They are in the order in which they really happen",
    "d_lamport": "List of events -> Lamport number of each event.",
    "c_counters": "one counter per computer, all at 0",
    "c_sent": "for each message, the counter it was sent with",
    "c_rule_receive": "receipt: one more than the larger of my counter and the one attached to the message",
    "c_rule_local": "any other event: the counter goes up by 1",
    "c_attach": "when sending, the message carries the counter with it",
    "d_past": "List of events -> for each one, the set of events that really precede it (\"before\").",
    "c_past": "event -> set of the events that precede it",
    "c_last_on": "the last event seen on each computer",
    "c_send_of": "the sending event of each message",
    "c_prev": "first link: the previous event on the same computer (with its whole past)",
    "c_recv_link": "second link: the sending of the message being received (with its whole past)",
    "c_causal_pairs": "all the pairs (x, y) with x before y",
    "c_concurrent": "pairs with no link in either direction: concurrent events",
    "l_header_lamport": "event  computer  type      Lamport",
    "l_causal_ok": "If x is before y, is the number of x smaller?",
    "c_all": "all() is true only if the check holds for every pair",
    "l_n_concurrent": "Pairs of concurrent events:", "l_of": "of",
    "c_example_conc": "an example of a concurrent pair with different numbers (next takes the first one that meets the condition)",
    "l_example_1": "Example:", "l_example_2": "and", "l_example_3": "are concurrent, but their numbers differ",

    "c_wall_offsets": "offset of each wall clock: Alice exact, Ben 5 seconds behind, Chloe 2 seconds ahead",
    "c_true_time": "each event happens one second after the previous one (1, 2, 3, ...)",
    "c_pairs": "the three messages: (name, sending event, receiving event)",
    "l_header_wall": "message  send time  receive time  receipt before sending?  Lamport",
    "c_flag": "by the wall clock, is the receipt before the sending?",
    "c_total_order": "total order: by Lamport number and, for ties, by computer (the index in the event)",
    "l_order": "Agreed order:",

    "c_position": "position of each event in the drawing: (true instant, computer row)",
    "c_lines": "one horizontal line per computer",
    "c_arrows": "an arrow from the sending to the receipt",
    "c_label": "name of the event and Lamport number, above the dot",
    "l_x_true": "true time (one event per second)", "l_t_lamport": "A conversation between three computers and Lamport numbers",
}

if __name__ == "__main__":
    nt_core.build(L, OUT)
