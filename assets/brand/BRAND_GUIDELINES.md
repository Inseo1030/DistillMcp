# MFMAT Brand & Visual System (Hallmark Cobalt System, `v0.8.7`)

![MFMAT Wordmark](wordmark.svg)

## 1. Design Philosophy
MFMAT uses an institutional Swiss/Cobalt technical design grammar built for quantitative research, risk engineering, and Model Risk Management (MRM) documentation:
- **MF** stands for **Multi-Fundamental**; the adjacent **keylined 2x2 block** represents the **Matrix** with a single focal Cobalt signal cell.
- Structure is carried by crisp `1px` keylines, cool near-white paper (`#F8FAFC`), deep graphite product specification panes (`#151A24`), and one restrained electric cobalt signal (`#1D4ED8`, under 5% of any viewport).
- No decorative gradients, no neon washes, no eyebrows or tracked-uppercase labels, and no colored highlight words inside headings.

## 2. Token Palette
| Role | Hex | Usage |
|---|---|---|
| **Paper** | `#F8FAFC` | Primary document and diagram ground |
| **Paper Well** | `#F1F5F9` | Secondary technical grouping surface |
| **Ink** | `#141923` | Primary typography and structural rules (AAA > 13:1 on Paper) |
| **Muted Ink** | `#526075` | Captions, axis units, and secondary metadata |
| **Keyline Rule** | `#D8E0EA` | `1px` table dividers and architectural borders |
| **Graphite** | `#151A24` | Code, HTTP header receipts, and attested JSON output panes |
| **Cobalt Signal** | `#1D4ED8` | Primary control, causal cutoff arrow, and focal chart series (`#3B82F6` on Graphite) |

## 3. Accessibility & Non-Advisory Data Viz Rules
- **Explicit Signs & Statuses**: Never convey sign or data freshness by color alone. Format matrix coefficients with explicit `+` / `-` signs (`+0.4200`, `-0.1500`) in tabular numerals and explicit status tokens (`observed`, `stale`, `missing`).
- **Single-Hue Chart Ramp**: Multi-series comparisons use lightness steps on the single Cobalt hue rather than rainbow categorical palettes, and text labels always remain in Ink (`#141923`).
- **Synthetic & Non-Advisory Labeling**: Always label synthetic previews (`source_basis="synthetic"`) explicitly and include mandatory non-advisory fallibility notices.

## 4. Bundled Assets
- [`wordmark.svg`](wordmark.svg) (`560x132`) and [`mfmat-wordmark.png`](mfmat-wordmark.png) (`1120x264`)
- [`icon.svg`](icon.svg) (`96x96`) and [`mfmat-icon-512.png`](mfmat-icon-512.png) (`512x512`)
- [`banner.svg`](banner.svg) (`1200x630` social preview) and [`brand-hero.webp`](brand-hero.webp) (`1440x640` architecture flow)
