# Why Most Published Research Findings Are False

## Abstract

### Summary

Published findings are often overturned, and John Ioannidis argues that most are probably false. Whether a claim is true depends on the study's power (its chance of detecting a real effect), its bias, how many other studies chase the same question, and how many real effects exist among everything a field tests. Claims are less trustworthy when studies are small, effects are small, many relationships are tested with little preselection, methods are flexible, money or prejudice is involved, and many teams compete. His simulations suggest that for most study designs a claim is more likely false than true, and that in many fields claimed findings may simply measure the field's bias.

## Modeling the Framework for False Positive Findings

The author says research keeps failing to replicate because fields declare a discovery from a single study that reaches "statistical significance," usually a p-value below 0.05. A p-value is the chance of seeing results at least this striking if there were really no effect, so 0.05 means a 1-in-20 fluke. He defines a "research finding" as any relationship that crosses this bar, such as a drug that works or a risk factor for a disease, and sets aside negative results, which he says are also valuable.

He then builds a simple model, much like judging a medical test. Let R be the ratio of true relationships to false ones among those a field tests. Power, written 1 − β, is the chance a study catches a real effect, and α (0.05) is the chance it "finds" one that isn't there. A table of these four outcomes (true and false positives and negatives) gives the positive predictive value, or PPV: the probability that a claimed finding is actually true. It is the flip side of what Wacholder and colleagues called the false positive report probability, the chance that a significant result is a false alarm. A claim is more likely true than false only if power times R is greater than 0.05. Bias and repeated testing by many teams, he adds, push the PPV lower still.

## Bias

Ioannidis defines bias as any design, data, analysis or reporting choice that produces a "finding" when there shouldn't be one, and lets u stand for the share of analyses that get reported as findings only because of it. Bias is not bad luck: chance errors happen even in a perfect study, while bias comes from things like manipulating analyses or reporting only the results that look good. He assumes u is the same whether or not a relationship is real, since researchers can't tell which ones are. Unless a study's power is no better than 0.05, more bias always means a lower PPV, as his Figure 1 shows across power levels of 0.20, 0.50 and 0.80.

He grants that "reverse bias" can hide true findings, for example when large measurement errors drown a real effect in noise or a conflict of interest buries an inconvenient result. But he judges it less common, and shrinking as measurement improves, and says it can be modeled the same way.

## Testing by Several Independent Teams

Today dozens of teams often study the same question, yet some fields still judge each experiment in isolation and celebrate one team's discovery. More and more questions have at least one study claiming a positive result, and that study gets one-sided attention, while the negative studies are ignored. The more independent studies run, the more likely that at least one will cross the 0.05 bar by chance. Ioannidis shows (Table 3, Figure 2) that as the number of studies n grows, the PPV of a lone positive claim falls, unless power is below 0.05. Studies of unequal power lead to the same conclusion.

## Corollaries

From this model he draws six corollaries, with a worked example in Box 1.

First, the smaller the studies in a field, the less likely its findings are true, because small samples mean low power. Cardiology trials with thousands of patients are more trustworthy than research on molecular predictors, where samples are about 100 times smaller.

Second, the smaller the effects a field studies, the less likely its findings are true. Smoking raises the risk of cancer or heart disease 3 to 20 times, which is easy to detect; gene variants for diseases with many genetic causes raise risk only 1.1 to 1.5 times. If most real genetic or diet effects raise risk by less than 5%, he writes, those fields would be largely "utopian endeavors."

Third, the more relationships a field tests and the less it preselects them, the less likely its findings are true, because low pre-study odds drag the PPV down. Large phase III trials, the final big tests before a drug is approved, do better than hypothesis-generating work. Microarray studies, which measure thousands of genes at once, should have extremely low PPV.

Fourth, flexibility in designs, definitions, outcomes and analyses lowers the odds, because it lets researchers turn "negative" results into "positive" ones. Standardized reporting rules for trials and meta-analyses (studies that pool many studies) help. Clear outcomes like death beat invented rating scales, and standard methods such as Kaplan-Meier survival curves beat experimental ones like artificial intelligence, where only the "best" results get reported. Even randomized trials show selective outcome reporting.

Fifth, money and prejudice lower the odds. Conflicts of interest are common in biomedicine and poorly disclosed. Bias can also come from belief in a theory, loyalty to one's own results, or the need to publish for promotion or tenure, and powerful researchers may block opposing findings through peer review, the system where experts vet papers before publication. Expert opinion, he notes, has proved extremely unreliable.

