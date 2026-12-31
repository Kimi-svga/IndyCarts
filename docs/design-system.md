# IndyCarts Precision

Direction: **Calm premium**. A restrained, modern interface inspired by Apple and Material guidance, adapted to the IndyCarts racing and card-game product.

## Principles

- Neutral surfaces first; one brand accent.
- Color has a semantic role, not a decorative purpose.
- One dominant element and one primary action per view.
- Motion explains a change; it does not decorate every screen.
- Accessibility is a foundation, not a final polish step.

## Color roles

Components use semantic tokens rather than raw palette values:

| Token | Role |
| --- | --- |
| `--color-surface` | Page background |
| `--color-surface-raised` | Cards and elevated surfaces |
| `--color-surface-subtle` | Secondary surface areas |
| `--color-text` | Primary text |
| `--color-text-secondary` | Secondary text |
| `--color-text-muted` | Captions and metadata |
| `--color-border` | Default borders and separators |
| `--color-border-strong` | Strong borders and selected states |
| `--color-brand` | Primary brand action |
| `--color-brand-hover` | Brand hover state |
| `--color-brand-soft` | Subtle brand background |
| `--color-success` | Positive status |
| `--color-warning` | Warning status |
| `--color-danger` | Destructive or error status |
| `--color-info` | Informational status |

Initial dark candidates: `#0B0D10`, `#12161B`, `#181E25`.
Initial light candidates: `#F5F7FA`, `#FFFFFF`, `#F0F3F6`.

Contrast must be measured for the actual rendered foreground/background pairs in both themes before release.

## Typography

Keep the existing font families for this phase:

- `Onest` for body and interface text;
- `Unbounded` for display headings;
- `JetBrains Mono` only for code, commands, IDs and machine text.

Use a semantic type scale in `rem`, unitless line heights, and `tabular-nums` for prices, counters and timers.

## Layout and motion

Use a limited 4/8px spacing scale, shared alignment edges and proximity grouping. Keep one primary action per view.

Interactive motion is limited to meaningful state changes: press scale `0.96` over `150ms`, and larger surfaces around `350ms`. Continuous snow, blinking dots, sparkles and entrance animation on every screen are removed.

## Rollout

1. Add semantic tokens and this guide.
2. Clean the main menu without removing features.
3. Apply the tokens to shared components and remaining screens.
4. Verify light/dark themes, keyboard navigation, reduced motion and mobile widths in a browser.
