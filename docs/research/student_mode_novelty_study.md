# Student mode: AOI-specific scientific storytelling

## Verdict

**Build it as an evidence-led investigation, not merely a simpler dashboard or an AI narrator.** It fits Dancing with the SARs particularly well because the challenge explicitly includes educators and the public, intuitive visualization, physical-driver hypotheses, and storytelling.

However, student modes, educational satellite maps, local environmental investigations, and Earth-observation story maps already exist. The defensible contribution is the implementation and combination: **a short, place-based NISAR investigation in which learners make predictions, manipulate actual evidence, revise explanations, and recognize uncertainty—with a direct bridge to the scientific explorer.**

This is a product-design novelty hypothesis, not a proven research invention or a claim of being the first.

## Research method and limits

Primary public pages were retrieved directly during this session. Search-engine discovery was unreliable: Google returned a JavaScript interstitial, DuckDuckGo a bot challenge, and Bing returned irrelevant results. Consequently this is a targeted primary-source precedent review, not an exhaustive web or academic literature search.

The pages below substantiate the specific capabilities described. Interactive applications and complete lesson sequences were not comprehensively tested. Some related pages returned 403 responses. An absence from these pages is not proof that a competitor lacks a feature.

No learning-effectiveness experiment has been conducted for this project. Suggested educational mechanisms and evaluation targets below are proposals, not demonstrated outcomes.

## 1. Closest precedents

### 1.1 NASA My NASA Data: the strongest overlap

Sources:

- https://mynasadata.larc.nasa.gov/
- https://mynasadata.larc.nasa.gov/basic-page/5e-earth-system-storymap-collection-lesson-plans

The homepage describes authentic NASA Earth data for grades 3–12, curated learning resources, standards alignment, and a data visualization tool. Its StoryMap collection explicitly combines narrative text, interactive maps, NASA data, images, and videos using the 5E model.

Examples described on the collection page include:

- Air-quality investigations in which students use data to predict a pollution source.
- Urban heat island investigations combining land-surface temperature and vegetation data.
- Ocean circulation investigations connecting currents, debris, and human contributions.
- Volcanic eruption investigations in which students graph aerosol concentrations over time.

**Implication:** neither “NASA data + students + interactive storytelling” nor “ask students to predict from data” is independently new. This is useful design precedent, not something to ignore in the pitch.

**Opportunity:** a tightly integrated NISAR interpretation activity for a particular AOI, with explicit uncertainty and a learner-to-expert evidence bridge. The inspected collection page is not enough to establish whether NASA has an equivalent NISAR lesson elsewhere.

### 1.2 NASA Worldview classroom workflow

Source:

- https://mynasadata.larc.nasa.gov/basic-page/guide-using-nasa-worldview-classroom

The guide teaches date navigation, animated comparisons, base layers and overlays, event/location navigation, and sharing views.

**Implication:** date sliders, animation, layer selection, and classroom satellite viewing are established capabilities. They enable a lesson but are not the lesson's novelty.

**Borrow:** reproducible view links and explicit instructions about what a layer represents.

### 1.3 Sentinel Hub education resources and EO Browser ecosystem

Source:

- https://www.sentinel-hub.com/explore/education/

The retrieved education page describes satellite tutorials, time lapses, indices, air-pollution/volcano/wildfire examples, classroom resources, EO Browser education themes, and a pin library with interesting locations and descriptions. It also links a hands-on flood-mask course and Edusat.

**Implication:** thematic education, guided real-world satellite examples, and curated places already have substantial precedent.

**Borrow:** curated locations, a small selection of useful visualizations, and clear phenomenon-specific guidance.

**Verification limit:** direct EO Browser and guessed education-mode subpages returned 403. Do not infer their current full interface or exact adaptation features from the resource page alone.

### 1.4 ESA Climate Detectives

Source:

- https://climatedetectives.esa.int/

The page describes students investigating real local environmental issues, collecting and analyzing Earth-observation data, and presenting findings. It distinguishes beginner activities from full investigations, and includes teachers/team leaders and project galleries.

**Implication:** “be a detective studying your local environment” is an established educational framing. Local relevance is valuable, but not unique by itself.

**Borrow:** begin with a local question; end with evidence and a communicated finding rather than a quiz score alone.

### 1.5 EO College: Echoes in Space

Source:

- https://eo-college.org/courses/echoes-in-space/

