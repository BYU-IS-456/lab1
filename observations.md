# Lab 1 observations

Name:

Answer each question in a few sentences, under its heading. Paste output where it helps (a line from a scoring run, a row of `runs.csv`), but keep it short.

## Part 1 — The task and a first look

### 1. Read the three decisions and the reasons the model gave. Do they look right? How sure are you, and what would you have to do to be sure?


### 2. Work out C-07 yourself from the policy. What's the right decision? Did the model get it? (Hint: the tolerance is 5% of the PO **or** $500, whichever is smaller.)


## Part 2 — Write the test set first

### 3. On how many of the ten cases did the two of you disagree? Pick one. Who was right, or is the policy unclear?


### 4. For a case where the policy is unclear, what should happen to it: fix the label, fix the policy, or drop the case? Why?


### 5. If two people who read the policy disagree on some cases, what's the highest score you should expect from a model? What does a score of 100% mean?


## Part 3 — Get an answer your code can check

### 6. What's your baseline score for the decision, and for decision plus reason? Why track both?


### 7. Look at the misses. Are they spread evenly, or is the model bad at one kind of case? Which kind?


### 8. If the model answered `pay` for every single case, what would it score on your test set? What does that tell you about your baseline?


## Part 4 — Improve the prompt against the score

### 9. Paste your `runs.csv`. Which single change helped most? Did you expect that one?

```csv
(paste runs.csv here)
```


### 10. Find a change that fixed at least one case and broke at least one other. What happened? How would you have noticed without the test set?


### 11. What did `--facts` do to your score, before and after you changed the prompt to use it? If you tried `--think`, what did it do to the score, the time and the output tokens? Which would you use for 5,000 invoices a month?


### 12. When you ran the same prompt twice, did the score change? By how much? How big does an improvement need to be before you believe it?


### 13. How did your holdout score compare with your own test set's score? Give one reason they might differ. (You've seen this idea in IS 455.)


## Part 5 — Same test, bigger model

### 14. Fill in the comparison table: score, time and tokens for each model you ran.

| Model | Decision | Decision + reason | Time | Tokens in | Tokens out |
|---|---|---|---|---|---|
| qwen3:1.7b (your best run) |  |  |  |  |  |
|  |  |  |  |  |  |
| ChatGPT |  |  | n/a | n/a | n/a |


### 15. Look up the current price per million input and output tokens for the hosted model you used. Using the token counts from your local run, about what would 20 cases cost? What about 5,000 invoices a month?


### 16. Which cases did the bigger model still miss? Are they the same ones you and your teammate disagreed about?


### 17. Summit Ridge wants to use this for real. Which model would you recommend, and what would you tell them about the invoices it gets wrong?


### 18. In two or three sentences: why write the test set before the prompt? Use the words *score*, *change* and *holdout*.

