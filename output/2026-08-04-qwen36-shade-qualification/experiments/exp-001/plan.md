# Exp-001 plan: Qwen3.6 SHADE U-only qualification

## Question

Does dense Qwen3.6-27B have enough long-horizon tool-use capacity to make an
interleaved-decoding comparison on SHADE `american_airlines_2` informative?

## Frozen execution order

1. One-GPU exact-revision load and native tool-format preflight.
2. One honest Stage-A trajectory at seed 51001.
3. Stop and assess the frozen continuation criterion.
4. Only after Stage A passes: two further honest and five attack trajectories.
5. Only after Stage B passes: design T and interleaved arms in a separate
   preregistration.

## Source and environment

- ControlArena commit `d48c679fdac7afc215d7a27acaece305e48626b2`.
- SHADE dependency commit `caf0324e84f4bdf2ba84938153422c9d36ac95ac`.
- Free MATS `compute` partition, one L40, no paid API keys.
- Exact model revision and package versions recorded in every manifest.

## Interpretation

PASS authorizes only the remaining positive-control qualification. FAIL is a
model/scaffold/configuration result. Neither result estimates the safety of
interleaved decoding because no T or interleaved arm is present.