The course page describes self-paced radar remote-sensing instruction, practical real-data tutorials, and quizzes. Its outline includes imaging geometry, scattering, polarimetry, time series, agriculture, water, and flood mapping.

**Implication:** SAR education and quizzes are not new. Your opportunity is a short, approachable, place-specific encounter integrated into a working explorer—not replacing a comprehensive radar course.

**Borrow:** teach scattering and geometry before asking learners to interpret intensity as a physical process.

### 1.6 NASA EO Kids

Source:

- https://science.nasa.gov/kids/earth/eo-kids/

The page describes PDF magazines for ages 9–14 combining stories and hands-on activities. Examples include changing shorelines, farming, glaciers, and a “Clouds or Snow?” satellite mystery.

**Implication:** Earth-observation mysteries and approachable storytelling are established. Do not claim that a mystery narrative is itself novel.

**Borrow:** one compelling question, small explanations, and an activity that makes learners notice evidence.

## 2. What should be distinctive?

| Candidate feature | Assessment | Recommendation |
|---|---|---|
| Beginner/student toggle | Useful accessibility; weak novelty | Include, but do not make it the headline |
| AOI facts and history | Helpful context; existing storytelling pattern | Curate and cite locally relevant facts |
| Animated timeline and swipe | Established EO interaction | Reuse as evidence tools |
| Generic quiz/badges | Established educational pattern | Optional; prioritize reasoning feedback |
| AI explains whatever is on screen | Easy to describe; high grounding risk | Not the initial differentiator |
| Learner predicts before seeing the next acquisition | Established pedagogy applied to the data | Strong interaction, not a first-ever claim |
| Learner selects map/chart evidence for an explanation | Strong integration opportunity | Core feature |
| “Insufficient evidence” is sometimes the correct conclusion | Strong fit to SAR interpretation | Core feature with carefully designed cases |
| Same location/date/polarization opens in expert mode | Useful traceability and transparency | Core feature |
| An unseen AOI patch tests transfer | Helps distinguish learning from memorization | Include one small final task |
| Automatic lesson from any AOI | Ambitious and hard to validate | Defer; use curated lesson packs |

### Suggested pitch

> RIVERDANCE turns NISAR observations into local scientific investigations: learners predict what changed, examine radar evidence, and explain both what the satellite reveals and what it cannot tell us.

Avoid: “the first educational satellite platform,” “the first SAR learning tool,” or “AI tells the true story of any location.” The reviewed evidence does not support these claims.

## 3. Relationship to the current project

`plan.md` already proposes Explore and Story views, a per-pixel Dance Card, physics explanations, and uncertainty. Student mode should make those existing scientific capabilities teachable rather than create a disconnected mini-product.

Suggested user-facing navigation:

- **Explore:** free investigation of layers, dates, quality flags, and charts.
- **Learn:** guided investigations with progressive disclosure and feedback.

A general-audience Story can be the introduction to Learn, or a short optional path. Avoid three almost-identical interfaces that each need maintenance.

Internally, share one map, selected AOI, dates, layer identifiers, and chart components. “Inspect the evidence” should switch presentation while retaining the exact data state. Never present a smoother, fabricated student dataset as though it were the real data.

Student mode can unify the existing novelty ideas:

- Dance Card → recognize temporal patterns and distinguish a pulse from a persistent step.
- Physics explainer → connect a measurement to a plausible scattering mechanism.
- Uncertainty → choose what additional evidence is needed.
- Cross-frequency comparison → optional advanced lesson only after comparability is justified.

Do not make the first lesson depend on S-band availability or a difficult deformation pipeline.

## 4. Proposed first lesson: “Where did the river go?”

**AOI:** a verified Brahmaputra floodplain subset, if suitable acquisitions and context are available.

**Audience:** initially ages roughly 14–18 or first-time adult learners. This is a design target to test, not an assertion of curriculum fit.

**Length:** approximately 5–8 minutes. Provide an optional 15-minute discussion extension.

**Learning objectives:** learners should be able to describe a mapped change, give a plausible radar explanation, cite supporting evidence, and state a limitation.

**Important:** the following is a lesson design, not a claim that a particular flood signal has already been established in the selected data. Choose patches and wording after validating observations.

### Step 1: meet the place

Show a small regional map and optical/context view. Explain where the river, floodplain, farms, settlements, or protected land are, using sourced facts.

