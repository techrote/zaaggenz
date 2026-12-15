# ZG-323 — Uptempo PCM and spectral-patterning pilot

Research-only companion to [#323](https://github.com/techrote/zaaggenz/issues/323). Separates signal measurements from claims about genre, timing perception, preference or physiology. No source clips, raw PCM, source file paths, full forensic fingerprints, private material, model API traffic, product/default changes or workflow changes are committed. Input files are supplied locally by a lawfully authorized user.

## Initial 59:54 continuous-mix scan

Native input 48 kHz stereo MP3, decoded locally with FFmpeg 9.0.1 to float32 stereo PCM without clamping and processed in memory (172,537,856 stereo frames; 3,594 complete one-second windows). 4,096-point Hann FFTs every 480 samples; calibrated one-sided window power, channels averaged in power rather than summed to mono. Ten-second rolling power, not an average of decibels. Per-file ebur128 with true peak, A-weighted relative level (not dB SPL), 100 Hz spectral-flux envelopes, geometric/arithmetic spectral flatness, and normalized Sethares-style roughness proxy using the strongest eligible spectral peak pairs in 82–7,000 Hz. The latter does not represent ISO roughness or observed perception.

| Measurement | Result |
|---|---:|
| Integrated / loudness range / true peak | −10.7 LUFS / 7.4 LU / +2.4 dBTP |
| Whole-mix RMS / sample peak | −12.60 dBFS / +1.96 dBFS |
| Median 1 s RMS / tenth–ninetieth percentile | −13.73 / −19.28…−9.27 dBFS |
| 25–80 / 80–250 / 250–2k / 2k–12k fractions of 25 Hz–12 kHz power | 55.2 / 9.5 / 20.7 / 14.6% |
| RMS vs roughness Spearman / 30 s block interval | +0.118 / [+0.039, +0.194] |
| A-weighted relative level vs roughness | +0.010 / [−0.058, +0.081] |
| Flatness vs roughness | −0.066 / [−0.149, +0.020] |

In illustrative 10 s passages at 44:40 and 45:40, mean one-second log RMS differs by 0.26 dB while the proxy rises from 0.00831 to 0.03169. A-weighted levels differ by around 1.1 dB and the spectra/arrangements differ, so this is **not** an isolated or level-matched stimulus pair. A louder example at 52:10 scores 0.00907. Intervals are 399 moving-in-time block resamples of this mix (non-overlapping 30 s blocks, drawn with replacement); not inference across tracks or people. Basic synthetic checks verified one-sided FFT power conservation, recovery of a 300 ms period (200 BPM), and the expected near-vs-distant tonal-pair ordering of the roughness proxy.

## Next measurement

Treat 60/120/240 BPM as nested candidate pulse periods of 1/.5/.25 s, not three competing “correct” tempos. Test this specifically on the locally available reference track discussed in #323, separately from the changing-tempo continuous mix. Compare slower bass/body anchors against upper-band activity within binary, triplet and displaced bins. A periodic envelope peak is not an independent polyrhythm or evidence about which beat a listener follows. Establish exact tempo and phase locally, compare with equal-duration time-shifted controls and distinguish persistent secondary accents from transient fills. No human listening result is claimed.

## Reproduce

Requires Python, NumPy, SciPy, Matplotlib, FFmpeg in PATH; measured with Python 3.14.7, NumPy 2.5.5, SciPy 1.18.1, Matplotlib 3.11.2. Create an empty output directory yourself and run `python analyze_pcm.py LOCAL_AUDIO OUTPUT_DIRECTORY` (inputs at least one minute; short final partial second is included in whole-file waveform/meter totals but omitted from per-second results). Keep generated JSON, CSV and graphs local and review them before sharing. If a different encoder/master is used, treat it as a new source observation.
