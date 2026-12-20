# RateLadder — Freelance Hourly Rate Calculator

English free web tool that turns a target after-tax income into a defensible freelance hourly rate. 100% static HTML/CSS/JS — no build step, no server, no external requests.

- **Live:** https://koreansumilim.github.io/freelance-rate-calc/
- **Repo:** `koreansumilim/freelance-rate-calc` (Public · GitHub Pages `main` / root)
- **Standards checked:** 2026-12-21 (IRS 15.3% self-employment tax · 2026 Social Security wage base $184,500)

## What it does

| Area | Detail |
| --- | --- |
| **Rate engine** | Take-home target ÷ (1 − tax rate) + expenses → ÷ (1 − profit buffer) → ÷ (billable hours/week × weeks/year) → minimum whole-unit hourly rate, quote-ready rate (next multiple of 5), day rate (8 hrs) |
| **Inputs** | Currency (USD/EUR/GBP/CAD/AUD/JPY), target annual take-home, annual business expenses, effective tax rate %, billable hours/week, weeks worked/year, profit buffer % — presets: New freelancer / Established / Consultant |
| **Result card** | Minimum viable rate, quote-ready & day-rate badges, full breakdown (tax reserve, expenses, buffer, revenue target, annual hours), monthly/weekly revenue targets, raw calculation note |
| **Reverse check** | Enter any hourly rate → annual take-home, with shortfall/excess against the target |
| **Presets & sharing** | Preset buttons, target chips, URL query round-trip (`?cur=USD&income=70000&exp=6000&tax=25&hours=25&weeks=48&buffer=15&rate=100`), copy summary, copy link |
| **Recommended product card** | `ShopWidget Pack` ($12 one-time, Gumroad) — native pastel tip card below the input form (`config.js` → `promoCard`), `rel="noopener sponsored"` |
| **SEO** | title/description/keywords/canonical/OG(1200×630 `previews/og.png`)/Twitter/JSON-LD `FAQPage` (10 Q&A matching on-page FAQ) + `WebApplication`, `google-site-verification` meta, `robots.txt`, `sitemap.xml`, `.nojekyll` |
| **Design** | Bright overseas-SaaS pastel: airy lavender/indigo + mint + peach on `#F6F7FE`, system sans fonts, two-column dashboard (inputs left / result right) |

## The math

```
preTaxProfit   = takeHome ÷ (1 − taxRate)
taxReserve     = preTaxProfit − takeHome
revenueTarget  = (preTaxProfit + expenses) ÷ (1 − bufferRate)
bufferAmount   = revenueTarget − preTaxProfit − expenses
annualHours    = billableHoursPerWeek × weeksWorked
hourlyRaw      = revenueTarget ÷ annualHours
hourly         = ceil(hourlyRaw)               ← minimum viable rate
quoteRate      = ceil(hourlyRaw / 5) × 5       ← quote-ready rate
dayRate        = ceil(hourlyRaw × 8)
takeHome(rate) = max(0, rate × annualHours − expenses) × (1 − taxRate)
```

## Reference facts (checked 2026-12-21)

- US self-employment tax **15.3%** = 12.4% Social Security (on the first **$184,500** of combined earnings in 2026) + 2.9% Medicare — IRS Self-Employment Tax page.
- US average freelance hourly rate **$47.71/hr** (most rates $24–$62) — ZipRecruiter data compiled by Clockify (2026).
- DACH Freelancer Study 2026 (freelancermap, 5,412 respondents): average **€103/hr**, **42-hour** working week, large non-billable share.

## Files

```
projects/freelance-rate-calc/
├── index.html      # SEO meta, OG, JSON-LD (FAQPage 10 + WebApplication), hero, calculator, guide, FAQ, sources
├── styles.css      # airy lavender SaaS pastel theme, responsive
├── app.js          # window.FreelanceRateCalc (calcRate / calcTakeHome), UI, promo slot, copy/link
├── config.js       # siteUrl + promoCard (ShopWidget Pack) + optional crossLink
├── robots.txt      # Allow + Sitemap
├── sitemap.xml     # deploy URL
├── .nojekyll       # disable Jekyll
├── previews/       # landing/result/promo/mobile screenshots + og.png (1200×630)
└── tests/
    ├── verify.py   # local Playwright suite (57 checks)
    └── report.json # last result (57/57)
```

## Verify

```bash
cd projects/freelance-rate-calc
python3 tests/verify.py
```

- Latest: **57 / 57 passed**
- Covers: static/SEO/OG/JSON-LD/robots/sitemap · independent Python Decimal cross-check (10 rate cases + 6 take-home cases) · DOM default/presets/chips/currency/guard · copy summary & link + query restore · promo card (on / off via config override) · desktop 1280 & mobile 390 overflow 0 · console/page errors 0 · external requests 0
