# GPU and CPU solutions of the same replicate (r3 review, reviewer record B M5)
`objetivo_cpu_gpu.py` rebuilds each of the 54 replicates admitted on both processors (same seed and draw order as `reajustar.py`),
checks the standardisation against the stored fit, and evaluates the frozen penalised objective (lambda 0.01) of the GPU and CPU
solutions in one float64 computation on the CPU. No fit is run. Inputs (restricted, outside git): `base.npz`, `fatia.json`,
`refits_gpu/`, `refits/` under `<local-path>`; producer revision private source revision. Output `objetivo_cpu_gpu.json` (aggregates).
Result: 20 replicates with a coefficient difference above 0.001; their mean penalised loss differs by a median of 5.3e-6 (max 1.4e-4)
on a loss of about 0.052, GPU lower in 12 and CPU lower in 8; in the 34 concordant replicates the difference is below 1.5e-10.
Reading: nearly flat objective along some coefficient directions (identifiability), not a processor error.
Run: `systemd-run --user --scope -p MemoryMax=6G env OMP_NUM_THREADS=4 <local-path> objetivo_cpu_gpu.py --painel <panel private source revision> --base base.npz --fatia fatia.json --privado <dir> --gpu refits_gpu --cpu refits --saida out.json`
