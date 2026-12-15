# E12: ISIC substitution counterfactual

## Intervention

Replace, for each of the 248,317 rows of the frozen NPZ, the `isic` value with the value reconstructed by the registry queries, keeping all other inputs constant.

## Result

The intervention alters **0/248,317 values**: exact textual equality in 248,317 rows and equality of the ISIC sets in 248,317 rows. Consequently, any deterministic function of the same ISIC values, including the mapping to sector and ISIC profile, receives exactly the same inputs. The counterfactual does not imply a change in the IEQ results, in the classes or in the peer groups.

This result is a direct deduction from the full equality of the inputs; there was no new execution of confirmatory analyses nor editing of historical results. The NPZ, M3 and H4 remained untouched.
