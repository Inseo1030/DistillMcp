# MFMAT Brand & Visual Guidelines

<div align="center">
  <img src="wordmark.svg" alt="MFMAT — Multi-Fundamental Matrix" width="420" />
</div>

## 1. Visual Semantics
- **MF** stands for **Multi-Fundamental**; the adjacent **2×2 grid** stands for **Matrix**.
- In the banner (`banner.svg`) and hero (`brand-hero.webp`), parallel left-hand curves represent multiple fundamental time-series inputs, the vertical boundary represents the point-in-time cutoff (`as_of_ms`), and the right-hand matrix cells represent signed forward macro factor slopes (`weights[h][m][f]`).

## 2. Official Color Palette
| Token | Hex | Role |
|---|---|---|
| **Midnight** | `#0B1323` | Primary dark surface & container background |
| **Mint** | `#7AFFD0` | Primary brand mark, positive (`+`) slope accent |
| **Amber** | `#FFC78B` | Secondary contrast, negative (`-`) / boundary accent |

## 3. Accessibility & Disclosure Rules
- **Never convey sign by color alone**: Always format matrix coefficients with explicit `+` / `-` signs (e.g., `+0.877`, `-0.119`) and explicit status strings (`observed`, `stale`, `missing`).
- **Synthetic & Non-Advisory Labeling**: Always label synthetic previews (`source_basis="synthetic"`) clearly, and never present MFMAT slopes as causal effects, portfolio weights, return forecasts, or investment advice.

## 4. Bundled Assets
- [`wordmark.svg`](wordmark.svg) (`540×168`) · [`mfmat-wordmark.png`](mfmat-wordmark.png)
- [`icon.svg`](icon.svg) (`96×96`) · [`mfmat-icon-512.png`](mfmat-icon-512.png)
- [`banner.svg`](banner.svg) (`1200×630` social preview) · [`brand-hero.webp`](brand-hero.webp)