Sixth, the "hotter" a field, the less likely its findings are true. Racing rivals, each team rushes out its most impressive positive results, and negative results become publishable only when they refute a famous claim. This back-and-forth is called the Proteus phenomenon, after a Greek sea god who kept changing shape. A study he cites found that the most extreme, contradictory results tend to appear early in genetics research but not in clinical trials.

These factors interact. Fields expecting small effects may run bigger studies, prejudice may thrive in hot fields, and heavy interest can sometimes improve standards.

### Box 1. An Example: Science at Low Pre-Study Odds

Imagine a genome-wide study testing 100,000 gene variants for links to schizophrenia, when only about ten are truly linked, each raising the odds by about 1.3 times. Then R is 10 in 100,000, or 1 in 10,000. With 60% power, a result that barely passes p = 0.05 raises the chance it is real about 12-fold, but only to 12 in 10,000.

If the researchers bend the study, for instance by dropping certain patients, running unplanned subgroup analyses, changing disease definitions or reporting selectively, with bias u = 0.10, the chance falls to 4.4 in 10,000. He notes that commercial "data mining" software even boasts of finding significant results this way. Even with no bias, if ten teams run the experiment and one gets a significant result, the chance it is true is just 1.5 in 10,000, barely above where it started.

## Most Research Findings Are False for Most Research Designs and for Most Fields

In this framework a PPV above 50% is hard to reach. His simulations (Table 4) show typical cases. A well-run, adequately powered randomized controlled trial (RCT, where patients are randomly assigned to treatment or control) starting from 50-50 odds is true about 85% of the time, and so is a meta-analysis of good RCTs. Small early-phase trials are right about one time in four, exploratory epidemiology (studies of disease patterns in populations) about one in five even when well powered, and research testing 1,000 false leads per true one almost never.

| 1 - ß | *R* | *u* | Practical Example | PPV |
|---|---|---|---|---|
| 0.80 | 1:1 | 0.10 | Adequately powered RCT with little bias | 0.85 |
| 0.95 | 2:1 | 0.30 | Confirmatory meta-analysis of good RCTs | 0.85 |
| 0.80 | 1:3 | 0.40 | Meta-analysis of small inconclusive studies | 0.41 |
| 0.20 | 1:5 | 0.20 | Underpowered, well-performed early RCT | 0.23 |
| 0.20 | 1:10 | 0.30 | Underpowered exploratory epidemiology | 0.12 |
| 0.20 | 1:1,000 | 0.80 | Discovery research with massive testing | 0.0010 |

The table shows that only large, careful trials beat a coin flip.

## Claimed Research Findings May Often Be Simply Accurate Measures of the Prevailing Bias

Ioannidis argues that much of modern biomedical research works where the odds of true findings are very low, and asks us to picture a "null field" with nothing real to find. History, he says, shows such fields have existed. Without bias, results in such a field would scatter randomly around zero, so any pattern that departs from chance would measure only the field's bias.

His example: suppose no nutrient affects the risk of a certain tumor, yet studies link 60 nutrients to it, each raising risk 1.2 to 1.4 times. Those numbers measure nothing but bias, and among null fields the ones claiming the biggest effects are the most biased. A few true findings would not change the picture much.

This flips how we read results. Researchers have long cheered large, highly significant effects as discoveries, but he says these may more often signal large bias and should prompt a hard look at what went wrong. Scientists will resist calling their own field null, but new evidence or technology may eventually dismantle it, and measuring bias in one field can show how much bias exists in similar ones.

## How Can We Improve the Situation?

Ioannidis admits the truth can never be known with full certainty, but offers ways to raise the odds that a finding is true.

First, better-powered evidence, such as large studies or low-bias meta-analyses, gets closer to the truth. Big studies can still be biased, though, and can't be run for the millions of questions being asked. He says they should go to questions whose pre-study odds are already high, so a positive result is close to definitive, and to tests of major ideas, where a negative result could refute a whole field. Running them for narrow goals like marketing a drug is largely wasted, and very large studies can make a trivial effect look significant.

Second, since many teams study each question, what matters is the whole body of evidence, not one team's significant result. Tougher standards and less prejudice would help, though that takes a change in mindset. Registering studies before they start, already done for randomized trials, could help, but is hard for exploratory research; registering data collections or networks of researchers may be more practical, and others could borrow the trial habit of writing a plan and sticking to it.

Finally, rather than chasing significance, researchers should estimate R, the odds that what they test is true, before running an experiment, and large, low-bias studies should recheck established findings. He suspects several "classics" will fail. Since most discoveries will still come from low-odds research, a single study's significance tells only part of the story: it is usually impossible to know how much data dredging (searching data until something looks significant) came first. Rough, even subjective, guesses about R, informed by neighboring fields, would still help put claims in context.
