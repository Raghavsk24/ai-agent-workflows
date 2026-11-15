# Observation of Gravitational Waves from a Binary Black Hole Merger

This 2016 paper from the LIGO and Virgo collaborations reports that on September 14, 2015, both LIGO detectors caught a gravitational wave, a ripple in space, that rose in pitch from 35 to 250 Hz and stretched space by 1 part in 10^21. It matched general relativity's prediction for two black holes spiraling together, merging, and the new one "ringing down" like a bell. Noise would fake it less than once in 203,000 years (over 5.1σ, standard deviations). The black holes, 410 megaparsecs (1.3 billion light-years) away, weighed 36 and 29 Suns; the final one, 62.

## I. INTRODUCTION

In 1916 Einstein found that his theory of gravity allowed waves: stretches and squeezes of space that travel at light speed, made by masses whose shape changes over time. He expected them to be tiny, and physicists argued over whether they were real until a 1957 conference at Chapel Hill. Also in 1916, Schwarzschild found a solution later understood as a black hole, an object so dense nothing escapes it, and in 1963 Kerr extended it to spinning black holes. Later came theories of how black holes vibrate, better two-body approximations, and numerical relativity, solving Einstein's equations by supercomputer, which made accurate predictions of merger signals possible. Black holes had been spotted through light from nearby matter, but never seen merging.

Indirect proof came from the binary pulsar PSR B1913+16, a pair of stars whose orbit, Hulse, Taylor and Weisberg showed, shrinks exactly as energy lost to gravitational waves predicts. Detection efforts began with Weber's metal bars in the 1960s, then cooled bar detectors, and then laser interferometers. By the early 2000s detectors in Japan, Germany, the U.S. (LIGO) and Italy (Virgo) ran jointly through 2011, and the far more sensitive Advanced LIGO began observing in 2015. The authors announce the first direct detection and the first observed black hole merger, which test gravity where it is strongest.

## II. OBSERVATION

The two LIGO sites, in Hanford, Washington and Livingston, Louisiana, recorded the event named GW150914 (gravitational wave, 2015-09-14). A quick search for any short burst flagged it within three minutes, and a later matched-filter search, which slides a library of predicted signal shapes along the data looking for a match, ranked it the strongest event in each detector. The signals arrived within the 10 milliseconds light needs between sites, with a combined signal-to-noise ratio (SNR), how far the signal stands above the background hiss, of 24.

Figure 1 shows the data from both sites, filtered to the detectors' best band of 35–350 Hz. The wave reached Livingston 6.9 milliseconds before Hanford, and shifting and flipping the Hanford trace makes the two match. A supercomputer prediction for a matching black hole pair fits the data, two independent reconstructions agree 94%, and what remains after subtracting the prediction looks like noise.

Only the two LIGO detectors were running; Virgo was being upgraded and Germany's GEO 600 was not sensitive enough. With two detectors, the source can only be placed within about 600 square degrees of sky.

The authors argue the signal must come from merging black holes. Over 0.2 seconds it climbs in about 8 cycles from 35 to 150 Hz, where it peaks, the pattern of two masses spiraling inward as they shed energy. The rate of that climb gives the "chirp mass", a combination of the two masses, of about 30 Suns, so the total is at least 70 Suns. To orbit 75 times a second, half the wave frequency, they had to be about 350 km apart, while their combined Schwarzschild radius, the size of their event horizons, is at least 210 km. Neutron stars, collapsed stellar cores, are too light, and a black hole with a neutron star would merge at a lower frequency. Only black holes fit, and the fading wave after the peak matches a new spinning (Kerr) black hole settling down. Figure 2 shows the full waveform and the pair's speed nearing half that of light.

## III. DETECTORS

Several detectors far apart help tell real waves from local noise, locate the source, and measure the wave's polarization, the direction in which it stretches space. Each LIGO site has one Advanced LIGO detector, a modified Michelson interferometer: a laser beam is split down two perpendicular 4-km arms, bounced off mirrors that serve as "test masses", and recombined. A passing wave lengthens one arm and shortens the other, so the difference in arm length equals the strain h times 4 km. That shifts how the returning beams overlap, so the light reaching the output tracks the wave.

