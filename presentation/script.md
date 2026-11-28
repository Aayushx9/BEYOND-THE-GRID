# Presentation script (about 6 minutes)

**Slide 1: Beyond the Grid**

Good morning. Formula 1 looks like a driver's sport. The commentary is full of heroes who made the difference. So here is the question I wanted to test with data: what actually determines where a driver finishes, and do some drivers really outperform what their situation predicts? I called the project Beyond the Grid, because the starting grid is only where the answer begins. This chart shows the 2026 Singapore Grand Prix, using the official grid and classification. Each row is one driver, the ring is where they started and the red dot is where they finished. Over the next six minutes I will show what the data supports, what it does not, and where I have to be careful.

**Slide 2: The question**

Start position matters. Across 4,581 starts, the grid explains about 39 percent of the variation in finishing position, and pole converts to a win 53 percent of the time. That leaves a lot unexplained, even though the grid is the strongest single clue and the right baseline to beat. Four things interact here: the driver, the car, the circuit, and what happens during the race. The goal was to separate them with honest validation instead of a good story, and to say clearly where the data cannot answer.

**Slide 3: The data**

The data is the open F1DB dataset, covering 2014 to 2024: 228 Grand Prix, 4,581 driver starts, 59 drivers and 21 constructors. Before analysing anything, I audited it against the original Ergast database. All 4,626 driver-race rows from 2014 to 2024 matched, with identical points and constructors. The 2025 and 2026 seasons are not row-verified, so they stay out of every descriptive analysis, and 2025 is used only as a test year. Every feature uses only information from before the race, and a test enforces that. One limit I should be upfront about: this dataset has no safety car or weather data, so chaos is measured through retirements.

**Slide 4: Expected vs. actual**

First, expected versus actual. I validated season by season, always training on earlier years only. Predicting that a driver finishes where they start gives an error of 5.00 positions. A fitted line gets 4.51, but its typical error does not improve, only the large misses. Adding how strong the car has recently been drops the error to 4.26, an improvement of 0.25 positions with an interval that excludes zero, and the conclusion holds in a stricter setting where nothing from the predicted season is used. On the single 2025 test season the direction is the same, but the interval is wide, so one season cannot prove it alone. That season is a frozen-specification test, not a never-seen one, because I had observed those results in earlier iterations, and it is only partly verified. Driver history and circuit history added practically nothing, and gradient boosting did worse than the simple model. For drivers, after a multiple-comparison adjustment only 1 stays clear of noise: Lewis Hamilton.

**Slide 5: Driver vs. machine**

Next, driver versus machine. Teammates share a car, so comparing them removes much of the machinery. I used a mixed-effects model that splits the variance into team and season, driver, and noise. For race finishing position, the team and season explain 34 percent and the driver explains 5. In qualifying it is 34 against 4. That does not make drivers irrelevant. The best have clear edges over their teammates, and Alexander Albon has the largest in qualifying. But differences between teams are larger than differences between drivers. For positions gained relative to the grid, almost nothing is stable at all. It is mostly noise.

**Slide 6: Circuits and chaos**

Now circuits and chaos. Circuits are often said to have personalities, so I tested that. The grid-to-finish slope runs from 0.50 to 0.74, but a permutation test says that spread is within chance, with a p-value of 0.20. Turns, length and street layout do not explain it either. There is a small excess of driver and circuit pairs beyond season noise, but no single specialist claim is reliable. Chaos is different. Each incident retirement adds about 0.27 places of shuffling. When three or more drivers crash out, cars starting outside the top ten score 17.9 points on average, against 9.5 in a clean race. I checked the retirement result with year effects, so changes in field size and points rules do not drive it. These are associations measured through retirements only.

**Slide 7: The takeaway**

To finish. One, the grid sets the baseline but leaves most of the result open. Two, the car is the variable that improves predictions, and driver history is not. Three, circuit reputations are weaker than they sound, and retirements reshuffle the order. The limits: no safety car or weather data, teammates are not identical, and the one-season final test is noisy. Accuracy mattered more to me than a long list of findings, so I kept only what survived the checks. If I had one more week, I would add safety car and weather data from timing feeds. Thank you. I am happy to take questions.

*Word count: 820*
