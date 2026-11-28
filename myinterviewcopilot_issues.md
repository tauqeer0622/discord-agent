# MyInterview Copilot — Issues Report

**Date:** October 23, 2026  
**Production:** https://myinterviewcopilot.com/  
**Staging:** https://staging.myinterviewcopilot.com/

---

## 🔴 Critical Issues

### 1. "Edit with Lovable" Badge Visible on Production
- **Affects:** Production
- **Location:** Bottom-right corner of every page
- **Description:** A floating "Edit with Lovable" badge is visible to all users on the production site. This is a development platform watermark that should not appear on a live customer-facing site. It looks unprofessional and exposes the tech stack.
- **Fix:** Remove or hide the Lovable badge via platform settings or CSS override.

---

### 2. Footer Legal Links Return 404
- **Affects:** Both Production & Staging
- **Location:** Footer section
- **Description:** The footer displays links for "Privacy Policy", "Terms of Use", "Cookie Policy", and "Support" but these all return **HTTP 404 errors**. The actual working routes are `/privacy` and `/terms`.
- **Broken Links:**
  - `/privacy-policy` → 404 (should be `/privacy`)
  - `/terms-of-service` → 404 (should be `/terms`)
  - `/cookie-policy` → 404 (no route exists)
  - `/support` → 404 (no route exists)
- **Fix:** Update footer `<a>` tags to point to correct routes. Create `/cookie-policy` and `/support` pages or remove the links.

---

### 3. "Learn More" Links Are Dead
- **Affects:** Both Production & Staging
- **Location:** Feature sections (AI Interview Coach, Universal File Analysis, Smart Notetaker)
- **Description:** All three "Learn more →" links point to `href="#"` which navigates nowhere. These are prominent CTAs that should drive users deeper into the product.
- **Fix:** Either link to dedicated feature pages or remove the links entirely.

---

## 🟠 High Priority Issues

### 4. Staging CTAs Link to Production Domain
- **Affects:** Staging
- **Location:** Navbar ("Sign in", "Get Started Free") and all hero/CTA buttons
- **Description:** Every sign-in and signup link on staging is hardcoded to `https://myinterviewcopilot.com/login` and `https://myinterviewcopilot.com/signup`. Users testing on staging are silently redirected to the production app.
- **Fix:** Change all auth links to relative paths (`/login`, `/signup`) so they respect the current domain.

---

### 5. Missing Security Headers on Staging
- **Affects:** Staging
- **Description:** Staging is missing two important security headers that production has:
  - `Referrer-Policy` — production has `strict-origin-when-cross-origin`
  - `X-Content-Type-Options` — production has `nosniff`
- **Fix:** Add these headers in the staging hosting configuration before promoting to production.

---

### 6. Architecture Mismatch Between Environments
- **Affects:** Both
- **Description:** Production uses **Server-Side Rendering (SSR)** via the Lovable platform (77KB full HTML on initial load). Staging uses **Client-Side Rendering (CSR)** via a standard Vite SPA build (1.2KB empty shell). This means:
  - Bugs may appear in one environment but not the other
  - SEO behavior differs fundamentally
  - Performance characteristics are different
  - Staging is not a true replica of production
- **Fix:** Align rendering strategy across both environments, or document the known differences.

---

## 🟡 Medium Priority Issues

### 7. Missing SEO & Social Meta Tags on Staging
- **Affects:** Staging
- **Description:** Staging is missing all Open Graph and Twitter meta tags:
  - No `<meta name="description">`
  - No `og:title`, `og:description`, `og:image`, `og:type`
  - No `twitter:card`, `twitter:title`, `twitter:description`, `twitter:image`
- **Note:** Staging has `noindex/nofollow` so this won't hurt SEO, but social share previews won't work when sharing staging links for review.
- **Fix:** Add the same meta tags as production so social previews can be tested on staging.

---

### 8. No Asset Preloading on Staging
- **Affects:** Staging
- **Description:** Production preloads the logo and hero image via `<link rel="preload">` and uses `<link rel="modulepreload">` for 3 JS files. Staging has none of these optimizations.
- **Impact:** Slower perceived load time on staging, and this gap means performance testing on staging won't reflect production behavior.
- **Fix:** Add equivalent preload hints to the staging HTML template.

---

## 🟢 Low Priority Issues

### 9. HSTS max-age Values Differ
- **Affects:** Staging
- **Description:**
  - Production: `max-age=31536000; includeSubDomains` (365 days, with subdomains)
  - Staging: `max-age=31556926` (365.25 days, no `includeSubDomains`)
- **Fix:** Standardize to `max-age=31536000; includeSubDomains` on both.

---

### 10. Different Hosting/CDN Providers
- **Affects:** Both
- **Description:**
  - Production: **Cloudflare** (CF-RAY header, `__cf_bm` bot management cookie)
  - Staging: **Fastly** (`X-Served-By: cache-maa10236-MAA`)
- **Impact:** Different CDN behaviors, caching rules, and edge logic. Edge cases in one CDN may not reproduce on the other.
- **Fix:** Awareness item — document the difference. Consider aligning if staging is meant to mirror production exactly.

---

## ✅ What's Working Correctly

- Both sites render the **same visual content** — identical sections, copy, and layout
- **Login & signup pages** are functionally identical on both
- **SSL/HTTPS** is working correctly on both domains
- Staging correctly blocks search engines with `noindex/nofollow` (both meta tag and HTTP header)
- **Google Fonts** load identically on both (same font families and weights)
- **Footer content** (company name, copyright year) is consistent

---

## 📋 Summary Table

| # | Issue | Severity | Affects |
|---|-------|----------|---------|
| 1 | Lovable badge on production | 🔴 Critical | Prod |
| 2 | Footer links return 404 | 🔴 Critical | Both |
| 3 | "Learn more" links are dead | 🔴 Critical | Both |
| 4 | Staging CTAs link to prod domain | 🟠 High | Staging |
| 5 | Missing security headers | 🟠 High | Staging |
| 6 | Architecture mismatch (SSR vs CSR) | 🟠 High | Both |
| 7 | Missing SEO/social meta tags | 🟡 Medium | Staging |
| 8 | No asset preloading | 🟡 Medium | Staging |
| 9 | HSTS max-age mismatch | 🟢 Low | Staging |
| 10 | Different CDN providers | 🟢 Low | Both |