Three upgrades make this sensitive enough. Mirrors in each arm form an optical cavity, a light trap that bounces the beam back and forth, multiplying the wave's effect by 300. A "power-recycling" mirror at the input sends light back in, raising 20 watts of laser input to 700 watts at the beam splitter and 100 kilowatts in each arm. A "signal-recycling" mirror at the output widens the range of frequencies the detector hears. The light comes from a stabilized 1064-nm infrared laser.

Figure 3 sketches the detector and plots its noise. Since waves pass freely through Earth, the detectors respond to most directions. Above 150 Hz the limit is shot noise, the random arrival of individual light particles, and below that a mix of other sources, with sharp spikes from calibration signals, vibrating suspension fibers and the 60 Hz power grid.

The mirrors must barely move on their own: ground shaking dominates at low frequencies and heat-driven jiggling in the middle. Each 40-kg mirror of fused silica, a very pure glass, hangs from a four-stage pendulum on glass fibers atop an actively stabilized platform, which together cut ground motion over ten-billion-fold above 10 Hz. Everything except the laser sits in ultrahigh vacuum, with the beam tubes below 1 micropascal, a trillionth of air pressure, so stray gas does not scatter the light.

Calibration, done by nudging the mirrors with a second laser's light pressure, is good to 10% in size and 10 degrees in timing, and is checked by injecting fake signals. Sensors at each site, including seismometers, microphones, magnetometers and a cosmic-ray detector, plus about 100,000 machine channels, watch for disturbances, with timing synced to GPS within 10 millionths of a second.

The detectors are 3 to 5 times more sensitive than the original LIGO in their best band of 100–300 Hz and over ten times more below 60 Hz. Since the reachable volume grows as the cube of sensitivity, these observations covered about ten times more space and time for such black holes than earlier searches.

## IV. DETECTOR VALIDATION

The authors next argue the signal was not a glitch. Both detectors had run steadily for hours and behaved as usual. Teams deliberately disturbed them with magnets, radio, sound and shaking, and found any outside disturbance strong enough to fake the signal would have shown clearly on the sensors. None did; disturbances that second could explain at most 6% of the signal, and nothing linked the two sites.

The data do contain noise transients, short glitches that do not follow a normal bell-curve pattern. Those visible in channels that cannot hear gravitational waves are removed, the rest are folded into the background estimates, and no glitches appeared at both sites at once.

## V. SEARCHES

The analysis covers 16 days of joint data from September 12 to October 20, 2015, part of a first observing run that ended January 12, 2016. Two independent searches found GW150914. One uses matched filtering with waveforms predicted by general relativity, and the other looks for any short burst with almost no assumptions about its shape. Their noise false alarms differ, but a strong black hole signal should trip both.

Each search keeps events seen at both sites within the travel time and gives each a score. An event's significance depends on the background, how often noise alone scores that high. That is hard to measure because the noise changes and is not bell-curve shaped, and no detector can be shielded from gravitational waves. Both searches use time shifts: they slide one detector's data by far more than the travel time, so any match is chance, and repeat. A real signal can then pair with noise and inflate the background, making the estimate cautious. Since noise varies with frequency and duration, events are sorted into classes and judged against their own class, with a penalty for checking several classes.

### A. Generic transient search

This search looks for extra energy appearing together in both detectors at frequencies up to 1,000 Hz, lasting up to a few seconds, without a model of the wave. It rebuilds the most likely common waveform and scores each event with a statistic, ηc, that combines how much signal energy both detectors share with how little noise is left after removing it, a measure of both strength and agreement. Events fall into three classes: C1 for known glitch shapes, C3 for signals rising in frequency, and C2 for everything else.

GW150914 scored ηc = 20.0, the strongest event of the whole search, and landed in C3, as a merger should. Against background equal to over 67,400 years of data, with a penalty of 3 for the classes, noise would produce such an event less than once in 22,500 years. The chance of even one such event during the run is below 2 in a million, or 4.6σ, as Figure 4 (left) shows.

Because the C3 rules filter out some background, the authors also run a looser version with just two classes, C1 and a merged C2 + C3. Here four background events reach ηc of 32.1 or more, giving a false alarm rate of once in 8,400 years, a probability of 5 in a million, or 4.4σ. Figure 4 plots candidate and background counts for both searches; its right panel shows the background tail caused by GW150914 itself pairing with shifted noise, and a second curve with those pairings removed. Two other burst searches also found the event with matching strength and properties.

