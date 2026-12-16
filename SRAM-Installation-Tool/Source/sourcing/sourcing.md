# Sourcing notes (researched 2026-12-12)

Access notes: direct fetch of mcmaster.com, leespring.com, cnckitchen.store and prusa3d.com via curl was blocked (HTTP 403 by the session proxy). Pages were read through the web-fetch tool, which returned stored or live copies; some McMaster category pages came back as binary and could not be read. McMaster and Century pages show no prices (placeholder only), so prices are "not shown". Anything marked "not confirmed" was not seen on a supplier page. Rates quoted from McMaster are lbf/mm converted at 4.448 N per lbf.

## 0. 13 Dec: version B limiter moved into the grip (supersedes section 1)

The limiter spring now stands upright in the back wall of the finger loop, 119.5 mm from the lever pivot, between the moving grip and the lever bar.
Chosen: **Century Spring 71153SCS**, 302/304 stainless, closed and ground: OD 9.14 mm (0.36 in), ID 7.01 mm (0.276 in), wire 1.07 mm, free length 57.15 mm (2.25 in),
rate 1.35 N/mm (7.7 lb/in), solid 18.54 mm, 17.4 coils, suggested max load 32.47 N, suggested max deflection 24.13 mm. https://www.mwcomponents.com/shop/71153scs
Installed 41.95 mm = 20.5 N (72 N on the card); after 2.5 mm more, 23.9 N = 73 % of the max load and 73 % of the max deflection (84 N on the card).
Other 0.36 in OD candidates looked at: 71134SCS (2 in free, 1.28 N/mm, max 28.47 N / 22.1 mm: too little deflection left), 71297SCS (OD 9.91, 2 in, 1.45 N/mm, max 32.47 N / 22.35 mm),
71100SCS (2.5 in, 0.63 N/mm, max 19.13 N: too weak). Guide pins: ISO 8734 4 x 24 (example Zoro M39078.040.0024, steel, pack of 25; McMaster number not checked).
The 71275SCS of section 1 is no longer used.

## 1. Force-limiter compression spring (bore 10.5 mm, target 75 N, 70-80 N window)

Key finding: no catalogue part found meets every requirement at once. With OD <= 10 mm and installed length <= 35 mm, the stock springs found have a rate of about 7 N/mm or more (the requirement works out to <= 6.25 N/mm at 75 N). The closest parts meet the length and force-step limits only if the installed force is set at the bottom of the window (about 70 N). A custom spring is the clean solution (spec at the end of this section).

Check used: F(L) = k x (free length - L). Need F(installed) 70-80 N, F(installed - 3.2 mm) <= 95 N, installed length - solid length >= 3.5 mm.

### Candidates

| # | Supplier / part no. | Material, ends | OD | ID | Wire | Free length | Rate | Solid length | Max load (supplier) | Price | URL |
|---|---|---|---|---|---|---|---|---|---|---|---|
| A | Century Spring 71275SCS | 302/304 SS, closed and ground | 9.14 mm (0.36 in) | not listed (about 6.1 mm by calculation, not confirmed) | 1.5 mm (0.059 in) | 44.45 mm (1.75 in) | 7.0 N/mm (40 lb/in); tolerance not shown | 23.37 mm (0.92 in) | suggested max 80.06 N (18 lbf); max deflection not listed | not shown | https://www.centuryspring.com/shop/71275scs |
| B | Century Spring 62382SCS | 316 SS, passivated, closed and ground | 9.14 mm (0.36 in) | not listed | 1.52 mm (0.06 in) | 44.45 mm (1.75 in) | 7.17 N/mm (40.956 lb/in) | 25.37 mm (0.999 in) | suggested max 73.96 N (16.628 lbf) | not shown | https://www.centuryspring.com/shop/62382scs |
| C | McMaster-Carr 2006N356 | 302 SS, closed and ground, DIN 2095, pack of 5 | 9.6 mm (+/-0.25) | 6.4 mm | 1.6 mm | 45 mm | 8.9 N/mm (2 lbf/mm, +/-0.19) | not listed (about 24.8 mm is the length at max load) | 39 lb (173 N) at 24.8 mm compressed length | not shown | https://www.mcmaster.com/product/2006N356/ |

