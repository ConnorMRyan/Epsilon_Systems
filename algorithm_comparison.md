# Redistricting Algorithm Comparison

> **Generated:** 2026-04-30 21:19  |  **Grid:** 50×50  |  **Districts:** 18  |  **Target A wins:** 6/18 (35%)

## Results

| Algorithm | Time (s) | A Wins | Compactness | Advantage | Composite Score |
|:---|---:|---:|---:|---:|---:|
| Rot. Bisection | 0.12 | 10 | 1.5127 | +0.0556 | **3.2436** |
| ReCom | 0.56 | 7.5 | 1.6620 | -0.0833 | **0.6690** |
| Weighted k-Means | 0.03 | 9.5 | 0.5240 | +0.0278 | **3.2380** |
| Genetic Algorithm | 4.79 | 6 | 1.2378 | -0.1667 | **-0.6189** |
| Integer Prog. | 0.00 | 8.5 | 1.3349 | -0.0278 | **1.8325** |
| MCMC (node-flip) | 7.36 | 8 | 0.2293 | -0.0556 | **1.8854** |

## Category Leaders

| Category | Winner |
|:---|:---|
| Fastest | **Integer Prog.** |
| Most compact | **ReCom** |
| Most A wins | **Rot. Bisection** |
| Best composite score | **Genetic Algorithm** |

---
*Compactness: mean Polsby–Popper score — higher is more compact (max 1.0)*  
*Composite score = |A wins − target| − 0.5 × compactness — lower is better*  
*Rot. Bisection uses 32 projection angles; MCMC compactness weight = 1.5 × global β*