### B. Binary coalescence search

This search looks for orbiting pairs whose members weigh 1 to 99 Suns, total under 100 Suns, and spin up to 0.99 of the maximum. Above 4 Suns it uses the effective-one-body method, which blends approximate orbit equations with black hole theory and supercomputer results. Its models assume spins line up with the orbit but still catch tilted spins for systems like this one. About 250,000 template waveforms cover the range.

For each template the search tracks the SNR and records its peaks. A chi-squared test, a standard check of how well data fit a model, compares the match across frequency bands, and poor fits lower the score. Both detectors must pick the same template within 15 milliseconds, the 10-millisecond travel time plus 5 for timing error.

About ten million time shifts give background equal to 608,000 years. GW150914 scored 23.6, above every background event, so only a limit applies: fewer than one false alarm in 203,000 years, a chance below 2 in 10 million, or 5.1σ. A second independent matched-filter search agreed.

With GW150914 confirmed and removed from the background, the next strongest event would occur by chance once every 2.3 years, and if real it would also be a black hole merger.

## VI. SOURCE DISCUSSION

To refine the rough search values, the team used several general relativity models with Bayesian analysis, a statistical method that turns data and assumptions into probability ranges. Table I lists medians with 90% ranges. The larger black hole's spin is under 0.7 of the maximum; the smaller's is poorly known.

| Parameter | Value |
|---|---|
| Primary black hole mass | 36 (+5/−4) M☉ |
| Secondary black hole mass | 29 (+4/−4) M☉ |
| Final black hole mass | 62 (+4/−4) M☉ |
| Final black hole spin | 0.67 (+0.05/−0.07) |
| Luminosity distance | 410 (+160/−180) Mpc |
| Source redshift z | 0.09 (+0.03/−0.04) |

M☉ is one Sun's mass, and redshift is how much cosmic expansion stretched the wave. The event radiated 3.0 Suns of energy (via E = mc²) and peaked at 3.6 × 10^56 erg/s, 200 Suns' worth every second.

The team ran three tests of general relativity. First, a merged black hole should be a Kerr black hole, set by mass and spin alone, and the final mass and spin calculated from the early inspiral matched those from the late ringdown. Second, letting the terms of the predicted waveform vary freely still gave the general relativity values. Third, if gravitons, the hypothetical particles carrying gravity, had mass, waves of different pitch would travel at different speeds. None did, capping the graviton mass at 1.2 × 10^−22 eV/c², better than Solar System and binary pulsar limits but not model-dependent galaxy-cluster and lensing ones. All three tests agree with general relativity.

The event proves black holes over 25 Suns exist and that black hole pairs form and merge within the universe's age, whether born together or paired up in crowded star clusters. Such heavy black holes need weak stellar winds, possible in stars with under half the Sun's metallicity, its share of elements heavier than helium. The authors estimate 2 to 400 mergers per cubic gigaparsec per year, and expect distant pairs to blend into a faint background hum.

## VII. OUTLOOK

Results for the full first run will follow. Advanced LIGO at full design sensitivity would detect events like this at three times the SNR, and Advanced Virgo, Japan's KAGRA and a planned LIGO in India would pinpoint sources much better.

## VIII. CONCLUSION

The authors conclude that LIGO detected gravitational waves from two merging black holes, matching general relativity: the first direct detection and the first observed black hole merger.

## ACKNOWLEDGMENTS

The authors thank the U.S. National Science Foundation for building and running LIGO and Advanced LIGO, and Britain's Science and Technology Facilities Council, Germany's Max Planck Society and the State of Niedersachsen for building Advanced LIGO and the GEO600 detector, with added support from the Australian Research Council. They thank Italy's INFN, France's CNRS and a Dutch research foundation for building and running Virgo and its EGO consortium. Further support came from agencies in India, Spain, the Balearic Islands, Poland, the European Commission, Britain, Scotland, Hungary, Lyon, Korea, Canada, Ontario, Brazil, Russia, Taiwan, the Leverhulme Trust, the Research Corporation and the Kavli Foundation, with computing resources provided by the NSF, STFC, Max Planck Society, INFN, CNRS and Niedersachsen.