### Installed length and forces (calculated from the listed rate and free length)

| # | Installed length | F at installed | F at installed - 3.2 mm | Travel left to solid at installed | Meets? |
|---|---|---|---|---|---|
| A | 34.4 mm | 70.4 N | 92.8 N | 11.0 mm | Yes, all limits met at the low end of the window. The 92.8 N step force is above the 80 N "suggested max" but far below solid force (about 148 N). Rate tolerance is not shown; a +10% rate would give about 77 N and 102 N. |
| B | 34.7 mm | 69.9 N | 92.9 N | 9.3 mm | Marginal. Force is 70 N, just at the edge of the window. Same remarks as A; 316 SS; its 74 N suggested max is exceeded by the 3.2 mm overtravel. |
| C | 37.1 mm (to get 70 N) | 70.2 N | 98.7 N | not confirmed (solid length not listed) | No. Installed length is over 35 mm and the 3.2 mm step force is over 95 N. At 35 mm installed it gives 89 N, which is outside 70-80 N. |

Rejected near-misses (data seen on pages):
- Lee Spring LCM160EE 05 (OD 9.6 mm, wire 1.6 mm, free length 65.5 mm, rate 7.06 N/mm, solid height 32.8 mm; stock-number mapping read from the Lee catalog PDF, columns inferred, not confirmed on a product page). Forces would be fine at 70 N, but it needs an installed length of about 55 mm.
- Lee LCM160EE 04 (free length 45 mm, rate 10.40 N/mm): too stiff.
- Century 71540CS, 71595CS etc.: OD over 10 mm.
- Misumi stainless OD 10 mm springs (E-GUBB10-L, E-GUH10-L): maximum load only 25-62 N at the largest listed lengths (free length 15-35 mm), so they cannot reach 75 N. Pages: https://my.misumi-ec.com/vona2/detail/110310903869/ and https://my.misumi-ec.com/vona2/detail/110310903779/
- McMaster 8969T- series 316 SS with wire up to 1.3 mm at OD 10.8 mm (8969T891): OD over 10 mm and max load 9 lb.
- Lee Spring LC 063G 01 S (OD 12.19 mm): too large. Lee inch stock at hole 0.391-0.406 in only has wire up to 0.047 in.

### Recommendation
Century Spring 71275SCS (A), installed at 34.4 mm (bore resized to about 10.0-10.3 mm for the 9.14 mm OD). It gives 70 N at installed length and about 93 N after 3.2 mm more travel. If the 6 N/mm rate target is firm, ask Lee Spring, Century Spring or McMaster (made-to-order) for a custom spring: OD 9.8-10.0 mm, wire 1.4-1.5 mm, music wire or 302 SS, closed and ground, free length about 45 mm, rate about 5 N/mm (about 14 active coils), solid length at most 25 mm. That gives about 75 N at 30 mm and about 91 N at 26.8 mm (calculated by me from the standard spring formula, not a supplier figure).

## 2. Latch spring (4-6 N near 10 mm, >= 5 mm travel left before solid, OD <= 3.6 mm, fits over or beside a 2 mm rod)

Note: the combination "4-6 N at 10 mm length with solid length <= 5 mm" was not found in stock springs; the springs below meet the force and travel limits at a slightly longer installed length (12.7 mm and 17.6 mm).

| # | Supplier / part no. | Material, ends | OD | ID | Wire | Free length | Rate | Solid length | Max load | Price | URL |
|---|---|---|---|---|---|---|---|---|---|---|---|
| A | Century Spring 70118SCS | 302/304 SS, closed and ground | 3.05 mm (0.12 in) | 2.24 mm (fits over a 2 mm rod) | 0.41 mm | 19.05 mm | 0.79 N/mm (4.5 lb/in) | 7.37 mm | suggested max 5.78 N (1.3 lbf) | not shown | https://www.mwcomponents.com/shop/70118scs (Century Spring part, sold by MW Components) |
| B | Century Spring 70179SCS | 302/304 SS, closed and ground | 3.05 mm (0.12 in) | 1.93 mm (too small to fit over a 2 mm rod; beside the rod only) | 0.56 mm | 19.05 mm | 3.15 N/mm (18 lb/in) | 11.18 mm | suggested max 14.68 N, max deflection 4.83 mm | not shown | https://mwcomponents.com/shop/70179scs |

