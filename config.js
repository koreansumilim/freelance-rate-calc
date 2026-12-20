/* ==========================================================================
   RateLadder — Freelance Hourly Rate Calculator · site config
   Edit this file to change the site URL or the recommended-product card.
   No build step: GitHub Pages serves these files as-is.
   ========================================================================== */
window.FREELANCE_RATE_CONFIG = {
  siteName: 'RateLadder — Freelance Hourly Rate Calculator',
  publisherName: 'RateLadder',
  siteUrl: 'https://koreansumilim.github.io/freelance-rate-calc/',
  updated: '2026-12-21',

  /* Recommended-product card (natural, palette-matched tip card below the input form).
     Not a Coupang banner — English tool. */
  promoCard: {
    enabled: true,
    kicker: '💡 Freelancer side toolkit',
    title: 'Turn one-off client work into a product you sell while you sleep',
    description: 'ShopWidget Pack — 5 plug-and-play store widgets (countdown bar, free-shipping bar, sales toast, sticky mobile CTA, review slider) you can drop into any client store in minutes. $12 one-time, no subscription.',
    bullets: ['5 copy-paste widgets', 'Works with any store', 'One-time $12'],
    ctaLabel: 'See ShopWidget Pack ($12)',
    url: 'https://standby76.gumroad.com/l/shop-widgets-pack',
    note: 'One-time payment · Instant download · Made by Seoul Local Lab',
    rel: 'noopener sponsored'
  },

  /* Optional secondary cross-link card (kept disabled by default). */
  crossLink: {
    enabled: false,
    label: 'SellerStack Lab — compare seller AI & SaaS tools (free)',
    url: 'https://koreansumilim.github.io/seller-tool-hub/'
  }
};
