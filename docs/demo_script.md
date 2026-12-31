# Five-minute demo

**Before you start:** open the site once so the server is awake, then keep the home page and `/check` in two tabs.

| Time | Show | Say |
|---|---|---|
| 0:00 | Home page, beans pouring in | "This delivery is declared Dermason. A manager must decide if it is pure enough. Which beans don't belong?" Let someone pick three and tap them. |
| 0:45 | Scroll slowly through the scan | "The tool uses 16 measurements per grain. Here is how our picks did." Read out the score. |
| 1:30 | Lanes, then the verdict | "It misreads some good beans, so it corrects the count for its own error rate. The highest likely purity is 87%, so it advises reject. The expert checks 94 beans, not 400." |
| 2:15 | `/check`, Pure Seker | "A pure lot. 27 beans were flagged, yet the lot is accepted, because the correction expects those mistakes." |
| 2:45 | Horoz with an unknown bean | "These giant beans are made up. The tool was never taught them, and it notices." Point out the purple beans. |
| 3:15 | Upload any file that is not a sample | "Bad files get a plain message, never a wrong answer." |
| 3:35 | How well it works | "Targets were fixed first, then tested once. Five are met and one needs people. Barbunya is the weak spot: 86% coverage, and few pure lots accepted." |
| 4:15 | Is it worth it? | "With our guesses it loses ₱365 a lot against a perfect expert. If an inspect only means one hand check, it saves ₱136." Press the button. |
| 4:45 | Close | "All lots are simulated. The next step is to run it beside an expert, with no effect on decisions." |

**Likely questions**

- *Why not reject automatically?* Errors would fall on growers, and unevenly by variety.
- *Why does Barbunya do badly?* The model reads about 6% of Barbunya grains as Cali, so its purity range is wide.
- *Can it find any unknown bean?* No. One shaped like Sira or Cali usually passes.
