---
date: 2026-06-10
topic: Initial PM review — project health, phase gaps, and delivery risks
---

# KidsAvatarBook2 — Internal PM Review (June 10, 2026)

---

## Current Project Health: Yellow

The foundation is real but narrower than the issue tracker implies. Here is what actually exists versus what is planned:

**Actually built and working:**
- DB models for all five core entities (User, Avatar, BookProduct, UserBook, TokenCounter) — the schema is solid and well-reasoned
- Users API (CRUD + soft delete) with tests
- One book product spec (`jungle_book_kids/spec.json`) — thoughtfully authored, the image-native architecture is a good design decision
- A skeletal React Admin shell (dataProvider wired, no resources rendered)
- SQLite-backed test suite that runs without Docker

**Exists on paper only (zero code built):**
- Avatar pipeline (Phase 4) — no `avatars.py` router, no `avatar_service.py`, no `file_storage.py`
- BookProduct endpoints (Phase 5) — the model exists, no router or service
- UserBook order flow (Phase 5) — model exists, no router or service
- The inpainting/compositing step — the most technically complex part of the product — has no implementation at all, not even a stub
- Customer frontend (Phase 7) — nothing exists, no Next.js app scaffolded
- Admin panel resources (Phase 6) — shell exists but every resource is commented out

**Archived code:** The `image_generation_automation/` archive contains a working Gemini integration and a book service. Its README correctly explains why it's parked. That's a legitimate technical artifact, not dead weight.

---

## Are Phases 4–7 Well-Scoped and Sequenced?

**Sequencing is correct.** Phase 4 (avatars) → Phase 5 (books) → Phase 6 (admin panel) → Phase 7 (customer frontend) is the right dependency order. There is no sequencing error here.

**The scoping has two real problems:**

