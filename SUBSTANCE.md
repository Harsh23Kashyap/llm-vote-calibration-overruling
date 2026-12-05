# Substance

## What an expert learns

On Overruling the 12 models' errors are correlated (mean pairwise phi 0.640), and ThriftLLM's independence-based PA overstates the accuracy of the sets it picks at 1e-4 USD per query by 0.046 (95% interval 0.027 to 0.067, n = 432), a gap that grows from 0.010 for single models to 0.046 for sets of 4 or more.

## Strongest objection

The overstatement may not matter for what ThriftLLM is for, which is choosing sets. At 1e-4 the chosen sets still answered 412 of 432 queries correctly, the count the paper reports. Selecting with the correlation-aware estimate gave 411 of 432, with 0 to 2 discordant queries per budget, too few to tell the two apart. So the result is a calibration error in the PA values; a selection error is not shown. It is also one 2-class dataset, run with this package's reimplemented selector rather than the authors' full ThriftLLM. The empirical control's own interval reaches 0.029, so a calibrated correlation-aware estimate was not shown either.

## Auditor verdict

Accept, not thin. The study tests an assumption the paper states (independent errors) with a protocol sealed before the test split was opened, a correlation-aware control on the same sets, a measured mechanism (phi 0.640), a separately written validator (16 of 16 checks) and a byte-identical rerun. The gap of 0.046 at 1e-4 has a lower bound of 0.027, above 0, and it grows with set size as predicted. The objection above stands and is stated wherever the result is: the evidence shows a calibration error in PA, not a worse choice of sets, on 1 dataset of 2 classes with a reimplemented selector.
