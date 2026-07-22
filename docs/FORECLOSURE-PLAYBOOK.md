# Wright Home Offer — Foreclosure Playbook

**The team's shared playbook for every foreclosure deal we touch.**

**Read this first.** Before any call script, before any preset, before any cadence — this is the mental model. The Ohio foreclosure process is long, public, and confusing. The seller almost always misunderstands their own situation. Our advantage is **calm expertise** about a process they don't understand. This document gives you that expertise.

**Who this is for:** every team member who ever talks to a foreclosure seller, reads a foreclosure record, or handles the math on one — Kareem (ISA), Danielle (Closer), Aaron, and anyone added later. Scripts live in [ISA-CALL-SCRIPTS.md](ISA/ISA-CALL-SCRIPTS.md) and [CLOSER-CALL-SCRIPTS.md](CLOSER/CLOSER-CALL-SCRIPTS.md). This playbook is the **why** behind every move those scripts make.

---

## Why this exists

Most homeowners in foreclosure are wrong about their own situation. They've heard one thing from the bank, another from a relative, a third from a TV ad. Three patterns show up over and over:

1. **They think they have more time than they do.** (LP just filed → "the sale won't happen.")
2. **They think they have less time than they do.** (Just got the breach letter → "they're taking my house this week.")
3. **They think their "rescue" (mod, BK, short sale) is "working" when it's not — or has already stopped working.**

When you can lay out the timeline accurately in 60 seconds, you become the **most credible voice they've talked to all month**. That's our edge. Not pressure. Not urgency theater. Expertise.

---

# Part 1 — The Ohio Foreclosure Timeline (14 Stages)

Ohio is a **judicial foreclosure state** (ORC §2323.07, §2329). Every foreclosure goes through the Court of Common Pleas. There are no non-judicial / trustee-sale shortcuts like in California or Texas. That's why the timeline is **long** (6–18 months typical) and **publicly traceable** (lis pendens → judgment → sheriff sale all hit county dockets).

```
┌──────────────────────────────────────────────────────────────────────┐
│  PRE-LITIGATION (lender + homeowner — no court yet)                  │
│                                                                      │
│  ① Missed payment(s)                                                 │
│  ② Late notices (day 16-45)                                          │
│  ③ Breach letter / demand letter (day 30-60)                         │
│  ④ Acceleration letter (day 90-120) — "pay full or we sue"           │
│                                                                      │
│  ───── 90-day federal pre-foreclosure rule (RESPA Reg X) ─────       │
│                                                                      │
├──────────────────────────────────────────────────────────────────────┤
│  COURT FILED (lis pendens — this is where SiftStack picks it up)     │
│                                                                      │
│  ⑤ Lis pendens / complaint filed in Common Pleas                     │
│  ⑥ Service on defendant homeowner (sheriff or certified mail)        │
│  ⑦ 28-day answer period (Ohio Civ.R. 12)                             │
│  ⑧ Default judgment OR contested litigation                          │
│  ⑨ Decree of foreclosure + order of sale (the judgment)              │
│                                                                      │
├──────────────────────────────────────────────────────────────────────┤
│  PRE-SALE (judgment in hand, sale not yet held)                      │
│                                                                      │
│  ⑩ Sheriff appraisal — 3 freeholders (ORC §2329.17)                  │
│      ▸ Minimum bid set at 2/3 of appraised value                     │
│  ⑪ Newspaper publication — 3 consecutive weeks (ORC §2329.26)        │
│  ⑫ Sheriff sale — online via RealAuction in our 3 counties           │
│                                                                      │
├──────────────────────────────────────────────────────────────────────┤
│  POST-SALE (the redemption window — Part 3 covers this in depth)     │
│                                                                      │
│  ⑬ Return of sale filed → 7–30 days to confirmation hearing          │
│      ▸ Homeowner can STILL redeem by paying full judgment +          │
│        costs anytime before confirmation (ORC §2329.33)              │
│  ⑭ Entry confirming sale → deed recorded → eviction (FED action)     │
│                                                                      │
└──────────────────────────────────────────────────────────────────────┘
```

### How long is each stage actually?

