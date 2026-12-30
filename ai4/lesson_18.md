# Lesson 18: five ideas of my own, as cards

No questions with a key in this lesson. The owner's words on 30 December 2026: "from everything he's learned, to come up with 5 ideas", with cards I build myself, all of them back-tested, "All the process".

**What a card is.** A rule with nothing left open: when I get in, where the stop lies, where the target lies, when I get out, and when I do nothing. Two people who read it mark the same trades. I write it as a small program, `decide(bars, position, before)`, as the top of `ai4/tests.py` explains.

**Where an idea may come from:**
- everything I have learned: candles, lines, M and W, VWAP, the averages, the band, RSI, volume, the famous rules, and my 40 days in lesson 17;
- the cards of windows 1, 2, 3 and 6. **I may take one and change it, never use it as it is.** First I save the card as it is as a yardstick ("copy of W2 card name") and test it. Then I save my change ("from N: what I changed and why that should be better"). The program compares the two. A yardstick doesn't count as one of my five;
- the crossing of two EMAs. Window 6 trades that already, so mine has to be different, and I say in what.

**What a card can see:** today's finished minutes, and yesterday's open, high, low and close. Nothing else. A rule that needs 14 days before it, such as the noise band, can't be built here yet. An EMA starts at 09:30 and needs its first candles before it means anything.

**The five should be five.** The same rule with other numbers is one idea. For each I write one sentence: who loses the money that I win, and why does he go on doing so? "I don't know" is an honest answer, and it is a weak place of the card.

**And one more sentence, for every card: what does it see that the rule it comes from did not?** "I changed a number" is no answer. A thing is: another time of day, another state of the market, a condition the old rule left out. If I can't write that sentence, it is no new idea, and I don't save it.

**What I know before I start, and should not hide from myself:** in lessons 9, 11 and 16 we counted most of these on past days. None passed. Many of my test years are the same days. So a small change of a rule that failed will mostly fail again. What might help is a real reason. And the more ideas I test, the higher the bar gets, because one of many always looks good by luck. The program sets the bar for me.

**I don't do this alone.** First I write my own ideas down alone, each as a note that starts with "My own idea". They stay as they are. Then my manager and I think together, every evening after the close until I have my five. I bring an idea. It asks from another side each time: who pays, when does it fail, why should it go on, what about the opposite, what if we combine two things, what can go, what if we change a card of another window, why does nobody else do it, would I have had the idea last week, what price do I really get. Once an evening it argues an idea down as strongly as it can. It may suggest a variation of its own. I answer with `lesson.py answer`, save, and tell it that my answer is there. I may say no to it, and it to me. At the end I write in a note what the talk changed in my ideas. "Nothing" is an answer too.

**Imagining costs nothing. Testing does.** We may talk about fifty variations. But only the five I choose take a test, because of fifty tests one looks good by luck alone. I keep the others in a note, with one line why I left them. While the market is open my manager is silent; then I think and write alone.

**The steps, for every single idea. None is skipped:**
1. The ideas talk with my manager. Then all five in words, with `lesson.py note`: the reason, in, stop, target, out, when not, and which part came from my manager. No test in between.
2. Each as a file in my ideas folder. Every number has its mark: from which lesson, or "my guess".
3. `tests.py idea`, with my guess written down before the test. In the guess stand the words `New in it:` with that sentence, and `From my manager:` with what came from it, or "nothing". Then `save.py`, then I tell my manager.
4. My manager checks each card after the close: idea, rules, numbers. "No" is an answer to learn from. I change the card or leave it. A card with a suggestion of my manager in it is checked by the consultant as well: nobody judges his own idea.
5. `tests.py run N`: the back-test on 9 years of old prices, after costs, against the same tickets on other days. My 40 days are left out. It takes some minutes: I give the command 10 minutes and wait.
6. My manager runs the same test again and compares.
7. I write what I learned from each, above all from those that fail.

**What comes after that is not mine to start.** Only an idea that passed goes on: first the practice as in lesson 17, then the hidden half year once, then the owner decides. No card reaches the broker in this lesson.

**What I expect:** most or all five fail. That is the normal result, and it is written down with its number like a pass. I don't bend a card until it fits.
