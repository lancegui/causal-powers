---
name: figure-craft
description: >-
  Use when making or revising a figure for a paper or deck in R, Python or Julia: house theme,
  Paul-Tol colors, black-and-white legibility, event-study markers, label rules, export size and
  font proportions, metadata kept in the manuscript note, PDF output checked by eye.
---

# Figure Craft

The house rules, in every language:

- **Theme and palette.** `theme_hc()` with `scale_color_ptol()` / `scale_fill_ptol()`, a black axis line, no legend title. Outside R, translate: white background, minimal gridlines, dark axes, Paul-Tol hex codes.
- **Color is never the only channel.** Every group distinction also carries shape, linetype, hatch or a direct label, so the figure reads in black and white.
- **No y-axis title.** Its meaning goes in the plot title, at the same size as the axis text.
- **Labels are the shortest unambiguous string.** "Year", "Coef.".
- **Fonts and canvas are chosen together.** Match the project's existing export first; the fallback is 16.5pt on an 8.33 by 5 inch canvas.
- **Analysis metadata belongs in the manuscript note**, never in the figure file.
- **One outcome per figure.** Alternative specifications of that outcome share one plot, dodged.
- **Estimates are dots with error bars**, never a connected line.
- **Saved as PDF.** Look at the PDF itself before reporting the figure.

## Palette

Paul-Tol qualitative, for libraries that lack it:

```
#332288  #117733  #44AA99  #88CCEE  #DDCC77  #CC6677  #AA4499  #882255
```

More than eight categories means the encoding needs rethinking, not a longer palette.

Redundant channels: R `aes(shape = group)` or `aes(linetype = group)` with `scale_shape_manual(values = c(16, 17, 15, 18))`; matplotlib `marker=` or `linestyle=` per series, `hatch=` for bars; Julia `markershape`, `linestyle`. Direct labels (`ggrepel::geom_text_repel`, `ax.annotate`) can replace a legend and are grayscale-safe.

## Titles

On a paper figure the title is only the y-axis meaning; the headline goes in the manuscript `\caption`. A deck figure has no caption, so it may carry a headline as title with the y-axis meaning moved to the subtitle (`labs(title = ..., subtitle = ...)`, `fig.suptitle` plus `ax.set_title`). A legend with one entry is dropped.

## Size and fonts

Before plotting, open the producer of a comparable figure in the project (`ggsave` or equivalent) and copy its width, height, units, DPI and the width at which the manuscript inserts it. Without a convention: 2500 by 1500 px at 300 dpi, which is 8.33 by 5 inches, with axis titles, tick labels, legend text and title all at 16.5pt. An explicit size from the user overrides both.

Proportion is what matters. 16.5pt that looks right on 8.33 inches looks oversized on a small canvas. When text looks too big, match the project's canvas before shrinking fonts, and do not grow the font along with the canvas. At a fixed insertion width a larger canvas makes text smaller: 16.5pt on 8.33 inches inserted at 5 inches displays at about 9.9pt. DPI at a fixed inch size changes raster resolution, not text proportion. Pass DPI explicitly anyway.

| Language | Save |
|---|---|
| R | `ggsave("results/figures/fig_<name>.pdf", p, width = 2500, height = 1500, units = "px", dpi = 300)` |
| Python | `fig = plt.figure(figsize=(25/3, 5))`, then `fig.savefig("results/figures/fig_<name>.pdf", dpi=300)` |
| Julia | match the project's `Figure(size=...)` or `plot(..., size=...)` and backend; check the PDF's physical size |

Deliverables go in the project's figure folder (`results/figures/` when there is none), named for what they show: `fig_eventstudy_mortality.pdf`. Diagnostic plots go in `results/diagnostics/` as PDF; a raster preview (PNG) goes in a temp directory. Never the repo root or `sandbox/`.

## Metadata stays out of the file

N, data source, sample restrictions, significance conventions, the estimating equation and control lists go in the manuscript's figure note. No `labs(caption =)`, no `figtext`, no note text under the panel. Write the note prose only if the user asks for it.

Inside the panel, at most one or two annotations, each one that the reader would miss if removed. The two standing cases: absolute counts on top of percentage bars, and a label giving the treatment group's pre-treatment level on a difference-in-differences plot, so the effect can be read against its baseline.

## Event-study and coefficient plots

```r
ggplot(est, aes(x = event_time, y = estimate, color = spec, shape = spec)) +
  geom_hline(yintercept = 0, color = "grey50") +
  geom_vline(xintercept = -0.5, linetype = "dashed") +
  geom_point(position = position_dodge(width = 0.3), size = 3) +
  geom_errorbar(aes(ymin = ci_low, ymax = ci_high), width = 0.2,
                position = position_dodge(width = 0.3)) +
  theme_hc() +
  scale_color_ptol() +
  scale_shape_manual(values = c(16, 17, 15, 18)) +
  theme(legend.title = element_blank(),
        axis.line = element_line(color = "black"),
        axis.title = element_text(size = 16.5),
        axis.text = element_text(size = 16.5),
        legend.text = element_text(size = 16.5),
        plot.title = element_text(size = 16.5),
        axis.title.y = element_blank(),
        legend.position = "bottom") +
  xlab("Years since law") +
  ggtitle("Overdose deaths per 100,000")
```

- A solid line at zero.
- The dashed vertical line follows the agreed timing convention. In an existing figure series, match its placement or the user's request. For a new event-time plot, the boundary between -1 and 0 sits at -0.5. Moving the marker does not change the omitted period; say what it marks in the note.
- Specifications sharing an x-value are dodged, with distinct shapes, never overlaid.
- A different outcome is a separate figure file, even with the same estimator.
- In Python, `plt.errorbar(..., fmt="o")` with no connecting line; in Julia, `scatter!` with `errorbars!`.

A connected line is right only for an observed time series. Independent estimates joined by a line invent a trajectory. Stacked bars are for a composition shifting under a total; when the story is one series outgrowing another, use dodged lines.

## Busy axes and legends

Colliding tick labels: show fewer breaks first (every other year), abbreviate long category levels in the data, rotate only as a last resort. An overflowing legend: two rows, or move it to the bottom, or replace it with direct labels.

## Looking at the PDF

After every save, read the PDF itself at the size it will be inserted. A raster copy for viewing goes in a temp directory (`tempdir()`) and is deleted after, never beside the PDF. Check:

1. No text clipped at any edge; large fonts make this the common failure. Adjust `plot.margin`, `tight_layout()` or the Julia figure size.
2. No overlapping tick labels, legend entries or subtitle.
3. Markers and error bars visible at the final size.
4. Groups distinguishable in grayscale.
5. It sits proportionately next to the neighboring figures in the manuscript.

Fix and re-render until all five hold, then report.