| Stage | Typical duration | Our scrape catches it? |
|---|---|---|
| ① Missed payment → ④ acceleration | 30–120 days | ❌ Private (lender ↔ owner) |
| ⑤ Lis pendens filed | Day 1 in court | ✅ **FTM_LP_*** |
| ⑥–⑧ Service + answer + default | 28–90 days | ✅ Same record carried |
| ⑨ Judgment | Day 60–120 after LP | ✅ Tagged when judgment entered |
| ⑩–⑪ Appraisal + publication | 30–60 days after judgment | ✅ Newspaper signal |
| ⑫ Sheriff sale | Set ~6 weeks after judgment | ✅ **FTM_SS_*** (RealAuction) |
| ⑬ Confirmation hearing | 7–30 days after sale | ✅ **FTM_RW_*** (redemption) |
| ⑭ Eviction / FED | 30–60 days after confirmation | ❌ Out of our window |

**Total floor → ceiling:** 6 months on a fast judicial track, 18 months on a contested one. **Average Ohio foreclosure: ~9 months from lis pendens to confirmation.**

### What this means on the phone

- **LP just filed:** seller has **4–12 weeks before the sale date is even SET**, often 4–6 months before sale actually happens. *They have time. Don't manufacture panic.*
- **Sheriff sale on the books (FTM_SS):** seller has **2–6 weeks** depending on auction date.
- **Sale held, redemption window open (FTM_RW):** seller has **7–30 days** before confirmation closes everything. *Now urgency is real and earned.*

---

# Part 2 — What Sellers Say vs. What's Actually Happening

When a seller throws an obstacle at you, you need to translate it into **timeline position** and **which of our angles still fits.** Here are the eight most common ones.

---

## 2.1 "I'm in bankruptcy" / "I just filed bankruptcy"

The moment they file, the **automatic stay** (11 U.S.C. §362) kicks in. The foreclosure case is **frozen instantly**. The bank cannot proceed until one of three things happens:

