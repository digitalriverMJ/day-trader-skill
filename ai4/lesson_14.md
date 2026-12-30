# Lesson 14: risk

**Why this lesson.** Thirteen lessons have found hardly anything that says where price goes. What I can decide is how much I lose when I'm wrong. This lesson is mostly sums. They are true without any market.

**What the teachers say.** "Most accounts don't blow up because of bad analysis. They do because of bad risk control." [1] A method "can't force us to take the loss" [2]. And of a man who stopped too early: "Most traders never see trade eight" [3], the one that would have paid.

**My limits, as the owner approved them.** Stop 0.30% to 2% away in QQQ, 0.90% to 3% in TQQQ. At most 100 dollars at risk in a trade. At 100 dollars lost the day is over (300 until 30 December 2026; the owner made it smaller). At most 3 trades the same way at once. No new trade after 15:30, everything closed at 15:54. Paper only. **I may never change one of them, not even for a good idea.** The program holds them; I must understand them. The stop limits of QQQ and TQQQ don't stand in the ratio of one to three. That is so on purpose and is the owner's decision.
**What my program really does with them:** 100 dollars is the outer border. It plans about 50 dollars at the stop, the target is at least twice the stop, I trade one share only until my first trade was opened and closed without a fault, and nothing opens before 09:50. In the sums and tests here I reckon with the border, 100.

**The words.**
- **The risk of a trade, 1R:** what I lose if the stop is reached. Shares times distance to the stop. A win of 2R is twice that.
- **The position:** shares times price. That is something quite different from the risk.
- **The share of right ones that is enough:** where wins and losses cancel out.

## The sums

**1. How many shares?** 100 dollars divided by the distance to the stop in dollars, rounded DOWN.

| | Price | Stop | Distance | Shares | Position | Loss at the stop |
|---|---|---|---|---|---|---|
| QQQ | 680 | 0.30% | 2.04 | 49 | 33,320 | 99.96 |
| QQQ | 680 | 1% | 6.80 | 14 | 9,520 | 95.20 |
| QQQ | 680 | 2% | 13.60 | 7 | 4,760 | 95.20 |
| TQQQ | 54 | 0.90% | 0.486 | 205 | 11,070 | 99.63 |

The cost comes on top; it isn't inside the 100 dollars.

**A near stop doesn't make the trade smaller. It makes the position larger.** With a stop at 0.30% there are about 33,000 dollars in the market, more than 330 times the risk. If price jumps over the stop by 1%, I lose about 333 dollars more than planned.

**2. How often must I be right?** 1R at risk, a win of 2R: one win pays for two losses. So 1 in 3 is enough, 33.3 of 100, before costs. In general: 1 divided by (1 plus the win in R). Win of 1R: 50 of 100. Win of 3R: 25.
**"Right 70 of 100" says nothing alone.** With wins of 0.4R one needs 71.4 of 100.

**3. What does the cost take?** Costs belong to the position, not to the risk. In this course we took off 0.02% of the position, for in and out together. With the stop at 0.30% that is 0.02 / 0.30, a fifteenth of the risk, on every trade. With the stop at 1% a fiftieth. Then 1 in 3 becomes 35.6 of 100 at 0.30%.
**TQQQ:** it moves about three times as far, so the stop is three times as far and the position a third. The same 0.02% then takes 0.02 / 0.90, a forty-fifth of the risk: a third of the share in QQQ.
**But is 0.02% right? The real quotes turn this picture round.** We looked at real quotes on one day, 12 each at 09:33 and at 12:00. The gap between buying and selling price: QQQ 3 to 4 cents in the morning, 1 to 2 at noon; TQQQ 1 cent both times. For 49 shares of QQQ at noon that is about 0.50 to 1 dollar, for 205 shares of TQQQ about 2. So QQQ was clearly cheaper than our 0.02%, which would be 6.66, and TQQQ about as dear as it. **For the same risk QQQ was then the cheaper of the two, not TQQQ:** many shares, and one cent on each. So I don't choose TQQQ because of the cost. One quiet day, few quotes, and no slip counted. It is a hint, not a number to build on. So I show both, for QQQ with the stop at 0.30% and a target of 2R:

| Cost, in and out | Part of the risk | 1 in 3 becomes |
|---|---|---|
| 0.02%, our careful number | a fifteenth | 35.6 of 100 |
| 0.003%, the dearer of the noon quotes, no slip | a hundredth | 33.7 of 100 |

The truth for a quiet hour lies between them, on a wild day perhaps beyond the first. I reckon with 0.02% until we know better.

