# E04 simulations

`simular.py` runs a deterministic explicit Euler on CPU for `A`, `M` and `D`, with constant flow and rates from the grid closed in `../protocolo.md`. `resultados.csv` contains the 243 combinations; the column `R_H_T` uses the analytical solution of the age window for constant flow, and `R_H_na_chegada_Tq` evaluates the same quantity at the hypothetical arrival `Tq`. The control of the pre-existing cohort is verified without new input and with `δ=κ=0` for the three migration values.

Reproduction: `python3 E04/simulacoes/simular.py`. The script runs the grid at `dt=0.01` and `0.005` year and verifies balance, non-negativity and relative difference below 1% in the final state metrics. The simulation is illustrative and does not use observational data, fitting, GPU or network.