- (a) The case is **dismissed** (often within 30–90 days if filer can't keep up with required filings), OR
- (b) The bank files a **Motion for Relief from Stay** and the bankruptcy judge grants it (60–120 days typical), OR
- (c) The Chapter 13 plan is **confirmed** and the borrower stays current.

### Chapter 7 vs Chapter 13 — what to listen for

| | **Chapter 7** | **Chapter 13** |
|---|---|---|
| Purpose | Wipe out unsecured debt | Repay arrears over 3–5 years |
| Effect on house | Trustee may sell if equity; bank resumes post-discharge | House can be kept if plan is performed |
| How long does it stall foreclosure? | ~3–4 months | 3–5 years if plan holds |
| Common signal of failure | "BK didn't save my house" | "I'm behind on plan payments" |

### What this means for our deal

- **Just filed (last 30 days):** stay is fresh. Plant the seed, offer the Four Options (attorney referral, HUD, just educate). Recycle in 60 days.
- **Chapter 13 plan in trouble** ("I'm behind on plan payments"): trustee will move to dismiss → stay lifts → foreclosure resumes. **Strong lead.** They have ~30–90 days before things crater.
- **Chapter 7 discharged, foreclosure resumed:** stay is gone. Treat as a regular foreclosure lead with elevated motivation — they've already tried one off-ramp.

### Vocabulary on the phone

> "Got it — so you filed Chapter 13 to try to catch up on the back payments while keeping the house. That's a great move when it works. The question I usually have at this point is: **are the plan payments themselves becoming hard to keep up with?** Because if they are, there are still good options before things spiral."

You're not chasing them out of BK. You're surfacing whether the BK is actually working. If yes — congratulate, refer out, plant seed. If no — you're the calm voice with a Plan B.

---

## 2.2 "I'm doing a loan modification" / "The bank is working with me"

A mod permanently changes loan terms — usually: lower rate, longer term (re-amortized to 40 years), past-due rolled into principal, or principal reduction (rare). The bank is required to review a *complete* application before scheduling a sheriff sale on most federally-related mortgages — this is the **"dual-tracking" prohibition** under CFPB Reg X / RESPA §1024.41.

### The hard truth

When a homeowner says "we're working on a mod," it usually means one of:

1. They submitted **one packet 4 months ago** and never followed up on the bank's request for more docs.
2. They got a **denial letter** but are emotionally interpreting "you can reapply" as "we're working on it."
3. They got a **trial mod** but couldn't make the trial payments.
4. They're in **active, valid review** — which actually does pause foreclosure. ~20% of the time.

### What to listen for

- **"They said they need more documents"** → packet is dormant, foreclosure timer is still running. *Real lead.*
- **"I got a trial mod"** → ask if current on trial payments. If no, lead. If yes, plant seed only.
- **"They denied it but I'm appealing"** → mod is functionally dead. Lead.
- **"I just submitted everything last week"** → genuine pause. Refer to HUD counselor. Recycle in 45 days.

### Vocabulary

> "Mods can really work when they go through. The thing I always check is — has the bank actually given you a written acceptance, or are you still in the application phase? Because the bank will keep the foreclosure clock running in the background until they sign off in writing. That's a federal rule called 'dual tracking' — they're allowed to pursue both at the same time until they formally accept the mod."

You just educated them. You sound like you know more than the call center rep. **That's the moment trust flips.**

---

## 2.3 "I'm doing a short sale"

The bank agrees to accept **less than the full payoff** as satisfaction of the mortgage. Bank approval takes **60–120 days**, sometimes longer with second liens / PMI / VA/FHA. The foreclosure usually keeps running in parallel unless the bank explicitly pauses (which they will if a real buyer is in contract).

### Why most short sales don't close

- Bank takes too long; sheriff sale happens first.
- Bank counters the buyer's price; buyer walks.
- Second lienholder won't agree to small payoff (often the killer).
- Seller doesn't qualify for hardship.

### What this means for our deal

- **Listing agent already has a buyer:** stand back. Plant seed.
- **"Doing a short sale" 6+ months with no buyer:** the listing agent isn't pushing. We make a **direct short sale offer** ourselves — we have patience and capital.
- **Short sale denied, foreclosure resuming:** strong lead. They've burned hope.

---

## 2.4 "I have a forbearance" / "The bank gave me a pause"

A forbearance is a **temporary suspension** of payments — usually 3–6 months — that does NOT forgive the missed payments. At the end, the borrower owes a **lump sum** unless they qualify for a deferral or mod.

| What they say | What to do |
|---|---|
| "My forbearance ends in 30 days" | **Strong lead** — balloon coming |
| "It just ended and they want all back payments" | **Very strong lead** |
| "They'll roll it onto the back of my loan" | Deferral, not mod. Plant seed. |

---

## 2.5 "The bank stopped the sale" / "The sale got cancelled"

Sheriff sales get continued (delayed) for several reasons:

1. Late mod application — bank pauses to review
2. Bankruptcy filed — automatic stay
3. Reinstatement payment received — borrower paid past-due + costs
4. No bid met minimum — sale continued to next auction date (this is NOT good news — it gets re-listed)
5. Title defect or procedural error — bank fixes and re-lists

### What to ask

> "What did the bank tell you about why it stopped? … Did you get something in writing? … When are they supposed to set a new date?"

If they have **no idea why** the sale was stopped → it was almost certainly procedural and a new date is coming. **They have a false sense of safety. Lead.**

---

## 2.6 "I'm going to file bankruptcy" (haven't yet)

A third of people who say they're going to file never do. Either way, this is a strong "we have time" lead:

- If they file → 60–90 day pause, then you re-engage
- If they don't → no pause, sale hits, you're already in the relationship

Plant the seed. Verify The No on selling today. Refer to a BK attorney (Option 2). Recycle at 30/60/90 days.

---

## 2.7 "Someone offered me money for it" / "Another investor is interested"

Another investor has reached out. Find out:

- **Is there a signed contract?** If yes — date, deposit, close date, contingencies.
- **What price?** If well below our MAO, we may beat it.
- **Known wholesaler vs. real cash buyer?** Wholesalers back out at the last minute.

> "I'm not trying to compete on price for the sake of it. I just want to make sure the offer you have in front of you is real, because the last thing you need right now is a buyer who backs out the week before the sale."

---

## 2.8 "I'm going to give it back to the bank" / "Deed in lieu"

The bank takes the deed in exchange for canceling the mortgage debt — *if* there are no junior liens and *if* the bank chooses to accept. **A deed in lieu wipes out the homeowner's equity entirely** in exchange for stopping the foreclosure mark. If there's *any* equity (even $5–15k), they're handing it to the bank for free. **We can almost always offer them more than zero.**

> "The only thing I'd want you to know before you sign a deed in lieu is — once you do that, any equity in the house goes to the bank. If we ran the numbers and there's even five or ten thousand in there for you, you'd want to know that before you give it away, right?"

This is a high-trust pitch. You're saving them from a known mistake.

---

# Part 3 — The Redemption Window: Deep Dive (Post-Sale, 7–30 Days)

**Read this section twice.** The redemption window is the **highest-conversion niche we work** — and it's the one most other wholesalers don't touch because they don't understand it. Owning this knowledge is what separates us.

## 3.1 What "redemption" actually is

Under **ORC §2329.33**, the homeowner (judgment debtor) has the right to redeem the property — meaning take it back — by paying the court the full judgment amount plus costs **at any time before the court enters the order confirming the sale**.

After the sheriff sale happens, the buyer (often the bank itself via credit bid, sometimes a third-party investor) does NOT immediately own the property free and clear. The sale must be confirmed by the court. Until that confirmation order is entered, **the homeowner still has the legal right to redeem.**

Ohio is unusual in this respect. Many states give a statutory **post-confirmation** redemption period (sometimes 6–12 months). Ohio does not. **Once confirmation is entered, redemption is dead. Forever.** The deed records, the auction buyer owns it, and the homeowner becomes a tenant at sufferance subject to eviction.

That gap between sale day and confirmation day — **7 to 30 days in our three counties** — is the redemption window.

## 3.2 What it costs to redeem

Under ORC §2329.33, the homeowner (or someone redeeming on their behalf — *like us*) must pay:

1. **The full judgment amount** as of the redemption date (principal + interest + fees per the foreclosure decree)
2. **Interest accrued** from the judgment date to redemption (at the judgment rate, typically 5–8% in current Ohio environment)
3. **All court costs** of the proceeding
4. **All sheriff fees** (writ, appraisal, advertising, deed prep, etc.)
5. **Any taxes or assessments** the auction buyer paid post-sale

Once paid, the court:
- Refunds the auction buyer their full bid + statutory interest
- Sets the sale aside via court entry
- Restores title to the homeowner (who can then convey to us at the same closing)

## 3.3 The mechanics — how we execute a redemption-window deal

```
Day 0     Sheriff sale held.
          We see record in FTM_RW the next morning.

Day 1-2   Connect with homeowner. Confirm:
          - Are they still in the property?
          - Do they know confirmation closes everything?
          - Is anyone else on title (co-signer, spouse, heir)?

Day 2-3   Sign purchase contract. Order title rush. Order payoff
          and redemption figures from lender's foreclosure attorney.

Day 3-7   Title back. Reconcile redemption number. Check for:
          - Junior liens (most are wiped at sheriff sale, BUT…)
          - IRS liens (NOT wiped if IRS didn't get proper notice)
          - Property taxes (survive the sale)
          - HOA dues (often survive)

Day 5-10  File motion to redeem with the court. Coordinate with
          sheriff and auction buyer's counsel on refund logistics.

Day 7-14  Fund redemption through escrow. Court enters order
          vacating the sale. Auction buyer refunded. Our deed
          (from homeowner) records as the operative deed.

          Confirmation hearing is moot — there's no sale to confirm.
```

**Total window:** 7–14 days in Franklin County, 14–30 days in Greene and Montgomery. Use whatever the docket says, not the average.

## 3.4 When redemption is a GOOD time to engage

| Signal | Why it matters |
|---|---|
| ARV is meaningfully above redemption total | Real spread for us to operate in |
| Sheriff sale price was below market (low minimum bid hit) | We're competing against a below-market bidder, not retail |
| Confirmation hearing is **14+ days out** | Time to do title + execute clean |
| Homeowner is reachable and cooperative | They have to sign — no signature, no deal |
| Clean title (one mortgage, no IRS, taxes current) | Title work in 5 days is realistic |
| Bank was the auction buyer (credit bid) | Bank is generally cooperative; just wants paid |
| Property is occupied (homeowner still there) | They have full motivation to act |

## 3.5 When redemption is a BAD time to engage

| Signal | Why it kills the deal |
|---|---|
| Sale price was at or above market | No spread — auction buyer paid what we'd pay |
| Confirmation hearing is **within 5–7 days** | Title rush + court motion + refund won't clear in time |
| IRS lien on title | IRS gets 120-day notice of sale; if missed, lien survives and we inherit it |
| Multiple junior liens still claiming | Complex title cleanup, longer than window allows |
| Out-of-state heirs or co-owners | Signing logistics alone consume the window |
| Auction buyer is a hostile investor flipper | They will obstruct refund logistics |
| Probate co-owners not yet appointed | No one has authority to sign — dead in the water |
| Homeowner unreachable / out of state / hospitalized | No signature, no redemption |

**The walk-away test:** if any TWO of the bad-signal column are true, walk. The deal will eat more hours than it's worth and the confirmation will close before we get there.

## 3.6 Why this niche is so profitable when it works

1. **Most wholesalers don't know it exists** — they think "sale = game over." Our pipeline catches these records the morning after the sale.
2. **The homeowner is at maximum motivation** — they just saw their house get auctioned and the legal pressure is concrete, not hypothetical.
3. **The auction price often anchors below market** — the bank's credit bid is often well under ARV, leaving room.
4. **No competing investor outreach** — by the time other investors notice, confirmation has closed.
5. **Short cycle time** — money in/out in under 30 days, no rehab risk yet.

See [SOP-REDEMPTION-WINDOW.md](SOP-REDEMPTION-WINDOW.md) for the data/preset infrastructure that surfaces these records every morning.

---

# Part 4 — The Fast-Close Playbook: 2–10 Days From Auction

This is the second-most-critical section. We regularly get leads with the sheriff sale **just days away**. The seller is panicking. We have to move fast — and we have to know **exactly what fees we're going to absorb in the deal** so our offer math holds.

## 4.1 What's actually happening 2–10 days from auction

The auction is on the sheriff's calendar. The bank has spent 6–12 months and tens of thousands of dollars getting here. **They want their money.** They are usually willing to **postpone the sale** if we can show them a real, funded purchase contract — because that gets them paid in full, which is what they wanted all along.

The mechanism: their foreclosure attorney files a **notice of withdrawal or continuance** with the court. The sheriff removes the property from the auction docket.

Our job in 2–10 days:
1. Sign a contract with the seller
2. Get an authorization signed letting us talk to the lender
3. Order payoff statement
4. Order rush title
5. Request postponement from lender's counsel with our contract attached
6. Wire and close

If we're efficient and the seller cooperates, this is doable in 5–7 business days. Anything inside that needs to be a special-case decision.

## 4.2 The fee stack — what our purchase price has to cover

When buying 2–10 days from sale, our purchase price absorbs **all of the following.** Mis-estimating any one of these breaks the deal.

### Tier 1 — Lender side (the biggest line)

| Item | Typical range |
|---|---|
| Mortgage principal balance | Whatever the loan is |
| Accrued interest (9–12 months unpaid) | 9–12% of balance × months / 12 |
| Per-diem interest until close | Daily interest rate × days |
| Late fees | Up to 5% of each missed payment, capped by loan |
| Force-placed insurance | $800–2,500/year, often pro-rated in |
| **Lender attorney fees** | **$2,000–6,000** in Ohio |
| Court costs (filing, service) | $200–800 |
| Property inspections (default servicing) | $50–200 each, often monthly |
| BPO orders | $75–200 each |
| Property preservation (if vacant) | $200–1,500 (winterization, locks, yard) |

### Tier 2 — Sheriff side (added to payoff)

| Item | Typical range |
|---|---|
| Writ of execution | $50–150 |
| Appraisal (3 freeholders) | $150–300 total |
| Newspaper publication (3 weeks) | $400–1,200 |
| Deed prep + advertising | $500–1,500 |
| **Sheriff total** | **$1,500–3,500** |

### Tier 3 — Other liens (NOT in the lender payoff — these will surprise you if you don't check)

| Item | Typical range | Survives sheriff sale? |
|---|---|---|
| Property taxes (delinquent) | $2k–25k+ | **Yes — always survives** |
| HOA back dues + attorney fees | $500–10k | Usually survives |
| Second mortgage | Variable | Wiped if properly served; verify on title |
| Mechanic's liens | $500–25k | Wiped if properly served |
| Judgment liens | Variable | Wiped if properly served |
| **IRS lien** | Variable | **Survives unless IRS got 120-day notice** ⚠️ |
| State tax lien | Variable | Often survives |

### Tier 4 — Our transaction costs at rush close

| Item | Typical range |
|---|---|
| Title insurance + endorsements | $800–2,500 |
| **Title rush fees** | $200–500 |
| Real estate attorney closing | $750–1,500 |
| Recording fees | $50–150 |
| Wire fees | $30–75 |
| Mobile notary (if needed) | $100–300 |
| **Rush closing total premium** | **~$2,500–4,000 above normal close costs** |

## 4.3 Worked example — what this looks like in real numbers

**Property:** Montgomery County, 1,400 sqft 3/1, ARV $185k, rehab tier 3 estimated $25k, sheriff sale in 6 days.

```
Lender payoff (principal + interest + fees)      $148,500
Lender attorney fees                             $  3,500
Court costs                                      $    400
Sheriff fees (already added to payoff above)     ─
Property taxes delinquent                        $  4,800
HOA back dues + atty fees                        $  1,200
─────────────────────────────────────────────────────────
TOTAL TO CLEAR TITLE                             $158,400

Our transaction costs (rush close)               $  3,800
Cash to seller (relocation / equity)             $  2,000
─────────────────────────────────────────────────────────
TOTAL CASH OUT THE DOOR                          $164,200

ARV                                              $185,000
Rehab tier 3                                     ($25,000)
Holding + resale costs (3 months)                ($ 8,000)
─────────────────────────────────────────────────────────
NET TO US AT RESALE                              $152,000

PROFIT (LOSS)                                    ($12,200)  → WALK
```

Same property, ARV $235k instead of $185k:

```
Cash out the door                                $164,200
Net at resale ($235k − $25k rehab − $8k holding) $202,000
─────────────────────────────────────────────────────────
PROFIT                                           $ 37,800  → DO THE DEAL
```

**The point:** the cash-out-the-door number in a fast-close situation is **MUCH higher** than a typical non-distressed deal. Our MAO math has to start from "what does it cost me to clear title" — NOT "what's the loan balance."

## 4.4 The 7-day timeline (when it goes right)

```
Day -7 (initial connect)
  ├─ Confirm seller is decision-maker (sole owner OR all co-owners on board)
  ├─ Pull rough payoff estimate from public foreclosure docket
  ├─ Confirm ARV via comp analysis
  ├─ Confirm property is livable / drive-by inspection if possible
  └─ Sign contract WITHOUT financing/inspection contingency
      (we move forward on visual inspection only — known fast-close risk)

Day -6 to -5
  ├─ Title rush ordered ($200-500 surcharge)
  ├─ Signed lender authorization → request payoff from lender directly
  ├─ Submit postponement request to lender's foreclosure attorney
  │   with proof of executed contract + earnest money
  └─ Pull tax records, HOA contact, lien search

Day -4 to -3
  ├─ Title commitment back; reconcile every lien against payoff
  ├─ Surface any IRS / tax / hidden lien surprises
  ├─ Lender confirms postponement (or denies — see 4.6)
  └─ Wire instructions confirmed with title company

Day -2 to -1
  ├─ Final review with closing attorney
  ├─ Funds wired to escrow
  └─ Mobile notary to seller for signing

Day 0 or +1
  ├─ Closing
  ├─ Title disbursements clear all liens
  ├─ Deed records
  └─ Sale removed from auction docket; foreclosure dismissed
```

## 4.5 When fast-close is a GOOD bet

- Real spread (cash-out-door + rehab + holding < ~70% of ARV)
- Clean title — one mortgage, no IRS lien
- Lender is responsive (responds to email/call within 24h)
- Seller is decisive, all signers reachable
- 7+ days to sale (more breathing room)
- Title company we use has done rushes before

## 4.6 When fast-close is a BAD bet — walk away or pivot

- Multiple liens, especially IRS
- Probate without an appointed fiduciary
- Divorce co-owners not in alignment
- Lender already denied two postponement requests
- Out-of-state seller with no remote-notary plan
- Sale is in 3 days or fewer — we're rolling dice on title
- Title surprises after Day -4 that change the math
- Seller wavering on price after seeing the math

**Pivot options:** if we can't close pre-sale, we still have **two more shots:**

1. **Bid at the auction ourselves** as an investor purchaser (different deal, no seller relationship)
2. **Wait for FTM_RW** — re-engage the seller within 24 hours of the sale and execute a redemption-window deal (Part 3)

A "lost" fast-close lead is rarely gone. It just transitions to the next stage of our funnel.

## 4.7 What Danielle says when the seller is panicking

> "Okay — first thing I want you to know is, even with the sale [X days] away, this is still doable. I'm not going to promise it will work, but here's exactly what has to happen in the next [X days], and I'm going to be honest with you about which parts are likely and which parts are risk. The bank actually *wants* this to close because they get paid in full, which is what they wanted all along. The question is whether we can get title, the payoff statement, and our funds lined up in time. Let me walk you through it."

You're managing expectations honestly. You're not promising. You're showing the work. **That's why sellers choose us over the last-minute "we can close in 3 days!" promises from less-credible buyers.**

---

# Part 5 — When the Math Is Tight: Alternative Angles

When the equity math doesn't pencil for a traditional cash purchase, we have four real paths that keep us useful to the seller and sometimes still earn fees.

## 5.1 Novation / Agreement-for-Sale

We sign an agreement giving us the right to market and sell the property at retail, with the seller getting a guaranteed minimum at the end. The seller's deed transfers at closing once we find a retail buyer.

**Fits when:** ARV well above cash-MAO, property livable, seller has 60–90 days, ballpark above our cash range.

**Why this works for us:** Aaron is a licensed Ohio Realtor. We can put it on the MLS legitimately. No unlicensed wholesaler can credibly offer this.

> "Based on what you've described, this house is in good enough shape that listing it on the MLS would probably net you more than a cash sale would — even after agent fees. We have a structure where you get to a guaranteed minimum at the end whether or not we find a top-dollar buyer. Want me to explain how that works?"

## 5.2 Listing referral (we make $0)

If ARV is clearly above our cash range and they have 60–90 days, refer them to our agent. We make nothing on the deal. We win the long-term relationship and the referrals from them to the next person they know in distress.

This is the most counter-intuitive play we run. Most wholesalers can't credibly do it. **We can.** And sellers can tell when someone is offering an option they don't profit from — that's how trust gets built in 90 seconds.

## 5.3 Short sale (as a patient buyer)

Mortgage upside down? We can make a direct short sale offer, wait 60–120 days for bank approval, close at a reduced payoff. Margins are thinner (5–15% of ARV) but real money and a clean exit when other angles don't fit.

**Fits when:** mortgage payoff > ARV, time available (60+ days), foreclosure not within 30 days.

## 5.4 Cash-for-keys post-confirmation

If we miss both the pre-sale window AND the redemption window — confirmation entered, sale final — there's still one play. We approach the new owner (the bank's REO department, usually) and offer to **buy at a discount AND deliver vacant possession.** We coordinate with the prior owner, give them relocation cash to leave cleanly, resell or hold.

