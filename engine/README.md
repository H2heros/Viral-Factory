# Video engine integration

## Initial candidate

[Meituan LongCat-Video](https://github.com/meituan-longcat/LongCat-Video) is the initial candidate to evaluate. This repository does **not** vendor or reproduce its source code.

## Required review before integration

1. Inspect the upstream repository at a specific commit.
2. Read the exact LICENSE and any notices for the code.
3. Identify the license and terms for every model checkpoint/weight file separately.
4. Check commercial-use, redistribution, attribution, and acceptable-use conditions.
5. Record the upstream URL, commit hash, model revision, and review date.
6. Test the documented inference path on known hardware before writing an adapter.

## Integration strategy

Prefer a thin adapter around the upstream project rather than copying its implementation into this repository. Keep large model weights out of Git; use the upstream's official download procedure and document checksums and revisions.

No claim is made here that LongCat-Video has been installed, executed, or validated. That is a required experiment, not a completed step.