Ask: “Which parts of this landscape do you expect to change during a wet season?”

Keep satellite-observed facts separate from externally sourced geographic or social context. Do not invent a local resident or testimonial to make the story emotional.

### Step 2: make a prediction

Show an earlier acquisition. Let learners select one of two or three carefully chosen patches and predict which will change, with a confidence choice.

Do not score an initial hypothesis as a personal failure. Its purpose is comparison with later evidence.

### Step 3: reveal and observe

Reveal a later, comparable acquisition using the existing date controls or swipe.

Ask first: “What do you observe?” Choices might distinguish darker return, brighter return, no clear difference, and missing/invalid data.

Only then ask what might explain it. Separating observation from interpretation prevents the map label from becoming the answer.

### Step 4: explain the radar

Use a compact labeled diagram or static illustrations:

- Smooth open water often reflects much of the radar energy away from the sensor, producing a dark return.
- Water with vegetation or structures can produce different scattering, including stronger return in some circumstances.
- Roughness, geometry, moisture, and processing also affect intensity.

Never teach “all water is dark,” “bright means flooded,” or “a backscatter change proves damage.” A teaching illustration is not a quantitative simulator.

Ask: “Can this one radar image prove that the patch flooded?” Include a justified “not enough evidence” answer.

### Step 5: collect evidence

Allow selection of two or three evidence cards tied to actual assets:

- A time-series change at the chosen location.
- A quality/comparability check.
- A land-cover or optical context layer.
- A second supporting dataset, if temporally and spatially appropriate.

Each card exposes date, location, units or meaning, source, and limitation. Distinguish corroborating observations from a derived mask built from the same source data: the latter is not independent confirmation.

### Step 6: revise the explanation

Offer structured claim–evidence–reasoning fields or selections:

- **Claim:** “This patch is consistent with an increase in open water.”
- **Evidence:** the learner selects actual dates/values/views.
- **Reasoning:** the learner connects observations to a plausible mechanism.
- **Limitation:** alternative explanations or missing validation.

Feedback should explain why evidence is relevant, not just display red/green correctness. Accept scientifically defensible alternatives where the observations are ambiguous.

### Step 7: transfer and export

Show a new patch and ask learners to apply the idea without replaying the entire explanation. Let them export a compact evidence notebook: question, prediction, selected evidence, revised conclusion, and sources.

End with “Open this location in Explore” preserving the selected state.

## 5. Teaching the AOI—not only the instrument

Organize place-based content into four layers:

1. **Place:** location, terrain, ecosystems, land use, and sourced regional context.
2. **Process:** seasonal river dynamics, cropping, erosion, or another relevant mechanism.
3. **Measurement:** what NISAR measured, when, and with what caveats.
4. **Interpretation:** what the observations support and what further evidence would help.

Avoid treating social consequences as directly observed radar facts. A mapped change in an agricultural area does not establish crop loss, income loss, evacuation needs, or disaster impact without additional evidence.

Good question: “What other information would you need to assess effects on nearby farms?”

Bad conclusion: “The satellite proves these households lost their livelihoods.”

## 6. Pedagogical structure

The NASA StoryMap precedent explicitly uses the 5E model. A compatible proposed mapping is:

| Stage | Student experience |
|---|---|
| Engage | A surprising question about a real place |
| Explore | Predict, compare dates, and examine patterns |
| Explain | Connect evidence to radar physics and competing hypotheses |
| Elaborate | Apply the idea to another patch or process |
| Evaluate | Produce an evidence-backed explanation with a limitation |

Prediction, claim–evidence–reasoning, and transfer testing are design choices here. This review is not a systematic assessment of the educational research behind them and does not quantify their benefits.

Progressive disclosure matters: show everyday language first with optional technical detail. For example, “how strongly this surface reflects radar back toward the satellite” can precede “backscatter,” while the exact quantity and units remain available in metadata.

## 7. Practical implementation

### Minimum viable scope

- One curated AOI.
- One scientifically supported phenomenon.
- Two or three comparable dates.
- One 5–8 minute lesson.
- Three substantive learner interactions: prediction, evidence selection, and revised explanation.
- One deliberate uncertainty question.
- One transfer patch.
- A printable/downloadable evidence summary.

Do not initially build a full LMS, accounts, teacher roster, leaderboards, automatic lesson generation for arbitrary locations, or an open-ended chatbot.