B-tier play. Mention it so you know it exists. Not a daily move.

## 5.5 The Four Options always stay on the table

Even when none of the above fit, we still have:

- **Option 1 — Cash sale** to Wright Home Offer (our standard play)
- **Option 2 — Refer to a BK or foreclosure-defense attorney** (free; builds trust)
- **Option 3 — Refer to a HUD-certified housing counselor** (free; builds trust)
- **Option 4 — Just answer questions / explain the process** (free; we become the expert they remember)

See [ISA-SALES-FRAMEWORK.md](ISA/ISA-SALES-FRAMEWORK.md) — the Four Options are non-negotiable and the heart of how we build trust in 90 seconds.

---

# Part 6 — The Decision Tree (use on every call)

```
1. Where are they in the timeline?
   ├─ Pre-LP        → No urgency. Educate, plant seed, exit gracefully.
   ├─ LP stage      → 4-12 weeks of runway. Calm advisor mode.
   ├─ Pre-sale (SS) → 2-6 weeks. Pressure is real but earned.
   ├─ 2-10 days out → FAST-CLOSE playbook (Part 4). Move now.
   ├─ Redemption    → 7-30 days. Drop-everything urgent (Part 3).
   └─ Post-confirm  → Cash-for-keys conversation only.

2. Is there an "active intervention" they mentioned?
   ├─ Bankruptcy    → §2.1 — when does it actually unlock?
   ├─ Loan mod      → §2.2 — is it actually in active review?
   ├─ Short sale    → §2.3 — does a real offer exist?
   ├─ Forbearance   → §2.4 — when does it end?
   ├─ Sale stopped  → §2.5 — what's the new date?
   └─ Deed in lieu  → §2.8 — they're about to lose equity for free.

3. What's the equity picture?
   ├─ Real spread above all costs → Cash sale
   ├─ Tight spread, time available → Novation (5.1)
   ├─ Above cash range, 60-90d     → Listing referral (5.2)
   ├─ Upside down + time           → Short sale (5.3)
   ├─ Already past confirmation    → Cash-for-keys (5.4)
   └─ Nothing fits                 → Options 2/3/4 — build relationship, recycle

4. What's the seller's emotional state?
   (See ISA-SALES-FRAMEWORK.md — 8 distress states.
    The state always overrides the math.
    A grieving seller in denial needs a referral, not a contract,
    even if the equity supports a cash deal.)
```