| # | Installed length | F at installed | Travel left to solid | Notes |
|---|---|---|---|---|
| A | 12.7 mm | 5.0 N | 5.3 mm | At 10 mm it would give 7.1 N with only 2.6 mm left, so install at 12.7 mm or longer. Recommended. |
| B | 17.6 mm | 4.9 N | 6.4 mm | Needs about 17.6 mm of installed length, and the force at 4.8 mm more compression is about 20 N (above its 14.7 N suggested max). Only if the latch geometry can use 17.6 mm and the spring rides beside the rod. |

Also seen (not recommended): McMaster 8969T328 (OD 3 mm, ID 2.28 mm, wire 0.36 mm, free length 25 mm, 0.08 lbf/mm = 0.36 N/mm, max 0.7 lb at 16.5 mm length), too soft for 4-6 N within its max load: https://www.mcmaster.com/products/springs/length~25-mm/ (list page, row read from table). McMaster 2006N213 (OD 3 mm, ID 2 mm, free length 12 mm, 0.61 lbf/mm): solid length not listed, likely too short a travel: https://www.mcmaster.com/products/springs/length~12-mm/

Recommendation: Century 70118SCS installed at 12.7 mm.

## 3. Dowel pins (ISO 8734 / DIN 6325 m6, hardened)

| Size | Supplier / part no. | Spec | Pack | Price | URL |
|---|---|---|---|---|---|
| 5 mm x 24 mm | McMaster-Carr 91595A364 | 52100 alloy steel, Rockwell C52 min, DIN 6325-m6 and ISO 8734, diameter tolerance +0.004 to +0.012 mm | 25 | not shown | https://www.mcmaster.com/product/91595A364/ |
| 4 mm x 20 mm | McMaster-Carr 91595A167 | 52100 alloy steel, Rockwell C52 min, DIN 6325-m6 and ISO 8734, diameter tolerance +0.004 to +0.012 mm | 50 | not shown | https://www.mcmaster.com/product/91595A167/ |

5 mm x 25 mm: not seen in the McMaster DIN 6325-m6 5 mm section (it lists 24 mm and 26 mm), so use the 24 mm part. Listing page used: https://www.mcmaster.com/products/dowel-pins/specifications-met~din-standard/specifications-met~din-6325-m6/. Misumi E-MSC (martensitic stainless, 50 HRC) lists 4 mm and 5 mm in 20 and 25 mm but not 24 mm; no full part number confirmed: https://my.misumi-ec.com/vona2/detail/110310993779/

## 4. MGN9H miniature linear guide

| Item | Value | Source |
|---|---|---|
| US source | Zyltech, SKU HW-MGN9 ("MGN9 linear rail with single or double carriage block"), one or two carriages, custom length option "<500mm" entered in the Customer note; $26.95 for one. Minimum custom length is not stated, and the page does not say which option selects the MGN9H block (not confirmed). Page lists a Houston, Texas address. | https://www.zyltech.com/zyltech-mgn9-linear-rail-with-single-or-double-carriage-block |
| Hiwin part naming | Carriage MGN09H (long block); rail MGNR09R (catalog gives rail length as R plus mm). Full Hiwin order codes for the exact block and rail were not confirmed on any US seller page. | https://damencnc.com/userdata/file/3455-3_HIWIN_MGN_and_MGW_Product_Catalog_2023.pdf |
| Shortest standard rail | 55 mm (3 holes), per the Hiwin MG series catalog; the Damen catalog says rails can be cut to custom length, minimum 30 mm. A 50 mm rail would be a custom cut. | https://s3.amazonaws.com/www.motionusa.com/hiwin/2025/MG%20Series-2025.pdf |
| Carriage mounting thread | M3, 3 mm deep (4 holes), hole spacing B = 15 mm x C = 10 mm; block W = 20 mm, L = 39.9 mm, H = 16 mm (H version, with carriage-to-rail height) | Hiwin catalogs above |
| Rail | WR = 9 mm, HR = 6.5 mm; hole d = 3.5 mm, counterbore D = 6.0 mm, counterbore depth h = 3.5 mm; pitch P = 20 mm; standard end distance E = 7.5 mm (custom E1/E2 min 5 mm, max 15 mm); screw M3 x 10 | Hiwin catalogs above |
| Rail cut to 50 mm | With P = 20 mm, 2 holes and E = 15 mm each end gives exactly 50 mm; whether Zyltech's cut will leave holes at E = 15 mm is not confirmed. | calculated, L = (n-1) x P + E1 + E2 |

