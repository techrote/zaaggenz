# 60 / 120 / 240: nested pulse and spectral accents

**Result:** the reference's low-band rise envelope has separate recurrence peaks almost exactly at **1.00, 2.00 and 4.00 Hz**, with **4.00 Hz strongest across the whole local file**. It is reasonable to count this material as 60, 120 or 240 depending on which level you track. It is not evidence of three independent rhythms, or of the best perceptual tactus. A once-per-second pulse train with sharp edges has a 4 Hz harmonic anyway; this was checked in a synthetic control.

## Sources and independence

A local 3:52 MP3 edition of CareLexX's *1 Kick A Second*, not asserted to be byte-identical to the earlier registered WebM, and the separate local 59:54 continuous mix analyzed in [the first pass](README.md). No audio, source bytes, locators, filenames, hashes or granular derived timelines are committed. These recordings have many sections but are only two items. No listening, annotations or human movement study. "Held-out" below means time within the same item, not generalization across different music.

`nested_pulse.py` streams stereo float32 at 24 kHz, uses a centered 2,048-point Hann FFT every 10 ms, averages channels in power instead of summing them, and computes positive changes in log band power. Bands: 25–80, 80–250, 250–1,000, 1–4 kHz, 4–10 kHz. Global modulation peaks use the complete low-band rise envelope; values near a nominal rate are reported as such, not evidence of tempo precision below the window/search resolution. Per non-overlapping 16 s block, the first half estimates phase at 1 Hz from low rise; the second half tests phase-aligned low rise and upper events against fixed grids. Dense-grid comparison uses 99 fixed-seed phase rotations of each held-out block, **same density and ±26 ms tolerance**. No grid is chosen from the held-out upper events. The “slow anchor” measure is the real projection onto the calibrated phase, divided by total positive low rise. A fixed 1 Hz test is intentionally ill-suited to a DJ mix with changing clock rates; the mix is a comparison, not a negative genre sample.

## Scorecard

| Measurement | 1 Kick A Second (local MP3) | Continuous mix |
|---|---:|---:|
| Eligible 16 s blocks | 14 | 224 |
| Held-out slow in-phase score > 0.10 (exploratory threshold) | 9 | 21 |
| Median held-out slow in-phase score | +0.131 | +0.010 |
| Strongest low envelope periodicity | 4.00 Hz | 3.33 Hz |
| Low-anchor score, lowest / highest upper event-density quartiles | 0.085 / 0.112 | 0.020 / 0.011 |
| Upper event density vs slow-anchor score, Spearman | +0.12 | +0.03 |

The reference also shows low-envelope modulation peaks near **0.75, 3, 6 and 8 Hz**. The full mix's low-rise envelope instead has prominent peaks near **3.33, 2.67 and 5.67 Hz**. Sidebands, harmonic multiples, different sections/track tempos and independent rhythms can all create extra peaks. None of these alone establishes triplets, syncopation, a polyrhythm or a fake-out.

### Spectral direction within one second

In the reference's nine anchor-positive blocks, the normalized 1 Hz component is **21.2%** of low-band rise but **19.6%** of upper rise; at 4 Hz these are **17.5% vs 26.4%**, and at 8 Hz **15.9% vs 34.5%**. These percentages are normalized modulation magnitudes (not mutually exclusive energy shares), averaged within the gated blocks. Across 24 bins of the fitted slow phase, the most active bins are 1 and 3 in the two low bands, and 20 in all three bands above 250 Hz. On the cyclic second, band 20 precedes band 1 by about **0.21 s**. This is an aggregate upper-before-body contour with approximately 42 ms display bins, **not** a fixed kick time offset, a source separation result, or a listening claim. The density split does not show erosion of the slower anchor when upper events multiply, but two small and potentially section-confounded groups cannot prove a fallback benefit.

### The falsification: “hard to miss a beat” can happen by chance

| Fixed grid | Actual upper-onset hit rate, all reference blocks | Phase-rotated control | Excess on the 9 slow-anchor-positive blocks |
|---|---:|---:|---:|
| 60 BPM (one position/s) | 4.3% | 5.3% | −0.4 pp |
| 120 | 7.6% | 10.6% | −1.1 pp |
| 240 | 17.7% | 21.5% | +0.4 pp |
| 480 (straight binary subdivision of 240) | 38.2% | 42.4% | +2.7 pp |
| 720 (ternary subdivision of 240) | 68.1% | 62.6% | +0.8 pp |

This particular grid estimator does **not** establish that upper accents are consistently drawn to the common fixed phases. More grid lines alone give more hits; at 12 per second, ±26 ms covers about 62% of a second before examining audio. A leading or lagging contour can also miss a narrow absolute grid while still being musically meaningful. The result leaves the *nested anchor* hypothesis plausible while narrowing the stronger *upper events land on the shared grid* hypothesis. Next test: preserve identical kick/slow-anchor timing and onset counts, shift only the upper texture relative to it, then compare tap/movement stability and whether a listener can recover the bar after an intentional fake-out. Estimate a separate fast offset in first-half calibration before testing it on new bars; map triplet vs duplet with equal-density controls rather than awarding the denser grid an automatic win.

## Reproduction

`python nested_pulse.py LOCAL_AUDIO OUTPUT_JSON` (start with at least 16 s, never commit the generated by-window JSON unless an aggregate-only review explicitly permits it). Same NumPy/SciPy/FFmpeg environment as first pass. Synthetic checks: a genuine 4 Hz sequence lacks the 1 Hz component present in the 1 Hz impulse control; both have a 4 Hz peak; 250 ms phase-matched grid recovers all events, a 125 ms shift recovers none; 12-grid random phase covers approximately .624 at ±26 ms. No new product code, CI or data-sharing changes.