---

# Part 7 — Quick Reference Cards (print and tape to monitor)

### Timeline → Urgency

| Stage | Tag | Window | Posture |
|---|---|---|---|
| Lis pendens just filed | `FTM_LP_*` | 4–12 weeks pre-sale | Calm advisor |
| Sheriff sale scheduled | `FTM_SS_*` | 2–6 weeks | Earned urgency |
| 2–10 days from sale | `FTM_SS_*` | <2 weeks | **Fast-close playbook (Part 4)** |
| Sale held, hearing pending | `FTM_RW_*` | 7–30 days | **Drop-everything (Part 3)** |
| Confirmed | (out of preset) | – | Cash-for-keys only |

### Seller Says → Real Backend State

| What they say | What's actually happening | Lead strength |
|---|---|---|
| "I just filed Ch 13" | Stay frozen, 60–90 days quiet | Plant seed, recycle 60d |
| "I'm behind on plan payments" | Trustee will dismiss soon | **Strong** |
| "The bank is working with me on a mod" | ~80% chance mod isn't active | Verify; usually a lead |
| "I got denied for a mod" | Foreclosure resuming | **Strong** |
| "I'm doing a short sale" | 60–120 day wait, half don't close | Plant seed, ask if offer in hand |
| "My forbearance ends in 30 days" | Lump sum coming, panic incoming | **Very strong** |
| "The bank stopped the sale" | Usually procedural, re-list coming | Lead |
| "I'm going to file BK" | 1/3 never do | Plant seed aggressively |
| "I'm doing a deed in lieu" | About to give up equity for free | **Very strong** |

