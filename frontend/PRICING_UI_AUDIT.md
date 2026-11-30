# Pricing UI audit

Compact responsive plan comparison, retaining the three proposed prices and
story allowances, all language choices, cost estimate, expandable terms and
existing opt-in promotion/gift previews. Removed the unsupported popularity
claim and duplicate disclaimer. The payment-disabled notices remain visible.
Selected cards use a border and aria-pressed; focus indicators, 44px comparison
buttons and theme-aware surfaces are provided. Desktop uses three columns,
mobile uses a compact stacked layout. Billing status fetch uses no-store,
omits cookies and rejects redirects. No checkout, provider calls or new
feature flags.

Local verification: Chromium successfully checked nine static HTML layout
fixtures (320, 390 and 1024px, each in default, forest and night themes).
Checks covered document overflow, card arrangement, 44px minimum comparison
button height, selected border and night surface. The tested CSS blob is
6ffb0ae63b3086d46dc0e4188f5d3ced9b589227.
This was not a mounted React application or a complete stylesheet cascade.
Full TypeScript/Vite build, runtime interactions, Uzbek regression script,
actual iPhone/Android and desktop browser verification remain outstanding.
No deployment or live data changes.
