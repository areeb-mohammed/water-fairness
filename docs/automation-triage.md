# Triage a nightly regression

Run this automation when a Water Fairness issue with a title beginning “Nightly regression” opens.

Read the issue and check the workflow log. Reproduce the failing command at the issue's revision. Compare its outputs with the tracked evidence. Locate the first commit or source data change that explains the difference.

Prepare a focused fix and a regression test on a separate branch. Run the failing command again, then make check and make results. Open a pull request linking the issue and recording the observed before and after values. The author reviews and merges the fix.