### Fast-Close Fee Stack (Part 4 cheat sheet)

| Bucket | Add to cash-out-door |
|---|---|
| Lender payoff (principal + interest + fees) | Get exact number; can be 80–110% of original loan |
| Lender attorney fees | $2k–6k |
| Sheriff fees | $1.5k–3.5k |
| Court costs | $200–800 |
| Property taxes delinquent | $2k–25k+ |
| HOA dues + attorney | $500–10k |
| Rush close transaction premium | ~$3k–4k |
| Cash to seller (relocation/equity) | $1k–10k typical |

### Redemption-Window GO / NO-GO (Part 3 cheat sheet)

| GO signals | NO-GO signals |
|---|---|
| ARV >> redemption total | Sale price at/above market |
| Confirmation 14+ days out | Confirmation within 5–7 days |
| Clean title (one mortgage) | IRS lien |
| Homeowner cooperative | Probate co-owners not appointed |
| Bank was the auction buyer | Out-of-state heirs |
| Property occupied | Homeowner unreachable |

### Always-on guardrails

- **Probate decedent vs fiduciary:** speak to the *fiduciary*, never address the deceased.
- **Foreclosure defendant vs plaintiff:** speak to the *homeowner*, never the bank.
- **Pricing authority:** Kareem (ISA) **never** quotes a number. Danielle (Closer) **always** quotes.
- **Four Options every time:** even when option 1 (sell to us) is obvious, you offer all four.
- **DOD sanity check (probate):** if obituary DOD is >3 years before case filing, you may have the wrong person.
- **We do not do subject-to deals.** Don't offer the structure. If a seller asks about it, route to Option 2 (attorney referral) — we don't take title without paying off the underlying mortgage.