Note: Zyltech lists the MGN9 carriage as 20 mm x 40 mm x 8 mm thick (page text), and a rail hole spacing of 20 mm with 3.5 mm holes, which agrees with the catalog. The Zyltech page states the M3 hole spacing as 15 x 16 mm, which differs from the catalog's B = 15, C = 10 (catalog values are the ones to trust).

## 5. Heat-set inserts for 3D prints (CNC Kitchen)

CNC Kitchen's own store (cnckitchen.store) could not be fetched (blocked or failed), so no CNC Kitchen store part numbers and no store hole data were confirmed. Prusa Research sells "ORIGINAL CNC Kitchen threaded inserts"; those pages were readable:

| Insert | Length | Pack | Price | Prusa product page (IDs are Prusa's internal IDs, not CNC Kitchen part numbers) |
|---|---|---|---|---|
| M3 standard | 5.7 mm (from the set listing on the page) | 100 | $10.99 | https://www.prusa3d.com/en/product/threaded-inserts-m3-standard-100-pcs/ (ID not shown) |
| M3 short | 3 mm | 100 | $10.99 | https://www.prusa3d.com/en/product/threaded-inserts-m3-short-100-pcs (IDF 8309, IDS 1110) |
| M4 standard | 8.1 mm | 50 | $11.99 | https://www.prusa3d.com/en/product/threaded-inserts-m4-standard-50-pcs (IDF 8311, IDS 1111) |
| M4 short | 4 mm | 50 | $11.99 | https://www.prusa3d.com/product/heat-set-inserts-m4-short-50-pcs/ (IDF 8312, IDS 1112) |

Recommended hole diameter and depth for the CNC Kitchen inserts: not confirmed. The Prusa pages say they are in a "sizes_chart.png" image that could not be read. A third-party page (https://funkfinger.github.io/binkey-data/parts/cnc-kitchen-heat-set-inserts-universal) lists M3 x 5.7 hole 4.5 mm / depth 6.2 mm, M3 x 3 hole 4.5 / 3.5, and M4 x 4 hole 5.0 / 4.5, but it states it was AI-generated and should not be trusted, so those values are not confirmed. For reference only, a different brand (Accu Components heat-set chart) gives pilot holes of 4.0 mm for M3 and 5.6 mm for M4 (+0.1/-0), no depth: https://accu-components.com/us/p/488-threaded-insert-hole-size-charts-for-3d-printing-pla-petg-resin. Check the CNC Kitchen chart, or a test print, before sizing holes.

Ruthex: no part numbers or hole data found (not confirmed).

McMaster alternative with published dimensions (not checked in detail): Heat-Set Threaded Inserts for Plastic, e.g. https://www.mcmaster.com/product/94459A140/ (specs not read).

## 6. Grip return spring (13 Dec; compression spring between the two grips, both versions)

Access notes (13 Dec): `curl` to centuryspring.com is refused by the session proxy; the web-fetch tool did read centuryspring.com/shop/70118scs and /61849scs and the Century Spring pages that MW Components (an authorised seller of Century parts) republishes at mwcomponents.com/shop/<number>. All data below is from those pages (several are "stored copies" of unknown age); price is not shown on any of them. Metric values are the pages' own metric table. Nothing here was measured.

Geometry the spring has to fit (from the model): spring axis at x = -103 (42 mm from the pivot; the grips' centre x = -150 is 89 mm from it), so force on the hand = spring force x 42 / 89 and force at the jaw = spring force x 42 / 34. Spring length range from the model at that x: A closed..open changes by 6.1 mm; B overtravel..open by 10.1 mm (A closed = B seated: 24.1 mm long). Requirement: about 3 N at the hand when fully open, <= 8 N at the tightest pose, within the maker's suggested max load and max deflection in every pose, OD <= 10 mm, stainless.

### Candidates read (all Century Spring, closed and ground, OD 9.14 mm unless noted)

| Part no. | Material | OD / ID / wire (mm) | Free (mm) | Rate (N/mm) | Solid (mm) | Suggested max load (N) / deflection (mm) | Outcome |
|---|---|---|---|---|---|---|---|
| 71078SCS | 302/304 SS | 9.14 / 7.52 / 0.81 | 38.1 | 0.81 | 8.13 | 15.12 / 18.8 (9.88 total coils) | CHOSEN, see below |
| 71059SCS | 302/304 SS | 9.14 / 7.67 / 0.74 | 38.1 | 0.58 | 6.86 | 11.56 / 20.07 | 3 N at the hand needs 11.0 mm preload; B overtravel then 12.2 N, over its 11.56 N max (it only fits with about 2.5 N at the hand) |
| 71079SCS | 302/304 SS | 9.14 / 7.52 / 0.81 | 44.45 | 0.68 | 9.14 | 15.12 / 22.35 | Fits the limits (13.2 N, 19.4 mm in B) but is 29 mm long seated: the pocket in the moving grip would have to be 16.8 mm deep, the grip is 14 mm thick |
| 71056SCS | 302/304 SS | 9.14 / 7.67 / 0.74 | 28.7 | 0.77 | 5.33 | 11.56 / 14.73 | B overtravel would need 18.3 mm / 14.1 N: over both maxima |
| 71036SCS | 302/304 SS | 9.14 / 7.82 / 0.66 | 25.4 | 0.60 | 4.32 | 8.45 / 13.72 | max load 8.45 N and 13.7 mm too small |
| 61849SCS | 316 SS | 9.14 / 7.37 / 0.89 | 31.75 | 1.26 | 8.92 | 16.46 / 13.06 | A would need 11.2 mm / 14.1 N, B 15.1 mm / 19.1 N: over both maxima |
| 71074SCS | 302/304 SS | 9.14 / 7.52 / 0.81 | 25.4 | 1.26 | 5.59 | 15.12 / 11.94 | same problem as 61849SCS |
| 71187SCS, 71132SCS, 71225SCS, 71250SCS, 62379SCS, 68629SCS | SS | 9.14 | 22-38 | 1.7-10.4 | | | too stiff for 3 N / <= 8 N |
| 71318SCS | 302/304 SS | 10.67 / 8.89 / 0.89 | 31.75 | 1.02 | 6.6 | 16.46 / 16.26 | OD over 10 mm |

URL of the chosen part: https://www.mwcomponents.com/shop/71078scs (Century Spring 71078S, page read 13 Dec; the Century site URL would be https://www.centuryspring.com/shop/71078scs, not fetched). Rate tolerance not shown on the page (assume +/-10 %: the open force at the hand would then be 2.7-3.3 N and the B overtravel load 13.1-16.0 N, so a +4 % rate would reach the maker's 15.12 N maximum; this is the thin margin of the choice).

### Chosen: Century Spring 71078SCS, one spring for both versions (calculated from the model's geometry, F = 0.81 x (38.1 - length))

| Pose | Spring length | Deflection | Force | % of max load / % of max deflection | Hand at x = -150 | Jaw (x 42/34) | Margin to solid (8.13) |
|---|---|---|---|---|---|---|---|
| Fully open (A and B) | 30.21 mm | 7.9 mm | 6.39 N | 42 % / 42 % | 3.02 N | 7.9 N | 22.1 mm |
| Seated (A closed = tightest in A; B seated) | 24.10 mm | 14.0 mm | 11.34 N | 75 % / 74 % | 5.35 N | 14.0 N | 16.0 mm |
| B overtravel (grips touch) | 20.12 mm | 18.0 mm | 14.56 N | 96 % / 96 % | 6.87 N | 18.0 N | 12.0 mm |

Preload margin at the open end: 38.1 - 30.21 = 7.9 mm (> 1 mm). Jaw force: 14.0 N at the seated pose (35 % of the 40 N pull-off) and 7.9 N open; the 18.0 N at B overtravel is on the lever tip, where the limiter button's 71.8 N preload holds against it. The weak point is B overtravel: 96 % of the maker's suggested maximum load and deflection (0.56 N and 0.8 mm to spare). Fix if wanted: a 2.5 N open force at the hand lowers it to about 92 %.

## 7. Latch spring, replacement for 70118SCS (13 Dec)

Requirements: about 3-5 N with the latch closed, latch travel 5.0 mm, within the maker's suggested max load AND max deflection when pulled, OD <= 3.6 mm, ID >= 1.9 mm (sits on the 1.6 mm printed pin). All Century Spring, 302/304 stainless, closed and ground, pages read at mwcomponents.com/shop/<number> on 13 Dec (price not shown):

| Part no. | OD / ID / wire | Free (mm) | Rate (N/mm) | Solid (mm) | Max load (N) / deflection (mm) | Outcome |
|---|---|---|---|---|---|---|
| 70126SCS | 3.05 / 2.24 / 0.41 | 28.7 | 0.54 | 10.41 | 5.78 / 10.92 | CHOSEN (https://www.mwcomponents.com/shop/70126scs) |
| 70118SCS (old) | 3.05 / 2.24 / 0.41 | 19.05 | 0.79 | 7.37 | 5.78 / 7.37 | pulled 9.0 N and 10.5 mm deflection: over both |
| 70125SCS | 3.05 / 2.24 / 0.41 | 25.4 | 0.61 | 9.14 | 5.78 / 9.4 | closed 3 N needs 4.9 mm, pulled 9.9 mm > 9.4 mm and 6.0 N > 5.78 N; only 2.4 N closed stays inside |
| 70152SCS | 3.05 / 2.13 / 0.46 | 38.1 | 0.63 | 16.51 | 8.45 / 12.95 | fits the limits (3.5 N closed, 6.6 N pulled) but is 32.6 mm long installed: no room (seat is blocked by the rail carriage) |
| 70108SCS | 3.05 / 2.34 / 0.36 | 38.1 | 0.26 | 10.16 | 4.18 / 16 | too soft: 3 N needs 11.5 mm, pulled 16.5 mm |
| 70095SCS | 3.05 / 2.34 / 0.36 | 14.22 | 0.70 | 4.32 | 4.18 / 6.1 | max deflection 6.1 mm is only 1.1 mm more than the 5 mm travel |
| 70183SCS, 70184SCS, 70185SCS, 70186SCS, 70203SCS, 70204SCS, 61102SCS | 3.05 / 1.83-2.03 / 0.51-0.61 | 23.9-31.75 | 1.45-2.98 | 13.7-19.6 | 8.9-18.7 / 6.1-8.1 | too stiff or max deflection under 8.2 mm |
| 70243SCS, 70320SCS, 70338SCS, 70336SCS, 70399SCS | OD 3.76-4.57 | | | | | OD over 3.6 mm |
| 60224SCS (316 SS) | 3.05 / 2.44 / 0.30 | 25.4 | 0.22 | 6.27 | 1.96 / 8.94 | max load 1.96 N |

70126SCS total coils are not on the page; the model uses 25.4 (solid length / wire) and marks that as an estimate. Installed at 23.2 mm (compression 5.5 mm), latch closed:

| Latch | Length | Compression | Force | % of max load / % of max deflection | Margin to solid |
|---|---|---|---|---|---|
| closed | 23.2 mm | 5.5 mm | 2.97 N | 51 % / 50 % | 12.8 mm |
| pulled (5.0 mm travel) | 18.2 mm | 10.5 mm | 5.67 N | 98 % / 96 % | 7.8 mm |

Not fully met: the closed force is 3.0 N, the bottom of "about 3-5 N". A stronger closed force would push the pulled load over the maker's 5.78 N (4 N closed gives 6.7 N pulled), and no stock Century spring with OD <= 3.6 mm and ID >= 1.9 mm was found that holds 4 N closed and 5 mm of travel inside its suggested limits at an installed length under about 25 mm. Margins when pulled are thin (0.11 N, 0.42 mm); the rate tolerance is not shown on the page. The spring is 23.2 mm long (was 12.7 mm): the slide body is shortened from the -x end (its spring face is now at x = -16.8) and the seat stays at x = -40 (the rail carriage is directly behind it).