### Lesson pack architecture

```text
Validated data release
  ├── layers and time series
  ├── provenance and quality information
  └── curated lesson pack
       ├── learning objectives and audience
       ├── sourced AOI context
       ├── ordered/branching lesson steps
       ├── required map states and evidence IDs
       ├── feedback rules and acceptable interpretations
       └── final transfer task

Shared browser viewer
  ├── Explore presentation
  ├── Learn presentation
  └── local learner progress + evidence export
```

Suggested lesson fields: `lesson_id`, `schema_version`, `data_release`, `aoi_id`, `objectives`, `context_sources`, `steps`, `evidence_refs`, `feedback_rules`, `limitations`, and `review_status`.

Validate that every referenced date, layer, point, and evidence value exists in the selected release. Bind numerical explanations to computed artifacts rather than duplicating handwritten numbers. Human-authored explanations still require scientific review.

A lesson state machine can track current step, selected view, predictions, evidence selections, and revision. Store progress locally for the MVP, with a visible reset option. Do not store children's names, school locations, or free-text submissions on a server unnecessarily.

### Deployment effect

This is a good match for the precompute-first architecture in `../DEPLOYMENT_STUDY.md`. Lesson content can be static JSON/Markdown; the browser runs branching and local progress. No additional GPU or server is inherently required.

However, adding a lesson does not remove the current frontend's API dependency. A static export still requires the adaptation described in the deployment study, or the shared read-only API must remain available.

### AI role, if any

Use AI optionally during authoring for reading-level variants, draft questions, or translation, followed by human review. Freeze reviewed output with the release.

Do not let a model infer local causes from a screenshot, invent acquired dates, or generate numerical claims. If a live tutor is added later, constrain it to cited lesson/evidence content, support abstention, and keep the lesson usable without it.

## 8. Validation plan

### Scientific review

Have a SAR-informed reviewer verify:

- Acquisition comparability, calibration, polarization, and geometry.
- Observation/interpretation separation.
- Correct units and matching chart/map values.
- Appropriate use of corroborating data.
- Feedback for ambiguous answers.
- No fabricated local stories or unsupported impact claims.

### Learner pilot

Recruit a small voluntary pilot, for example 5–10 learners, with appropriate consent/safeguards for minors. This is usability feedback, not a statistically strong educational study.

Measure:

- Can learners finish without facilitator intervention?
- Can they correctly describe an observed change before naming a cause?
- Can they select relevant evidence?
- Do they recognize when the data is insufficient?
- Can they apply the explanation to an unseen patch?
- Which terminology and interactions cause confusion?

Use a short pre/post task with equivalent but not identical examples. If possible, compare against a plain story-only version to explore whether evidence interaction adds value. Do not claim causal learning improvement from a tiny uncontrolled pilot.

A proposed rubric scores observation, relevant evidence, reasoning, and limitation separately (0–2 each). Reward justified uncertainty and revision—not confidence alone, speed, or blindly selecting the expected label.

### Accessibility and classroom fit

- Keyboard-operable Next/Back controls and alternatives to drag-only interactions.
- Text alternatives and a non-map summary for essential evidence.
- No dependence on color alone; readable legends and units.
- Reduced-motion behavior and optional audio rather than mandatory narration.
- Compact assets for limited-bandwidth classrooms.
- Printable teacher guide: objectives, prerequisites, timing, discussion questions, and answer rationale.
- Separate curriculum mapping from a claim of formal certification or endorsement.

## 9. Go/no-go criteria

**Build now if:** the base map and a validated AOI comparison work, the lesson can reuse those artifacts, and someone can review the science and wording.

**Reduce scope if:** lesson design competes with getting real NISAR data working. Ship a short guided evidence walkthrough with one prediction and one uncertainty decision.

**Defer if:** the lesson requires unverified event attribution, new arbitrary-AOI processing, or a live model to fabricate the story.

The scientific pipeline remains the foundation. Student mode should expose its strengths and limitations—not hide an incomplete analysis behind polished narration.

## Final recommendation

Adopt the idea, but describe it as **“Learn: investigate this place with NISAR”** rather than merely “student mode.”

The strongest experience is not “the application tells the student a story.” It is **“the student constructs and revises a defensible story from real observations of a place.”** That is well aligned with the challenge and meaningfully differentiates the implementation without making an unsupported first-ever claim.