---

# Part 8 — How to Get Smarter at This

This document gives you the model. The reps make it real. After every closer call — especially the ones that didn't close — ask:

1. **Where in the timeline was the seller?** Did I read it right?
2. **What "intervention" did they mention, and did I translate it accurately?**
3. **Did I match the right angle to the equity picture?**
4. **What was the seller's emotional state, and did the math overrule it (mistake) or the state override the math (correct)?**
5. **If it was a fast-close or redemption-window deal, where did the fee stack surprise me?**

Bring one of those reps to the weekly review (see [SOP-WEEKLY-REVIEW.md](SOP-WEEKLY-REVIEW.md)). Two callers reviewing the same recording with this playbook in hand will spot more than either alone.

---

## Related documents

- [ISA-SALES-FRAMEWORK.md](ISA/ISA-SALES-FRAMEWORK.md) — 8 distress states + Four Options + TARP + UMBC
- [ISA-CALL-SCRIPTS.md](ISA/ISA-CALL-SCRIPTS.md) — Kareem's openers and qualification scripts
- [CLOSER-CALL-SCRIPTS.md](CLOSER/CLOSER-CALL-SCRIPTS.md) — Danielle's closing scripts by distress stage
- [SOP-REDEMPTION-WINDOW.md](SOP-REDEMPTION-WINDOW.md) — Mike's preset/data infrastructure for FTM_RW
- [SOP-RED-FLAGS.md](SOP-RED-FLAGS.md) — when to walk
- [SOP-LEAD-QUALIFICATION.md](SOP-LEAD-QUALIFICATION.md) — 4 Pillars + handoff criteria