**Problem 1: Phase 4 conflates two fundamentally different things.** The issue bundles together (a) a straightforward file upload + DB record creation, which is standard CRUD, and (b) avatar compositing via Nano Banana inpainting, which is the hardest unsolved technical problem in the entire product. These need to be two separate phases or milestones. The DALL-E prompt construction described in the issue is not how the `spec.json` architecture actually works — the spec uses pre-generated base images with reserved blank slots, not DALL-E generation per avatar. The Phase 4 issue was written before the Phase 3 architecture pivot (closed issue #28) and has not been updated to reflect the new image-native approach. That is a concrete gap: the Phase 4 spec is out of date.

**Problem 2: Phase 5 says "customer frontend" twice.** Phase 5 includes Next.js customer pages AND the backend order flow. Phase 7 also specifies the customer frontend pages — the same pages (`app/(shop)/page.tsx`, `app/avatar/new/page.tsx`, etc.) appear word-for-word in both issues 24 and 26. That is duplication that will cause confusion about ownership and scope when Phase 5 and 7 are picked up.

**Problem 3: The `Product` model is a mystery.** `/backend/src/models/product.py` exists with a `products` table (name, target_id, target_type, price_id) that has no relationship to anything else in the codebase and is not referenced in any service, router, or test. It looks like a holdover from a previous architecture. Its presence in `conftest.py` (`import src.models.product`) means it creates a table in every test run. Nobody will notice until someone has to explain what it's for.

---

## What Are the Open Issues (#30–38)?

Issues #30–38 were filed together on June 9 and are all legitimate. Here is how to prioritize them:

**Must fix before building anything else on top of the users layer:**

- **Issue #30 (hardcoded SECRET_KEY)** — this is a live security hole. If the app is ever deployed with the current `security.py`, any attacker who reads the source can forge JWT tokens. This is a one-file, 30-minute fix.
- **Issue #31 (self-assign admin role)** — any caller of `POST /users` can make themselves an admin. Combined with issue #32 (all endpoints unauthenticated), the entire user model is compromised. These three security issues (#30, #31, #32) form a cluster that must ship together as one pull request before Phase 4 starts.
- **Issue #33 (premature commit in repository)** — this will cause silent data corruption the moment Phase 5 introduces multi-step writes. A partially committed UserBook create is the kind of bug that corrupts order data in production and is very hard to reproduce.
- **Issue #34 (bcrypt blocks the event loop)** — not an emergency at current scale, but it becomes a latency problem the moment avatar generation puts real load on the server. Fix it before Phase 4 ships.

**Important but deferrable:**

- Issues #35, #36, #37, #38 are good hygiene (domain exceptions, typed kwargs, SecretStr for API keys, Pydantic v2 style). None of them cause bugs today. Bundle them into a single "backend hygiene" PR, ship it before Phase 5.

---

## Biggest Delivery Risk

**The inpainting step has no implementation plan.**

The `spec.json` architecture is clear: base page images are pre-generated with empty avatar slots; at order time, the user's avatar is composited into each slot using Nano Banana inpainting. This is described in `spec.json` under `avatar_pipeline.embedding_method` and in the `README.md` under "Derived Poses (Deferred)."

The risk is that this step — the core differentiator of the product, the thing that makes the book *personalized* — requires:
1. A working Nano Banana API integration (not yet spiked)
2. Image compositing logic that reads `avatar_slot` coordinates from `spec.json` and performs inpainting at the right position with the right mask
3. Handling four distinct avatar poses (gift, seated, waving, sleep) with derived pose generation at low temperature to preserve identity

None of this is spiked. The archived `gemini_image.py` is a reference but it is Gemini, not Nano Banana, and it does generation, not inpainting. There is no POC that demonstrates a child's avatar being successfully placed into a reserved slot in a way that looks good.

If this step produces poor-quality output — wrong positioning, identity drift, visual artifacts — the entire product concept fails regardless of how polished the ordering flow is.

**Mitigation:** Do a Nano Banana inpainting spike on a single page of `jungle_book_kids` (page 2 is a good candidate — one avatar, clear slot coordinates, simple background) before writing any production Phase 4 code. The spike output tells you whether the compositing approach works, what quality to expect, and whether you need fallback strategies. If the spike fails or produces poor results, that finding redirects the roadmap before any engineering investment is made.

---

## What Should the Team Work On Next, and Why?

In this order:

1. **Security fix cluster** (issues #30, #31, #32) — one PR, one day. The codebase is not deployable in its current state. This is a hard prerequisite for anything that involves real user data.

2. **Nano Banana inpainting spike** — before writing Phase 4 production code. Two to three days of exploratory work. Output: a composited test image for page 2 of `jungle_book_kids` and a written finding on whether the approach is viable. If it works, Phase 4 scope becomes clear. If it does not, the product team needs to decide on an alternative before engineers start building.

3. **Update Phase 4 issue** — the current issue #23 describes DALL-E prompt construction and a `processed_avatar_url` polling pattern. That model is from before the Phase 3 architecture pivot. The actual Phase 4 work is: file upload + DB record creation (straightforward CRUD) + the inpainting compositing step. The issue needs to be rewritten against the `spec.json`-based architecture.

4. **Backend hygiene PR** (issues #33, #34, #35, #36, #37, #38) — one PR, two to three days. Fixes the transaction atomicity bug and cleans up the code before more services are added on top.

---

## Red Flags

**Duplication between Phase 5 and Phase 7.** The customer frontend pages are specified identically in both issues. Decide now: Phase 5 is backend only, Phase 7 is the full customer frontend. Remove the frontend tasks from issue #24 entirely.

**The `Product` model.** The `products` table has no foreign keys, no relationships, no references anywhere in the active codebase, and no issue tracking it. It looks like it predates the `BookProduct` model. If it is not needed, delete it from the models and add a migration to drop the table. If it is a payment/commerce concept for a future phase, document that explicitly. Leaving it silent creates confusion for every engineer who reads the codebase.

**No `deleted_at` on `BookProduct` or `Avatar`.** The `User` model has soft-delete support. `BookProduct` and `Avatar` do not have `deleted_at` columns, but the Phase 6 issue specifies that soft-deleted records must be excluded from admin lists for all five resources. Either add `deleted_at` to all entities before Phase 5 ships, or revisit the Phase 6 acceptance criteria.

**No auth endpoint exists.** Issue #32 correctly identifies that `/users` endpoints have no auth, and suggests adding a `GET /auth/token` endpoint. But there is no `auth` router, no `POST /auth/token` endpoint, and no `login` flow anywhere in the codebase. The JWT infrastructure (`create_access_token`) exists in `security.py` but has no caller. Phases 4–7 all assume authentication is in place. This is a missing piece that needs to be explicitly scoped and tracked.

**`assets/pages/` is empty.** The `jungle_book_kids` spec references 12 page image files (`page_01.png` through `page_12.png`). The `assets/pages/` directory contains only a `.gitkeep`. There are no actual illustrations. The `poc_pages` field lists pages 1, 2, and 9. Until at least those three POC images exist on disk, the rendering pipeline cannot be tested end-to-end.

---

## Next Step

Before any Phase 4 engineering begins, the team needs to answer one question: can the Nano Banana inpainting step produce acceptable output?

**Assign someone to a two-to-three day spike:** take `jungle_book_kids` page 2, use the `avatar_slot` coordinates in `spec.json`, generate a test child avatar image, and attempt to composite it into the reserved slot using Nano Banana. Document the result. That spike output is the decision gate for everything that follows.

Simultaneously, file a single pull request that closes issues #30, #31, and #32 together. The codebase should not stay in its current unauthenticated state any longer.