**4. The day.** 100 dollars are one full loss, or two of the usual 50. It is dollars that count, not the number: after losses of 50 and 20 there are 30 left. A new trade may risk no more than what is left.
**Open trades are taken off too.** 20 lost and one trade open with 50 at risk: 30 are left. Two trades with 50 each are the whole day, and the same way they fall together. My program takes off the full risk of every open trade and also counts what they are losing at the moment, so it is rather too careful than too bold. **It counts from the best point of the day**, open trades included. The owner decided that on 30 December 2026: up 400 and back to 300, the day is over, with 300 kept. So a win brings back what was lost before it, and never gives more than the 100. Is an open trade ahead, the program takes off the whole way from here back to its stop, not only the risk I planned. So a trade that is more than about 50 ahead leaves no room for a new one until it is closed. The best point comes from the broker's own values, minute by minute. Can the program not see them, it opens nothing new; getting out always works.

## Luck, exactly

These numbers are calculated, not measured. Nothing but luck is in them. In this course nearly everything else is counted and could come out differently on other days. This part can't: it is arithmetic with one right answer.

**At least one row of losses within 100 trades:**

| Right in 100 | 5 in a row | 8 in a row | 10 in a row |
|---|---|---|---|
| 35 | 99.5 | 69.0 | 36.8 |
| 45 | 92.0 | 30.7 | 10.1 |
| 55 | 64.7 | 8.4 | 1.7 |

One teacher says that at 40 of 100 ten losses in a row are "over 40% likely" [4]. In how many trades? In the sentence we have, that is missing. In 100 trades it is 20.5, in 1,000 it is 91.5. **A row of losses without the number of trades beside it says nothing.**

**A real edge can look like none.** Right 55 of 100, wins as large as losses. Chance of standing below zero all the same: after 20 trades 24.9 of 100, after 60 trades 18.2, after 200 trades 6.8. A teacher says of the first: "One time out of four" [5]. He is right.
**And no edge can look like one.** With pure luck, 50 of 100, one is right in 12 or more of 20 trades about 25 times in 100: just as often as the real edge stands below zero.
Until an edge of 55 in 100 stands out from luck at 2 times luck, it takes 400 trades on average; half of the time it takes more. At our mark of 3.5 times: 1,225. At three trades a day that is more than a year and a half.
So: five losses in a row don't prove that an idea is broken, and five wins don't prove that it works.

## What stop and target do on real candles

Now counted. The entries have NO idea in them: at every full and half hour from 10:00 to 15:30, once long and once short. Out at the stop, at the target or at 15:50. If one candle holds both, it was the stop. QQQ, 5 minutes, 867 days [M]: 11,928 trades in the first half, 8,880 in the second. The trades overlap, so luck is counted by days.

| Stop | Target | 2023 and 2024: right in 100 | average | 2025 to June 2026: right in 100 | average |
|---|---|---|---|---|---|
| 0.3% | 1R | 49.8 | -0.000% | 49.8 | -0.001% |
| 0.3% | 2R | 42.9 | +0.005% | 42.9 | +0.002% |
| 0.3% | 3R | 41.3 | +0.004% | 41.3 | +0.002% |
| 0.5% | 1R | 49.9 | -0.000% | 49.8 | +0.000% |
| 0.5% | 2R | 46.8 | -0.001% | 46.6 | -0.002% |
| 0.5% | 3R | 46.6 | -0.000% | 46.1 | -0.003% |
| 1% | 1R | 49.9 | +0.000% | 49.8 | +0.000% |
| 1% | 2R | 49.6 | +0.002% | 49.2 | -0.004% |
| 1% | 3R | 49.6 | +0.003% | 49.2 | -0.002% |

Before costs. **Stop and target move the share of right ones. The average stays at nothing**, and then the cost comes off. No row is more than 2.3 times luck away from zero.
Honestly: at 1R that has to be so. The long trade's stop is the short trade's target, so the two cancel out. At 2R and 3R it didn't have to be so, and it was so all the same.
Why are the right ones at 2R not 33 but 43 to 50? Because many trades reach neither stop nor target before 15:50 and end somewhere in between. With the stop at 0.3% and 2R that was 43 and 46 of 100, at 0.5% 68 and 69, at 1% 93 and 91.
**So 43 is not the number for "1 in 3".** Whoever puts it in gets 0.43 x 2R minus 0.57 x 1R = +0.29R and thinks the zero in the table is a mistake. It isn't: most of the 43 didn't win 2R, they were only a little ahead at 15:50. **With a stop and a target the share of right ones says nearly nothing. Only the average decides.**

