# Plan Page Overrides

> **PROJECT:** Travel Planner UI
> **Generated:** 2026-12-13 12:48:50
> **Page Type:** Dashboard / Data View

> ⚠️ **IMPORTANT:** Rules in this file **override** the Master file (`design-system/MASTER.md`).
> Only deviations from the Master are documented here. For all other rules, refer to the Master.

---

## Page-Specific Rules

### Layout Overrides

- **Max Width:** 1240px
- **Layout:** Centered content with a high-contrast ink hero band and warm paper page
- **Mobile:** Single column; the hero composer stacks below the title

### Spacing Overrides

- No overrides — use Master spacing

### Typography Overrides

- Offline system sans-serif stack with an editorial display scale for the hero
- No remote font requests

### Color Overrides

- Hero: ink `#0A0F1A`
- Page: warm paper `#F3F0E9`
- Surfaces: off-white `#FFFDF9`
- Accents: adventure-orange `#EA580C`, map-teal `#0891B2`, amber `#D97706`, lime `#D8F36A`

### Component Overrides

- Optional controls use chips and steppers rather than a plain form grid
- Avoid: Same tiny buttons on mobile

---

## Page-Specific Components

- **Trip composer:** glassy off-white card over the ink hero with a destination shell
- **Quick picks:** destination and budget chips for low-friction input
- **Stepper:** 44 px minus/plus controls around a numeric field
- **Trip brief:** optional trip-shaping section on warm paper

---

## Recommendations

- Effects: Backdrop blur (10-20px), subtle border (1px solid rgba white 0.2), light reflection, Z-depth
- Responsive: Increase touch targets on mobile
