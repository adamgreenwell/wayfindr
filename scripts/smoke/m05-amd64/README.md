# AMD64 M05 metadata and pull failures

The main-only workflow exercises the published metadata-refusal and uncached
pull-refusal paths, followed by an ordinary restore on a separate fresh VM.
The default `store: both` dispatch keeps the classic and containerd jobs.
Choosing `store: classic` or `store: containerd` runs only that store on its
own fresh source and restore guests. The artifact name remains store-specific.

The first [AMD64 run](https://github.com/adamgreenwell/wayfindr/actions/runs/47753296186)
produced no public case artifact. A later bounded terminal/capture diagnostic
was merged in [PR #1397](https://github.com/adamgreenwell/wayfindr/pull/1397).
A single-store rerun is diagnostic until its public case, distinct-VM restore,
independent review, evidence PR, and separate merged-main CI all pass. Neither
selection nor a passing job alone adds a matrix cell.