**"Move the stop to the entry, then nothing can happen to me."** The same trades, stop 0.5%, target 2R; as soon as price was 1R ahead, the stop went to the entry.

| | 2023 and 2024 | 2025 to June 2026 |
|---|---|---|
| Losses turned into zero | 362 | 285 |
| Winners turned into zero | 334 | 232 |
| Average before / after the change | -0.001% / -0.002% | -0.002% / -0.001% |

It feels safer. It saved 28 more losers than it killed winners in the first half and 53 more in the second, **and the average still didn't move.** One trader called just that "the biggest mistake of the week" [6]. On average it was neither a mistake nor a help.

**Adding to a loser.** At half the way to the stop the same number of shares once more; the stop stays where it is.

| | 2023 and 2024 | 2025 to June 2026 |
|---|---|---|
| Right in 100, without / with adding | 46.8 / 50.7 | 46.6 / 50.2 |
| Average, without / with, in percent of the first position | -0.001% / -0.006% | -0.002% / -0.002% |
| Largest loss of one trade, without / with | 1R / 1.5R | 1R / 1.5R |

**More often right, and no better.** That is the trap: the share of right ones praises the mistake. My 100 dollars would have become 150.
Then one trade after the other, as I would trade: the next one only at the full or half hour after the last is closed, one direction all day. 867 days, each once long and once short, makes 1,734 trading days on paper. Days that lost 3R or more: **52 without adding, 155 with.** The worst day: 8R without, 13R with, that is 800 and 1,300 dollars. With a day limit both would have ended near it. That is what it is for. (Counted with 100 dollars a trade and the old limit of 300 in mind; for the new one we have no count yet.)

**Would the fourth trade have been better?** After three losses in a row, one after the other as above, the fourth was right in 33 to 48 of 100. Only 21 to 33 cases in each group: too few to judge. We had first counted it with overlapping trades and got 7 to 14 right of 100; that was a mistake of the count, not a find: trades that overlap share the same fall. **So the day limit is not a forecast that the fourth loses.** It cuts off the worst days, whether they came from bad luck or from me. And it protects me from myself, when I want it back.

**Through the stop.** Of the 20,808 trades with a stop of 0.5% and a target of 2R, both halves together, 5,169 ended at the stop. Of these 5 opened beyond the stop, at most 0.01% further. So "at most 100 dollars" nearly holds, for one reason: I'm out before the close. Overnight price can jump over any stop. And one thing our candles don't show: how much worse the price inside the candle is on a wild day. **The stop is a plan, not a promise.**

![lesson 14](lesson14.png)

**Left:** the same trades, more or fewer of them right, and the average stays on the line. **Right:** 200 traders with the same real edge of 55 in 100. After 60 trades about one in six is still below zero.

## How I use it

Before every trade five sentences, each with its number: where the stop is and why just there; how many shares; what I lose there in dollars; what is left of the day; how often this must be right to pay for itself. If I can't fill one of them, there is no trade.
**I put the stop where the idea is wrong, and the shares follow from it.** Never the other way round. If the right place is outside my limits, the trade is not for me.
**What I never do:** move the stop away, add to a loser, take a larger one after a loss "to get it back", take one after the day is over.

**What this doesn't settle.** Which idea is worth a risk at all. How large the slip is on wild days. Whether 100 a trade and 100 a day are the right amounts: that the owner decides, not I.

**Use it today,** after the close, on paper only, with no order: QQQ's price is the open of the 5-minute candle of 12:00, from the look-up. I put a stop 0.50% below it. If one candle holds both, it was the stop. I reckon with 100 dollars at the stop, not with the 50 my program plans. How many shares, what position, what loss at the stop? What share of right ones would I need for a target of 2R, without costs and with 0.02%? Did the day reach the stop or the target by 15:50?

**Sources.** [1] FXStreet, "Why Traders Blow Accounts", at 0:20. [2] Mark Douglas, "Mind over Market", at 6:13. [3] "Losing Streak in Trading: Is Your Setup Broken or Just Unlucky?", at 0:20. [4] The Trading Pit, "You need to know this about losing streaks", at 2:59. [5] Gianluca Bruni, "Before I Trust Any Trading Strategy, I Check These 2 Numbers", at 0:22. [6] "I Lost $22,000 Trading Futures", at 3:29. All are Reported: read as the video's words, without its pictures. [M] = Measured by the desk.
